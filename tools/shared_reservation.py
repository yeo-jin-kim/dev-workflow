"""Accounting over the shared allocation journal. Never launches."""
from dataclasses import asdict, dataclass
import math

import bounded_clock
from review_intake import sha
from shared_journal import digest, identifier


LEVELS = ('global', 'project', 'plan', 'queue', 'repository', 'task')


def _positive(value):
    if type(value) is not int or value <= 0:
        raise ValueError('Positive integer required')


@dataclass(frozen=True)
class Ceiling:
    level: str
    key: str
    seconds: int
    cycles: int
    created: float
    monotonic: float
    deadline: float
    deadline_monotonic: float

    def validate(self):
        identifier(self.key)
        _positive(self.seconds)
        if self.level != 'task' or self.cycles != 0 or type(self.cycles) is not int:
            _positive(self.cycles)
        for stamp in (self.created, self.monotonic, self.deadline, self.deadline_monotonic):
            if type(stamp) not in (int, float) or not math.isfinite(stamp) or stamp < 0:
                raise ValueError('Invalid parent clock')
        if self.deadline <= self.created or self.deadline_monotonic <= self.monotonic:
            raise ValueError('Invalid time window')


@dataclass(frozen=True)
class Terms:
    """Frozen projections of existing approved limits. All six scopes required."""
    seconds: int
    cycles: int
    slots: int
    ceilings: tuple
    checkout: str
    branch: str
    resources: tuple

    def record(self, binding):
        if type(self.cycles) is not int or self.cycles < 0:
            raise ValueError('Invalid cycle charge')
        for value in (self.seconds, self.slots):
            _positive(value)
        if self.seconds > 3600 or self.cycles > 5:
            raise ValueError('Outside W3 route maxima')
        if type(self.ceilings) is not tuple or tuple(c.level for c in self.ceilings) != LEVELS:
            raise ValueError('Missing or unordered ceilings')
        if self.cycles == 0 and self.ceilings[-1].cycles != 0:
            raise ValueError('Zero charge requires a zero-repair task')
        keys = dict(project=binding.project, plan=binding.plan, task=binding.allocation)
        keys['global'] = 'global'
        for cap in self.ceilings:
            cap.validate()
            if keys.get(cap.level, cap.key) != cap.key:
                raise ValueError('Ceiling identity differs')
        digest(self.checkout)
        digest(self.branch)
        if type(self.resources) is not tuple or not self.resources:
            raise ValueError('Explicit resource claims required')
        for resource in self.resources:
            identifier(resource)
        if self.resources != tuple(sorted(set(self.resources))):
            raise ValueError('Expected unique ordered resource claims')
        return dict(asdict(self), ceilings=list(map(asdict, self.ceilings)), resources=list(self.resources))


class CapacityBusy(BlockingIOError):
    """An existing reservation owns this resource or the last slot."""


def _verify_release(running, data):
    """Apply the same completion checks on append and journal replay."""
    state, code = data.get('state'), data.get('code')
    if (not isinstance(state, dict) or type(code) is not int or code not in (0, 2, 7)
            or data.get('receipt') != running['receipt'] or data.get('running') != sha(running)
            or data.get('proof') != sha(state) or type(data.get('opening')) is not str
            or sha(data['opening']) != running['commitment']):
        raise ValueError('Invalid probe release')
    reason, status, end = state.get('reason'), state.get('returncode'), state.get('ended_at')
    outcome = ('worker_failed' if status else 'completed') if reason == 'completed' else reason
    if (reason not in ('completed', 'deadline_or_interrupt', 'stop_at_safe_boundary')
            or state.get('outcome') != outcome or state.get('status') != 'finished'
            or state.get('group_quiescent') is not True or state.get('scope_hash') != running['scope']
            or type(end) not in (int, float) or not math.isfinite(end) or end <= 0
            or type(status) is not int or (reason == 'completed' and status not in (0, 7))
            or code != (status if reason == 'completed' else 2)
            or any(type(state.get(k)) is not int for k in ('watchdog', 'pid', 'pgid'))
            or state['watchdog'] != running['watchdog'] or state['pid'] != running['worker']
            or state['pgid'] != running['worker']):
        raise ValueError('Invalid probe completion')


def _probe_state(journal):
    """Only a witnessed synthetic process can retire a two-slot fixture lease."""
    probes, running, released = {}, {}, set()
    for event in journal.events:
        kind, data = event['kind'], event['data']
        if kind == 'reservation' and 'probe' in data:
            digest(data['probe'])
            if data['terms']['slots'] != 2:
                raise ValueError('Invalid probe capacity')
            probes[sha(data)] = data['probe']
        elif kind == 'probe_running':
            token = data['receipt']
            digest(data['scope'])
            digest(data['commitment'])
            if (token not in probes or token in running or data['scope'] != probes[token]
                    or any(type(data[k]) is not int or data[k] <= 0
                           for k in ('owner', 'watchdog', 'worker'))
                    or len({data['owner'], data['watchdog'], data['worker']}) != 3):
                raise ValueError('Invalid probe ownership')
            running[token] = data
        elif kind == 'probe_release':
            token = data['receipt']
            if token not in running or token in released:
                raise ValueError('Invalid probe release')
            _verify_release(running[token], data)
            released.add(token)
    return running, released


