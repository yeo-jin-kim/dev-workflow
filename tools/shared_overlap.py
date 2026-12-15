"""M3.4 fixture only. Fixed, inert workers with no command or provider input."""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time

import shared_dispatch as dispatch
import work_cancellation as cancel
from delivery_evidence import git
from review_intake import sha, strict_read
from shared_journal import Root, _directory
from shared_reservation import _probe_state, _verify_release, inherit, reserve

# The watchdog owns the worker session. The worker can only read one fixture
# file, announce readiness and wait for the test to open its barrier.
_WORKER = """
import json, os, pathlib, sys, time
name, folder, result, owner, end, wall = sys.argv[1:]
folder = pathlib.Path(folder)
data = pathlib.Path(name).read_text()
with (folder / 'ready.tmp').open('x') as stream:
    json.dump(dict(pid=os.getpid(), watchdog=os.getppid(), file=name, data=data,
                   ready=time.monotonic()), stream)
(folder / 'ready.tmp').rename(folder / 'ready.json')
while not (folder / 'go').exists():
    if (os.getppid() != int(owner) or not folder.exists()
            or time.monotonic() >= float(end) or time.time() >= float(wall)):
        sys.exit(2)
    time.sleep(.01)
sys.exit(int(result))
"""

_SUPERVISOR = """
import sys
sys.path.insert(0, sys.argv[1])
import os
from pathlib import Path
from shared_overlap import _WORKER
from node_job import supervise
tools, target, job, parent, end, wall, name, folder, result = sys.argv[1:]
worker = [sys.executable, '-I', '-B', '-c', _WORKER, name, folder, result, str(os.getpid()), end, wall]
sys.exit(supervise(worker, target, Path(job), int(parent), deadline=float(end), wall_deadline=float(wall)))
"""


@dataclass(frozen=True)
class Fixture:
    target: Path
    branch: str
    filename: str
    simulator: bool = False
    fail: bool = False

    def claims(self):
        # Flat, literal text files in standalone temporary Git repositories.
        # All copies represent the same logical repository.
        if (not re.fullmatch(r'[a-z]+', self.branch)
                or not re.fullmatch(r'[a-z]+\.txt', self.filename)
                or type(self.simulator) is not bool or type(self.fail) is not bool
                or self.target.resolve(strict=True) != self.target):
            raise ValueError('Invalid synthetic scope')
        resources = ('file-' + sha(self.filename),)
        if self.simulator:
            resources += ('simulator',)
        info = self.target.stat()
        return sha([info.st_dev, info.st_ino]), sha(self.branch), resources

    def snapshot(self):
        # Bounded to our tiny fixtures. No Git calls while holding the journal.
        self.claims()
        meta = self.target / '.git'
        ref = 'refs/heads/' + self.branch
        files = {}
        for path in self.target.iterdir():
            if path == meta:
                continue
            info = path.lstat()
            if (not re.fullmatch(r'[a-z]+\.txt', path.name) or not stat.S_ISREG(info.st_mode)
                    or info.st_nlink != 1 or info.st_size > 1024):
                raise ValueError('Unexpected fixture file')
            files[path.name] = [info.st_mode, path.read_text()]
        if (self.filename not in files or meta.resolve() != meta or not meta.is_dir()
                or meta.is_symlink()):
            raise ValueError('Fixture branch or scope changed')
        for path in (meta / 'HEAD', meta / 'index', meta / ref):
            if path.resolve(strict=True) != path or not path.is_file():
                raise ValueError('Unexpected Git metadata')
        if (meta / 'HEAD').read_text().strip() != 'ref: ' + ref:
            raise ValueError('Fixture branch changed')
        return sha([str(self.target), (meta / ref).read_text(), (meta / 'index').read_bytes().hex(), files])

    def pristine(self):
        if (git(self.target, 'rev-parse', '--show-toplevel') != str(self.target)
                or git(self.target, '--no-optional-locks', 'status', '--porcelain', '--ignored')
                or git(self.target, 'ls-files', '--', self.filename) != self.filename):
            raise ValueError('Expected clean fixture checkout')
        return self.snapshot()


