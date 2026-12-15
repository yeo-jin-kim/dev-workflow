"""Optional managed admission at existing launch boundaries. No grant issuer."""
from contextlib import contextmanager, nullcontext, ExitStack
from contextvars import ContextVar
from functools import wraps
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
TRANSFER = 'DEV_WORKFLOW_STAGE_TRANSFER'
_CURRENT = ContextVar('managed_stage', default=None)
_PREVIEW = ContextVar('console_preview', default=None)
_INTERNAL = {'watchdog', 'worker', 'review-worker', 'console-process', 'planner', 'agent', 'replay'}
_CHILDREN = {
    'review_replay_gate.py': 'replay',
    'node_job.py': 'watchdog', 'workflow_job_stage.py': 'worker',
    'review_resume.py': 'review-worker', 'quality_agent_stage.py': 'agent',
    'answer_dispatch.py': 'answer', 'delivery_loop.py': 'delivery',
    'resident_runner.py': 'resident', 'development_loop.py': 'legacy',
}


def _paths():
    return ROOT / 'projects/.local/dispatch.json', ROOT / '.local/dispatch-pin.json'


def managed():
    if _CURRENT.get() or _PREVIEW.get() or TRANSFER in os.environ:
        return True
    for path in _paths():
        try:
            path.lstat()
            return True
        except FileNotFoundError:
            continue
    return False


def _digest(value):
    from review_intake import sha
    return sha(value)


def path_id(path):
    return str(Path(path).resolve())


def baseline(target):
    from delivery_evidence import git, manifest
    # No network, Git or external lock acquisition under the allocation lock.
    return _digest([git(target, 'rev-parse', 'HEAD'), manifest(target)['digest']])


def _file(path):
    from shared_journal import _read
    if path.resolve(strict=True) != path:
        raise ValueError('Noncanonical managed input')
    return _read(path)


