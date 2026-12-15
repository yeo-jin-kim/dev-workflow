"""Shared allocation helpers. No approval, launch or implicit initialization."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import stat

from review_intake import MAX_BYTES, durable, sha, strict_read


def identifier(value):
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', value):
        raise ValueError('Expected a stable operator identifier')


def digest(value):
    if type(value) is not str or not re.fullmatch('[0-9a-f]{64}', value):
        raise ValueError('Expected a SHA-256 binding')


@dataclass(frozen=True)
class Binding:
    """From previously verified inputs. Never derive allocation from mutable labels."""
    allocation: str
    grant: str
    project: str
    task: str
    plan: str
    incidents: tuple
    request: str
    scope: str
    baseline: str
    controller: str
    policy: str
    limits: str

    def record(self, incident):
        for name in (self.allocation, self.grant, self.project, self.task, self.plan, incident):
            identifier(name)
        for value in (self.request, self.scope, self.baseline, self.controller, self.policy, self.limits):
            digest(value)
        if type(self.incidents) is not tuple or incident not in self.incidents:
            raise ValueError('Unbound incident')
        for alias in self.incidents:
            identifier(alias)
        if len(set(self.incidents)) != len(self.incidents):
            raise ValueError('Duplicate incident')
        return dict(asdict(self), incidents=sorted(self.incidents))


def _directory(path):
    path = Path(path)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError('Canonical absolute root required')
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Private operator directory required')
    if any((p / '.git').exists() for p in (path, *path.parents)):
        raise ValueError('Journal inside a checkout')
    return info.st_dev, info.st_ino


def _read(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise ValueError('Private regular journal file required')
    return strict_read(path)


@dataclass(frozen=True)
class Root:
    """Persist this pin in trusted configuration outside the journal."""
    path: str
    device: int
    inode: int
    nonce: str

    @classmethod
    def provision(cls, path, checkouts):
        """Operator-only initialization of a new directory. Never called by lookup."""
        path = Path(path)
        if (not isinstance(checkouts, (list, tuple)) or not checkouts
                or not path.is_absolute() or path.resolve() != path
                or any((p / '.git').exists() for p in path.parents)):
            raise ValueError('Explicit checkout inventory and canonical path required')
        for checkout in checkouts:
            other = Path(checkout).resolve(strict=True)
            if not other.is_dir() or path.is_relative_to(other) or other.is_relative_to(path):
                raise ValueError('Journal and checkouts must be disjoint')
        path.mkdir(mode=0o700)
        pin = cls(str(path), *_directory(path), secrets.token_hex(32))
        durable(path / 'root.json', asdict(pin), exclusive=True)
        durable(path / 'head.json', pin._head(0, sha(asdict(pin))), exclusive=True)
        return pin

    def _head(self, count, tip):
        body = dict(count=count, tip=tip)
        return dict(body, seal=sha([self.nonce, body]))

    def _verify(self):
        path = Path(self.path)
        if (_directory(path) != (self.device, self.inode)
                or _read(path / 'root.json') != asdict(self)):
            raise ValueError('Shared root changed')
        return path

    @contextmanager
    def _locked(self):
        path = self._verify()
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) != (self.device, self.inode):
                raise ValueError('Lock identity changed')
            self._verify()
            yield _Journal(self)
        finally:
            os.close(fd)

    @contextmanager
    def observation(self):
        """Optimistic read only. UI polling must never contend with admission."""
        path = self._verify()
        journal = _Journal(self)
        yield tuple(journal.events)
        self._verify()
        count = len(journal.events)
        if len(list(path.iterdir())) != count + 2 or _read(path / 'head.json') != self._head(count, journal.tip):
            raise ValueError('Journal changed during observation')

    def bind(self, binding, incident):
        """Return the stable key. An identical authorized retry creates no new event."""
        with self._locked() as journal:
            record = binding.record(incident)
            if not journal.match(record):
                journal.append('binding', record)
            return binding.allocation


class _Journal:
    """Read and append only while holding the shared directory lock."""

    def __init__(self, root):
        self.root = root
        path = Path(root.path)
        head = _read(path / 'head.json')
        self.events = []
        self.tip = sha(asdict(root))
        # Check both directions. A crash before advancing the head leaves an
        # extra entry, and loss of the final entry leaves a head with no receipt.
        count = len(list(path.iterdir())) - 2
        if (count < 0 or not isinstance(head, dict) or type(head.get('count')) is not int
                or head['count'] != count):
            raise ValueError('Journal inventory mismatch')
        for number in range(1, count + 1):
            event = _read(path / f'{number}.json')
            if event['previous'] != self.tip or event['kind'] not in (
                    'binding', 'reservation', 'clock', 'stage', 'transfer', 'not_started',
                    'probe_running', 'probe_release', 'publication_intent',
                    'publication_confirmed', 'work_receipt', 'spawn_intent'):
                raise ValueError('Invalid journal chain or unsupported event')
            self.events.append(event)
            self.tip = sha(event)
        if head != root._head(count, self.tip):
            raise ValueError('Journal head mismatch')

    def match(self, record):
        for event in self.events:
            if event['kind'] != 'binding':
                continue
            old = event['data']
            if old == record:
                return True
            if (old['allocation'] == record['allocation'] or old['grant'] == record['grant']
                    or (old['project'] == record['project'] and
                        (old['task'] == record['task'] or
                         set(old['incidents']).intersection(record['incidents'])))):
                raise ValueError('Duplicate grant, task, incident or changed binding')
        return False

    def append(self, kind, data):
        path = self.root._verify()
        number = len(self.events) + 1
        event = dict(kind=kind, previous=self.tip, data=data)
        encoded = json.dumps(event, ensure_ascii=False, indent=2, allow_nan=False).encode()
        if len(encoded) > MAX_BYTES:
            raise ValueError('Journal entry exceeds reader capacity')
        durable(path / f'{number}.json', encoded, exclusive=True)
        self.root._verify()
        durable(path / 'head.json', self.root._head(number, sha(event)))
        self.events.append(event)
        self.tip = sha(event)