def start(root, binding, terms, fixture, scope):
    """Use only operator-created disposable fixtures and a fresh cancellation claim."""
    if dispatch.managed() or cancel.scope():
        raise ValueError('Synthetic execution requires an isolated controller')
    folder = scope['folder']
    job = folder / 'job.json'
    sandbox = Path(root.path).parent
    _directory(sandbox)
    if (fixture.target.parent != sandbox or folder.parents[2] != sandbox
            or folder.resolve(strict=True) != folder or scope['value']['operation'] != 'run'
            or binding.policy != sha('synthetic') or fixture.claims() != (terms.checkout, terms.branch, terms.resources)
            or binding.scope != sha(fixture.claims()) or binding.request != sha([fixture.fail, scope['hash']])
            or binding.controller != sha([_SUPERVISOR, _WORKER])
            or binding.baseline != fixture.pristine()
            or scope != cancel.scope(scope['path'], scope['hash'])
            or any((folder / name).exists() for name in ('job.json', 'ready.json', 'go'))):
        raise ValueError('Changed fixture or reused process directory')

    def observe():
        return fixture.snapshot(), cancel.requested(scope)

    parent = os.getpid()
    env = {'PATH': os.defpath, cancel.ENV: json.dumps(dict(path=str(scope['path']), hash=scope['hash']))}
    with cancel.boundary(scope):
        token = reserve(root, binding, binding.task, terms, observe, probe=scope['hash'])
    with cancel.boundary(scope, allow_stop=True):
        try:
            if cancel.requested(scope):
                raise cancel.Cancelled('Stopped before watchdog')
            receipt = inherit(root, binding, binding.task, terms, observe, token)
            end, wall = receipt['deadline_monotonic'], receipt['deadline']
            argv = [sys.executable, '-I', '-B', '-c', _SUPERVISOR, str(dispatch.ROOT / 'tools'),
                    str(fixture.target), str(job), str(parent), str(end), str(wall),
                    fixture.filename, str(folder), '7' if fixture.fail else '0']
            if time.monotonic() >= end or time.time() >= wall:
                raise TimeoutError('Expired before watchdog')
        except (cancel.Cancelled, TimeoutError) as error:
            with root._locked() as journal:
                journal.append('not_started', dict(receipt=token, reason=type(error).__name__))
            raise
        process = subprocess.Popen(argv, env=env, start_new_session=True, stdin=subprocess.DEVNULL)
    return Probe(root, token, scope, job, parent, process)


@dataclass(frozen=True)
class Probe:
    root: Root
    token: str
    scope: dict
    job: Path
    owner: int
    process: subprocess.Popen
    # The live witness commits to a per-handle secret. A journal reader cannot
    # manufacture completion from the public running record alone.
    _opening: str = field(default_factory=lambda: secrets.token_hex(32), init=False, repr=False)

    def identity(self, worker):
        if os.getpid() != self.owner:
            raise ValueError('Wrong probe owner')
        return dict(receipt=self.token, owner=self.owner, watchdog=self.process.pid,
                    worker=worker, scope=self.scope['hash'], commitment=sha(self._opening))

    def witness(self):
        """Capture both live identities before opening the barrier."""
        ready = strict_read(self.job.parent / 'ready.json')
        worker = ready['pid']
        identity = self.identity(worker)
        state = strict_read(self.job)
        if (type(worker) is not int or worker <= 0 or self.process.poll() is not None
                or ready['watchdog'] != self.process.pid or os.getpgid(worker) != worker
                or state != dict(status='running', scope_hash=self.scope['hash'],
                                 watchdog=self.process.pid, pid=worker, pgid=worker)):
            raise ValueError('Unverified live probe')
        with self.root._locked() as journal:
            receipts = [e['data'] for e in journal.events if e['kind'] == 'reservation'
                        and sha(e['data']) == self.token]
            if (len(receipts) != 1 or receipts[0].get('probe') != self.scope['hash']
                    or self.token in _probe_state(journal)[0]):
                raise ValueError('Missing or already witnessed probe')
            journal.append('probe_running', identity)
        return ready

    def release(self):
        """A lost handle, incomplete evidence or uncertain group keeps the lease."""
        code = self.process.poll()
        if code not in (0, 2, 7):
            raise ValueError('Watchdog still running or lost')
        scope = cancel.scope(self.scope['path'], self.scope['hash'])
        registration = scope['ledger'] / ('watchdog-' + cancel.sha(str(self.job)) + '.json')
        expected = dict(kind='watchdog', scope_hash=scope['hash'], job=str(self.job))
        if strict_read(registration) != expected:
            raise ValueError('Watchdog registration changed')
        state = strict_read(self.job)
        with self.root._locked() as journal:
            running, released = _probe_state(journal)
            if self.token not in running or self.token in released:
                raise ValueError('Missing or released probe')
            identity = running[self.token]
        if identity != self.identity(identity['worker']):
            raise ValueError('Probe handle changed')
        event = dict(receipt=self.token, running=sha(identity), proof=sha(state),
                     state=state, code=code, opening=self._opening)
        _verify_release(identity, event)
        # Never wait for process inspection while holding the admission lock.
        # Check the witnessed group even if the registration inventory changes.
        cancel.verify(scope, self.process.pid)
        if cancel.group_members(identity['worker']):
            raise cancel.Unverified('Witnessed worker group still active')
        with self.root._locked() as journal:
            running, released = _probe_state(journal)
            if (running.get(self.token) != identity or self.token in released
                    or strict_read(registration) != expected or strict_read(self.job) != state
                    or (state['reason'] == 'stop_at_safe_boundary') != cancel.requested(scope)):
                raise ValueError('Changed or released probe')
            journal.append('probe_release', event)
        return state