class _Ticket:
    def __init__(self):
        from shared_journal import Root, Binding
        from shared_reservation import Terms, Ceiling
        ticket, pin = _paths()
        data = _file(ticket)
        self.seal = _digest(data)
        if _file(pin) != self.seal or type(data['version']) is not int or data['version'] not in (1, 2):
            raise ValueError('Dispatch pin differs')
        self.root = Root(**data['root'])
        self.binding = Binding(**dict(data['binding'], incidents=tuple(data['binding']['incidents'])))
        terms = data['terms']
        self.terms = Terms(**dict(terms, resources=tuple(terms['resources']),
                                  ceilings=tuple(Ceiling(**c) for c in terms['ceilings'])))
        self.incident = data['incident']
        self.entry = data['entry']
        self.steps = data['steps']
        self.target = Path(data['target'])
        self.branch = data['branch']
        self.execution_branch = data['execution_branch']
        if ('console' not in self.steps or self.terms.cycles == 0) and self.execution_branch != self.branch:
            raise ValueError('Unexpected execution branch')
        self.local_guard = None
        self.authority = data['authority']
        self.pid = os.getpid()
        self.spawn_attempted = False
        if self.entry == 'recovery' and self.terms.cycles != 0:
            raise ValueError('Review-only recovery cannot reserve repairs')
        if self.terms.cycles == 0 and self.entry not in ('console', 'recovery', 'quality-audit'):
            raise ValueError('Zero cycles require read-only dispatch')
        self.pilot = data['version'] == 2
        request = [self.entry, self.steps]
        if self.pilot:
            from pilot_dispatch import PilotRoot
            self.root = PilotRoot(self.root, ROOT, data)
            request.append(self.root.digest)
        if (self.terms.slots != (2 if self.pilot else 1) or self.entry in _INTERNAL or not self.authority
                or not isinstance(self.steps, dict) or self.entry not in self.steps
                or self.target.resolve(strict=True) != self.target
                or ROOT.is_relative_to(self.target) or self.target.is_relative_to(ROOT)
                or self.terms.checkout != _digest(str(self.target))
                or self.terms.branch != _digest([str(self.target), self.execution_branch])
                or self.binding.policy != _digest(self.authority)
                or self.binding.scope != _digest([str(self.target), self.branch])
                or self.binding.request != _digest(request)
                or self.binding.limits != _digest(self.terms.record(self.binding))):
            raise ValueError('Single-task dispatch inputs differ')
        self.binding.record(self.incident)
        for other in (ROOT, self.target):
            store = Path(self.root.path)
            if store.is_relative_to(other) or other.is_relative_to(store):
                raise ValueError('Shared store overlaps checkout')

    def inputs(self):
        from delivery_evidence import manifest
        if self.pid != os.getpid() or manifest(ROOT)['digest'] != self.binding.controller:
            raise ValueError('Controller identity changed')
        for name, expected in self.authority.items():
            path = Path(name)
            if path.resolve(strict=True) != path or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('Pinned authority changed')

    def verify_pin(self):
        ticket, pin = _paths()
        if self.pid != os.getpid() or _file(pin) != self.seal or _digest(_file(ticket)) != self.seal:
            raise ValueError('Dispatch configuration changed')
        if self.pilot:
            self.root.verify_approval()

    def observe(self):
        import work_cancellation as cancel
        self.verify_pin()
        cancel.check()
        if self.local_guard:
            self.local_guard()
        scope = cancel.scope()
        if scope and 'console_deadlines' in scope['value']:
            wall, tick = scope['value']['console_deadlines']
            if time.time() >= wall or time.monotonic() >= tick:
                raise TimeoutError('Original console deadline exhausted')
        return self.binding.baseline, False

    def pristine(self):
        from delivery_evidence import git
        if (baseline(self.target) != self.binding.baseline or git(self.target, 'status', '--porcelain')
                or git(self.target, 'branch', '--show-current') != self.branch):
            raise ValueError('Shared baseline changed')

    def match(self, role, subject):
        if role == 'console' and (subject[2] == 'plan') != (self.terms.cycles == 0):
            raise ValueError('Separate drafting and implementation budgets required')
        if role == 'console' and subject[2] == 'run':
            if self.execution_branch != 'workflow/goal-' + subject[1][:12]:
                raise ValueError('Unbound console execution branch')
        if self.steps.get(role) != _digest(subject):
            raise ValueError('Unbound dispatch step: ' + role)

    def match_work(self, key, request, target, cycles):
        self.match('work', [key, _digest(request)])
        if (request['incidentId'] != self.incident or target != self.target
                or type(cycles) is not int or not 0 <= cycles <= self.terms.cycles):
            raise ValueError('Work item outside shared allocation')

    def check(self):
        from shared_reservation import inherit
        self.inputs()
        self.receipt = inherit(self.root, self.binding, self.incident, self.terms,
                               self.observe, self.token)
        return self.remaining()

    def remaining(self):
        self.observe()
        left = min(self.receipt['deadline'] - time.time(),
                   self.receipt['deadline_monotonic'] - time.monotonic())
        if left <= 0:
            raise TimeoutError('Shared deadline exhausted')
        return left

    def claim(self, role, subject):
        with self.root._locked() as journal:
            self.remaining()
            if any(e['kind'] == 'stage' and e['data']['receipt'] == self.token
                   and e['data']['role'] == role for e in journal.events):
                raise ValueError('Shared stage already claimed')
            claim = dict(receipt=self.token, role=role, pid=self.pid,
                         subject=_digest(subject), parent=os.getppid())
            if role == 'work':
                self.work_opening = secrets.token_hex(32)
                claim['commitment'] = _digest(self.work_opening)
            journal.append('stage', claim)

    def receive(self, role):
        # Parent records the actual Popen PID after spawn. The child must wait
        # outside the lock and claim the exact argv before touching run state.
        transfer = os.environ.pop(TRANSFER)
        until = time.monotonic() + 5
        while True:
            try:
                with self.root._locked() as journal:
                    matches = [e['data'] for e in journal.events if e['kind'] == 'transfer'
                               and e['data']['key'] == transfer]
                if matches:
                    record, = matches
                    if (record['role'] != role or record['pid'] != self.pid or record['seal'] != self.seal
                            or record['argv'] != _digest(sys.argv)
                            or (role != 'console-process' and record['parent'] != os.getppid())):
                        raise ValueError('Child identity mismatch')
                    if role in ('watchdog', 'worker'):
                        intent, = (e['data'] for e in journal.events if e['kind'] == 'spawn_intent'
                                   and e['data']['key'] == transfer)
                        if dict(intent, pid=self.pid) != record:
                            raise ValueError('Process transfer lacks matching intent')
                    self.token = record['receipt']
                    self.command = record['command']
                    return
            except BlockingIOError:
                pass
            if time.monotonic() >= until:
                raise ValueError('Missing parent process receipt')
            time.sleep(.01)


def preview(role, subject, *, nested=None, target=None, work=None):
    '''Check deterministic inputs before persisting an action with a fresh claim.'''
    if not managed():
        return
    ticket = _CURRENT.get() or _Ticket()
    ticket.match(role, subject)
    if target is not None and target != ticket.target:
        raise ValueError('Managed target mismatch')
    if work:
        ticket.match_work(*work)
    if nested:
        ticket.match(*nested)
    if _CURRENT.get() or TRANSFER in os.environ:
        if role != 'resident':
            raise ValueError('Unexpected inherited launch')
        return
    if ticket.entry != role:
        raise ValueError('Incorrect dispatch entry')
    ticket.inputs()
    ticket.pristine()
    with ticket.root._locked() as journal:
        from shared_reservation import _window, check_capacity
        ticket.observe()
        if not journal.match(ticket.binding.record(ticket.incident)):
            raise ValueError('Missing original binding')
        check_capacity(journal, ticket.binding, ticket.terms.record(ticket.binding))
        _window(journal, ticket.terms)
    return ticket.seal