def _capacity(terms, previous, released):
    """Release affects occupancy only. Every charge survives for all budgets."""
    occupied = 0
    for prior in previous:
        old = prior['terms']
        if old['slots'] != terms['slots']:
            raise ValueError('Slot policy changed')
        if released and sha(prior) in released:
            continue
        occupied += 1
        if (old['checkout'] == terms['checkout'] or old['branch'] == terms['branch']
                or set(old['resources']).intersection(terms['resources'])):
            raise CapacityBusy('Resource reserved')
    if occupied >= terms['slots']:
        raise CapacityBusy('No free slot')
    for index, cap in enumerate(terms['ceilings']):
        seconds, cycles = terms['seconds'], terms['cycles']
        for prior in previous:
            old = prior['terms']
            parent = old['ceilings'][index]
            if cap['key'] == parent['key']:
                if sha(cap) != sha(parent):
                    raise ValueError('Shared ceiling changed')
                seconds += old['seconds']
                cycles += old['cycles']
        if seconds > cap['seconds'] or cycles > cap['cycles']:
            raise ValueError(cap['level'] + ' budget exhausted')


def _window(journal, terms):
    # Keep watermarks in this same journal. Never wait on a second clock lock.
    caps = terms.ceilings
    task = caps[-1]
    wall = min(task.created + terms.seconds, *(c.deadline for c in caps))
    mono = min(task.monotonic + terms.seconds, *(c.deadline_monotonic for c in caps))
    # One observation must satisfy the strongest origin and rollback checks
    # across every ancestor. Sampling each independently can miss a clock jump.
    origin = max(caps, key=lambda c: c.created - c.monotonic)
    now, tick, left = bounded_clock.sample(origin.created, origin.monotonic, wall, mono)
    if (not all(map(math.isfinite, (now, tick, left))) or
            any(now < c.created or tick < c.monotonic for c in caps)):
        raise ValueError('Invalid shared clock origin')
    previous = next((e['data'] for e in reversed(journal.events)
                     if e['kind'] in ('clock', 'reservation')), None)
    if previous and (now < previous['wall'] or tick < previous['monotonic']):
        raise ValueError('Shared clock rollback')
    clock = dict(wall=now, monotonic=tick)
    if left <= 0:
        journal.append('clock', clock)
        raise TimeoutError('Parent or task expired')
    return clock, min(wall, now + left), min(mono, tick + left)


def _check(journal, binding, incident, terms, observe):
    record = binding.record(incident)
    if not journal.match(record):
        raise ValueError('Original allocation missing')
    frozen = terms.record(binding)
    if sha(frozen) != binding.limits:
        raise ValueError('Limits or resources differ from approval')
    # A trusted, nonblocking local observer. No Git, network or lock waits here.
    baseline, stopped = observe()
    digest(baseline)
    if baseline != binding.baseline or stopped is not False:
        raise ValueError('Baseline changed or stop state not clear')
    return frozen


def check_capacity(journal, binding, frozen, *, probe=None):
    previous = [e['data'] for e in journal.events if e['kind'] == 'reservation']
    if any(r['allocation'] == binding.allocation for r in previous):
        raise ValueError('Already reserved, no replay')
    if probe is not None and any(r.get('probe') == probe for r in previous):
        raise ValueError('Synthetic cancellation claim reused')
    if any(('probe' in r) != (probe is not None) for r in previous):
        raise ValueError('Cannot mix synthetic and ordinary reservations')
    _capacity(frozen, previous, _probe_state(journal)[1])


def reserve(root, binding, incident, terms, observe, *, final_guard=None, probe=None):
    """Return a receipt digest once. A repeated attempt can never launch again."""
    with root._locked() as journal:
        frozen = _check(journal, binding, incident, terms, observe)
        if probe is not None:
            digest(probe)
            if terms.slots != 2:
                raise ValueError('Expected two synthetic slots')
        check_capacity(journal, binding, frozen, probe=probe)
        clock, wall, mono = _window(journal, terms)
        receipt = dict(allocation=binding.allocation, terms=frozen, root=root.nonce,
                       deadline=wall, deadline_monotonic=mono, **clock)
        if probe is not None:
            receipt['probe'] = probe
        if final_guard is not None:
            final_guard()  # No waits for other locks or external processes.
            # A durable admission marker may consume the last remaining time.
            bounded_clock.remaining(clock['wall'], clock['monotonic'], wall, mono)
        journal.append('reservation', receipt)
        return sha(receipt)


def inherit(root, binding, incident, terms, observe, receipt_digest):
    """Verify an existing charge for a nested stage. Grants no launch authority."""
    digest(receipt_digest)
    with root._locked() as journal:
        frozen = _check(journal, binding, incident, terms, observe)
        matches = [e['data'] for e in journal.events if e['kind'] == 'reservation'
                   and e['data']['allocation'] == binding.allocation]
        if len(matches) != 1 or sha(matches[0]) != receipt_digest or matches[0]['terms'] != frozen:
            raise ValueError('Missing or conflicting reservation')
        if receipt_digest in _probe_state(journal)[1]:
            raise ValueError('Released reservation')
        receipt = matches[0]
        clock, _, _ = _window(journal, terms)
        journal.append('clock', clock)
        if (clock['wall'] >= receipt['deadline']
                or clock['monotonic'] >= receipt['deadline_monotonic']):
            raise TimeoutError('Reservation expired')
        return receipt
