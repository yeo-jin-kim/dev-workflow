"""Accounting over the shared allocation journal. Never launches or releases."""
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


def _capacity(terms, previous):
    """Count only durable reservations. All slots remain held in this inactive stage."""
    for prior in previous:
        old = prior['terms']
        if old['slots'] != terms['slots']:
            raise ValueError('Slot policy changed')
        if (old['checkout'] == terms['checkout'] or old['branch'] == terms['branch']
                or set(old['resources']).intersection(terms['resources'])):
            raise CapacityBusy('Resource reserved')
    if len(previous) >= terms['slots']:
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


def check_capacity(journal, binding, frozen):
    previous = [e['data'] for e in journal.events if e['kind'] == 'reservation']
    if any(r['allocation'] == binding.allocation for r in previous):
        raise ValueError('Already reserved, no replay')
    _capacity(frozen, previous)


def reserve(root, binding, incident, terms, observe, *, final_guard=None):
    """Return a receipt digest once. A repeated attempt can never launch again."""
    with root._locked() as journal:
        frozen = _check(journal, binding, incident, terms, observe)
        check_capacity(journal, binding, frozen)
        clock, wall, mono = _window(journal, terms)
        receipt = dict(allocation=binding.allocation, terms=frozen, root=root.nonce,
                       deadline=wall, deadline_monotonic=mono, **clock)
        if final_guard is not None:
            final_guard()  # Nonblocking original stop and deadline checks only.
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
        receipt = matches[0]
        clock, _, _ = _window(journal, terms)
        journal.append('clock', clock)
        if (clock['wall'] >= receipt['deadline']
                or clock['monotonic'] >= receipt['deadline_monotonic']):
            raise TimeoutError('Reservation expired')
        return receipt