@contextmanager
def prepared_console(seal, bound, guard):
    """Keep the preflight pin across the local approval and the final reserve."""
    token = _PREVIEW.set((seal, bound, guard))
    try:
        yield
    finally:
        _PREVIEW.reset(token)


def require_preview(seal):
    pending = _PREVIEW.get()
    if not seal or pending is None or pending[0] != seal:
        raise ValueError('Original console admission required')


def verify_unstarted(seal):
    """Read-only cross-check. Never reserve, advance time or release on recovery."""
    ticket = _Ticket()
    if ticket.seal != seal or ticket.entry != 'console':
        raise ValueError('Original console configuration required')
    with ticket.root._locked() as journal:
        if not journal.match(ticket.binding.record(ticket.incident)):
            raise ValueError('Original console allocation missing')
        receipts = {_digest(e['data']) for e in journal.events if e['kind'] == 'reservation'
                    and e['data']['allocation'] == ticket.binding.allocation}
        for event in journal.events:
            data = event['data']
            if event['kind'] == 'transfer' and (data['seal'] == seal or data['receipt'] in receipts):
                raise ValueError('Conflicting console transfer evidence')
            if event['kind'] == 'stage' and data['receipt'] in receipts and data['role'] != 'console':
                raise ValueError('Conflicting console stage evidence')


def route(role, identity, *, guard=None, claims=None, before_charge=None):
    """One outer reservation, one durable claim per approved nested role."""
    def decorate(function):
        @wraps(function)
        def call(*args, **kwargs):
            if not managed():
                return function(*args, **kwargs)
            with ExitStack() as stack:
                return admitted(stack, *args, **kwargs)

        def admitted(stack, *args, **kwargs):
            from shared_reservation import reserve
            parent = _CURRENT.get()
            ticket = parent or _Ticket()
            if _PREVIEW.get() is not None:
                require_preview(ticket.seal)
            subject = identity(*args, **kwargs)
            if guard is not None:
                ticket.local_guard = lambda: guard(*args, **kwargs)
            if parent is None and TRANSFER in os.environ:
                ticket.receive(role)
                if role == 'watchdog' and ticket.command != _digest(subject):
                    raise ValueError('Watchdog command changed')
            else:
                if role in _INTERNAL:
                    raise ValueError('Internal stage requires a process receipt')
                if parent is None and ticket.entry != role:
                    raise ValueError('Incorrect dispatch entry')
            if role not in _INTERNAL:
                ticket.match(role, subject)
            import work_cancellation as cancel
            owner = parent is None and not hasattr(ticket, 'token')
            if owner:
                ticket.inputs()
                ticket.pristine()
            if claims is not None:
                from dependency_rules import local_leases, resources
                names = resources(claims(*args, **kwargs))
                if not set(names).issubset(ticket.terms.resources):
                    raise ValueError('Missing managed resource')
                if owner:
                    # Hold through the outer call. The nested queue only verifies
                    # the same claims and never locks the same files twice.
                    stack.enter_context(local_leases(ROOT, names))
                    ticket.leased = names
                elif names != getattr(ticket, 'leased', []):
                    raise ValueError('Queue resource leases changed')
            if owner:
                # Order stop acceptance and charging on the same scope. Acquire
                # this boundary before the journal, never while holding it.
                pending = _PREVIEW.get()
                boundary = nullcontext()
                final_guard = None
                if pending is not None:
                    _, bound, final_guard = pending
                    boundary = cancel.boundary(bound)
                    ticket.local_guard = final_guard
                if before_charge is not None:
                    original = final_guard

                    def final_guard():
                        if original:
                            original()
                        before_charge(ticket.seal, *args, **kwargs)
                        ticket.observe()
                with boundary:
                    ticket.token = reserve(ticket.root, ticket.binding, ticket.incident,
                                           ticket.terms, ticket.observe, final_guard=final_guard)
            token = _CURRENT.set(ticket)
            try:
                ticket.check()
                # Quality may use more than one supervised, separately bound step.
                claim = role + '-' + _digest(subject) if role in ('agent', 'watchdog', 'replay') else role
                ticket.claim(claim, subject)
                return function(*args, **kwargs)
            except (cancel.Cancelled, TimeoutError) as error:
                if owner and not ticket.spawn_attempted:
                    with ticket.root._locked() as journal:
                        journal.append('not_started', dict(receipt=ticket.token, reason=type(error).__name__))
                raise
            finally:
                _CURRENT.reset(token)
        return call
    return decorate


