"""Verify a separately approved pair of direct W3 deliveries. No issuer or launcher."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import time

from review_intake import sha
from shared_journal import Binding, _read
from shared_reservation import Ceiling, Terms, _capacity


def _directory(name):
    path = Path(name)
    if not path.is_dir() or path.resolve(strict=True) != path:
        raise ValueError('Canonical pilot checkout required')
    return path


class PilotRoot:
    """Restrict an existing pinned journal to two fixed, single-use allocations."""

    def __init__(self, root, controller, data):
        self._root = root
        self.path, self.nonce = root.path, root.nonce
        self.approval = Path(data['pilot_approval'])
        if self.approval.resolve(strict=True) != self.approval:
            raise ValueError('Canonical pilot approval required')
        approval = _read(self.approval)
        self.digest = sha(approval)
        members = approval['members']
        reference = approval['authorization_reference']
        if (set(approval) != {'path', 'parallel_delivery', 'authorization_reference', 'members'}
                or approval['path'] != str(self.approval)
                or approval['parallel_delivery'] is not True or not isinstance(reference, str)
                or not reference.strip() or not isinstance(members, list) or len(members) != 2):
            raise ValueError('Separate owner approval required for exactly two deliveries')

        # The approval contains both ticket projections, excluding the circular
        # request digest. Each original journal binding commits to this same pair.
        self.records = {}
        charges = []
        paths = [_directory(self.path)]
        for member in members:
            item = member['ticket']
            spec = item['binding']
            request = sha(['work', item['steps'], self.digest])
            binding = Binding(**dict(spec, incidents=tuple(spec['incidents'])), request=request)
            record = binding.record(item['incident'])
            raw = item['terms']
            terms = Terms(**dict(raw, resources=tuple(raw['resources']),
                                 ceilings=tuple(Ceiling(**cap) for cap in raw['ceilings'])))
            frozen = terms.record(binding)
            target = _directory(item['target'])
            source = _directory(member['controller'])
            paths.extend((source, target))
            if (sha(item['root']) != sha(data['root']) or type(item['version']) is not int
                    or item['version'] != 2 or item['entry'] != 'work' or set(item['steps']) != {'work'}
                    or terms.slots != 2 or not terms.cycles or binding.limits != sha(frozen)
                    or not item['authority'] or binding.policy != sha(item['authority'])
                    or item['branch'] != item['execution_branch'] or not item['branch']
                    or binding.scope != sha([str(target), item['branch']])
                    or terms.checkout != sha(str(target))
                    or terms.branch != sha([str(target), item['branch']])
                    or not isinstance(member['repository'], str) or not member['repository'].strip()):
                raise ValueError('Invalid pilot member')
            if controller == source:
                if sha(data) != sha(dict(item, binding=dict(spec, request=request),
                                         pilot_approval=str(self.approval))):
                    raise ValueError('Pilot ticket differs from approved member')
                self.repository = member['repository']
            self.records[binding.allocation] = record
            charges.append(dict(terms=frozen))

        if (not hasattr(self, 'repository') or len(self.records) != 2
                or any(len({r[k] for r in self.records.values()}) != 2 for k in ('grant', 'project', 'plan'))
                or len({m['repository'].casefold() for m in members}) != 2
                or len({m['ticket']['branch'] for m in members}) != 2):
            raise ValueError('Distinct pilot identities required')
        for index, path in enumerate(paths):
            if self.approval.is_relative_to(path) or any(
                    path.is_relative_to(other) or other.is_relative_to(path) or path.samefile(other)
                    for other in paths[:index]):
                raise ValueError('Overlapping pilot inputs')
        # Reject a pair that cannot fit before either delivery spends anything.
        _capacity(charges[0]['terms'], [], set())
        _capacity(charges[1]['terms'], charges[:1], set())

    def verify_approval(self):
        if self.approval.resolve(strict=True) != self.approval or sha(_read(self.approval)) != self.digest:
            raise ValueError('Pilot approval changed')

    def verify_route(self, route, authority, ticket):
        from workflow_jobs import control_file, read
        if (not route or route['engine'] != 'delivery' or 'integration' in route
                or 'console_scope' in route or authority['files'] != ticket.authority
                or route['total_seconds'] != ticket.terms.seconds
                or route['max_cycles'] != ticket.terms.cycles):
            raise ValueError('Only the exact direct delivery route is approved')
        project = read(control_file(route['project'], 'projects'))
        if (project['delivery']['repository'] != self.repository
                or project['delivery']['head'] != ticket.execution_branch
                or ('validation' in project and 'simulator' not in ticket.terms.resources)):
            raise ValueError('Pilot repository, execution branch or resource changed')

    @contextmanager
    def _locked(self):
        # Contention between peers is expected. Retry only entering the lock,
        # never the body, a failed write or a launch. Existing clocks keep running.
        until = time.monotonic() + 2
        with ExitStack() as stack:
            while True:
                try:
                    journal = stack.enter_context(self._root._locked())
                    break
                except BlockingIOError:
                    if time.monotonic() >= until:
                        raise
                    time.sleep(.01)
            self.verify_approval()
            bindings = [e['data'] for e in journal.events if e['kind'] == 'binding']
            if len(bindings) != 2 or not all(journal.match(r) for r in self.records.values()):
                raise ValueError('Missing or unexpected pilot binding')
            seen = set()
            for event in journal.events:
                if event['kind'] == 'reservation':
                    r = event['data']
                    key = r['allocation']
                    if (key in seen or key not in self.records or 'probe' in r
                            or r['root'] != self.nonce or sha(r['terms']) != self.records[key]['limits']):
                        raise ValueError('Unexpected pilot reservation')
                    seen.add(key)
            yield journal

    @staticmethod
    def check_peer_append(journal, token, count, tip):
        """Accept only an intact prefix followed by peer progress or a clock sample."""
        history = journal.events
        if len(history) <= count or history[count]['previous'] != tip:
            raise ValueError('Pilot journal prefix changed')
        peers = {sha(e['data']) for e in history if e['kind'] == 'reservation'} - {token}
        for event in history[count:]:
            kind, data = event['kind'], event['data']
            if kind == 'clock':
                continue
            if kind in ('reservation', 'stage', 'transfer', 'spawn_intent', 'not_started',
                        'publication_intent', 'publication_confirmed', 'work_receipt'):
                if (sha(data) if kind == 'reservation' else data['receipt']) in peers:
                    continue
            raise ValueError('Completion proof changed')