def check(*, target=None, cycles=None, pristine=False, resource=None, branch=None):
    """Return the remaining shared time, or None on an unconfigured controller."""
    if not managed():
        return None
    ticket = _CURRENT.get()
    if ticket is None:
        raise ValueError('Missing managed parent')
    if target is not None and Path(target).resolve() != ticket.target:
        raise ValueError('Managed target mismatch')
    if branch is not None and branch != ticket.execution_branch:
        raise ValueError('Managed execution branch mismatch')
    if cycles is not None and (type(cycles) is not int or not 0 <= cycles <= ticket.terms.cycles):
        raise ValueError('Managed cycle limit exceeded')
    if resource and resource not in ticket.terms.resources:
        raise ValueError('Missing managed resource')
    if pristine:
        ticket.pristine()
    return ticket.check()


def intake(key, request, target, cycles, *, route=None, authority=None):
    """Validate a W3 submission without granting the submitter dispatch rights."""
    if not managed():
        return None
    ticket = _CURRENT.get() or _Ticket()
    ticket.match_work(key, request, target, cycles)
    if ticket.pilot:
        ticket.root.verify_route(route, authority, ticket)
    if _CURRENT.get():
        ticket.check()
    else:
        if ticket.entry not in ('work', 'resident', 'service') or TRANSFER in os.environ:
            raise ValueError('Managed intake requires original parent')
        ticket.inputs()
        ticket.pristine()
        with ticket.root._locked() as journal:
            ticket.observe()
            from shared_reservation import _window
            _window(journal, ticket.terms)
            if not journal.match(ticket.binding.record(ticket.incident)):
                raise ValueError('Missing original binding')
    return ticket.seal


def work_item(state):
    if managed() or 'shared_dispatch' in state:
        ticket = _CURRENT.get()
        if not ticket or state.get('shared_dispatch') != ticket.seal:
            raise ValueError('Work item dispatch binding missing or changed')
        ticket.match('work', [state['id'], state['request_sha256']])
        check(target=state['target'], cycles=state['max_cycles'])


def expected(role, subject):
    if managed():
        check()
        _CURRENT.get().match(role, subject)


def timeout(limit):
    remaining = check()
    return min(limit, remaining) if remaining is not None else limit


def pilot_revoked():
    """Watchdog only. Loss of a local pin stops that job, loss of the pair stops both."""
    ticket = _CURRENT.get()
    if ticket is None or not ticket.pilot:
        return False
    try:
        ticket.verify_pin()
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, OverflowError):
        return True
    return False


def command_timeout():
    """Mark a synchronous subprocess as possibly started from this point on."""
    left = check()
    if left is not None:
        _CURRENT.get().spawn_attempted = True
    return left


def spawn(argv, *, final_guard=None, **kwargs):
    """Pass a one-use receipt only to known internal controller programs."""
    if not managed():
        return subprocess.Popen(argv, **kwargs)
    check()
    ticket = _CURRENT.get()
    argv = list(map(str, argv))
    env = dict(kwargs.pop('env', os.environ))
    env.pop(TRANSFER, None)
    role = None
    command = None
    if len(argv) >= 2 and Path(argv[1]).resolve().parent == ROOT / 'tools':
        script = Path(argv[1]).name
        role = _CHILDREN.get(script)
        if script == 'development_console.py' and len(argv) >= 3:
            role = {'process': 'console-process', 'planner-child': 'planner'}.get(argv[2])
        if role == 'watchdog':
            from review_intake import strict_read
            command = _digest(strict_read(Path(argv[argv.index('--command')+1])))
    if not role:
        ticket.remaining()
        if final_guard:
            final_guard()
        ticket.spawn_attempted = True
        return subprocess.Popen(argv, env=env, **kwargs)
    key = secrets.token_hex(32)
    env[TRANSFER] = key
    process = None
    try:
        # Claim the nonblocking lock before fork. The child never races its
        # parent for the acknowledgement. Never wait for a child under it.
        with ticket.root._locked() as journal:
            ticket.remaining()
            intent = dict(key=key, role=role, seal=ticket.seal, command=command,
                          argv=_digest(argv[1:]), receipt=ticket.token, parent=os.getpid())
            if role in ('watchdog', 'worker'):
                journal.append('spawn_intent', intent)
                ticket.remaining()
            if final_guard:
                final_guard()
            ticket.spawn_attempted = True
            process = subprocess.Popen(argv, env=env, **kwargs)
            journal.append('transfer', dict(intent, pid=process.pid))
    except BaseException:
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
        raise
    return process
