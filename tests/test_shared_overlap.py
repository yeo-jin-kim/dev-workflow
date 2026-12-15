"""Isolated M3.4 process tests. No provider, service, device or project checkout."""
from dataclasses import asdict, replace
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import uuid

from test_shared_journal import Root, Binding, sha, durable
import shared_overlap as overlap
from shared_overlap import Fixture, cancel, git, strict_read
from shared_reservation import CapacityBusy, Ceiling, LEVELS, Terms, inherit, reserve


class OverlapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = Root.provision(self.home / 'ledger', [overlap.dispatch.ROOT])
        self.wall, self.tick = time.time(), time.monotonic()
        self.evidence = []

    def task(self, key, *, branch=None, filename=None, target=None, simulator=False,
             fail=False, bind=True, seconds=180, cycles=4):
        branch = branch or key
        if target is None:
            target = self.home / key
            target.mkdir()
            git(target, 'init', '-q', '-b', branch)
            for name in ('one', 'two', 'three', 'four'):
                (target / (name + '.txt')).write_text(name)
            git(target, 'add', '.')
            git(target, '-c', 'user.name=Fixture', '-c', 'user.email=test@example.invalid',
                '-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture')
        fixture = Fixture(target, branch, filename or key + '.txt', simulator, fail)
        caps = tuple(Ceiling(level, name, seconds, cycles, self.wall, self.tick,
                             self.wall + 180, self.tick + 180)
                     for level, name in zip(LEVELS, ('global', 'project', 'plan', 'queue', 'repo', key)))
        terms = Terms(60, 1, 2, caps, *fixture.claims())
        goal = uuid.uuid4().hex
        folder = self.home / '.local' / 'development-console' / goal
        folder.mkdir(parents=True)
        path, digest = cancel.prepare(self.home, folder, dict(id=goal, profile_path='fixture',
                                      revision=1, claim=uuid.uuid4().hex), 'run')
        binding = Binding(key, key, 'project', key, 'plan', (key,), sha([fail, digest]), sha(fixture.claims()),
                          fixture.pristine(), sha([overlap._SUPERVISOR, overlap._WORKER]),
                          sha('synthetic'), sha(asdict(terms)))
        if bind:
            self.root.bind(binding, key)
        return binding, terms, fixture, cancel.scope(path, digest)

    def rows(self, kind):
        with self.root._locked() as journal:
            return [e['data'] for e in journal.events if e['kind'] == kind]

    @staticmethod
    def cleanup_probe(probe):
        if probe.process.poll() is None:
            probe.process.terminate()
        probe.process.wait(timeout=10)

    def launch(self, task):
        probe = overlap.start(self.root, *task)
        self.addCleanup(self.cleanup_probe, probe)
        until = time.monotonic() + 12
        while not ((probe.job.parent / 'ready.json').exists() and probe.job.exists()):
            if probe.process.poll() is not None or time.monotonic() >= until:
                self.fail('Worker did not reach barrier')
            time.sleep(.01)
        ready = probe.witness()
        self.assertEqual(ready['file'], task[2].filename)
        self.assertEqual(ready['data'], Path(task[2].filename).stem)
        self.evidence.append(ready)
        return probe

    def finish(self, probe, reason='completed'):
        (probe.job.parent / 'go').touch(exist_ok=False)
        probe.process.wait(timeout=10)
        state = probe.release()
        self.assertEqual(state['outcome'], reason)
        self.evidence.append(state)
        return state

    def barrier(self, first, second):
        groups = set()
        for probe in (first, second):
            self.assertIsNone(probe.process.poll())
            self.assertFalse((probe.job.parent / 'go').exists())
            state = strict_read(probe.job)
            self.assertEqual(state['status'], 'running')
            self.assertIn(state['pid'], cancel.group_members(state['pgid']))
            groups.update((state['pgid'], probe.process.pid))
        self.assertEqual(len(groups), 4)
        self.evidence.append(dict(barrier=time.monotonic(), live=sorted(groups)))

    def test_overlap_denies_third_and_reuses_only_verified_slot(self):
        a, b, c = (self.task(k) for k in ('one', 'two', 'three'))
        first, second = self.launch(a), self.launch(b)
        self.barrier(first, second)
        with self.assertRaisesRegex(CapacityBusy, 'No free slot'):
            self.launch(c)
        self.assertEqual(len(self.rows('reservation')), 2)
        with self.assertRaises(ValueError):
            first.release()
        self.barrier(first, second)
        self.finish(first)
        with self.assertRaises(ValueError):
            first.release()
        with self.assertRaisesRegex(ValueError, 'Released'):
            inherit(self.root, a[0], 'one', a[1], lambda: (a[0].baseline, False), first.token)
        with self.assertRaisesRegex(ValueError, 'Already reserved'):
            reserve(self.root, a[0], 'one', a[1], lambda: (a[0].baseline, False), probe=a[3]['hash'])
        third = self.launch(c)
        self.barrier(second, third)
        self.finish(second)
        self.finish(third)
        self.assertEqual(len(self.rows('probe_release')), 3)
        with self.assertRaisesRegex(ValueError, 'global budget exhausted'):
            self.launch(self.task('four'))
        self.assertEqual(len(self.rows('reservation')), 3)

    def test_failed_sibling_preserves_peer_and_cycles(self):
        first = self.launch(self.task('one', fail=True, cycles=2))
        peer = self.launch(self.task('two', cycles=2))
        self.barrier(first, peer)
        original = peer.job.read_bytes()
        self.assertEqual(self.finish(first, 'worker_failed')['returncode'], 7)
        self.assertEqual(peer.job.read_bytes(), original)
        self.assertIsNone(peer.process.poll())
        with self.assertRaisesRegex(ValueError, 'global budget exhausted'):
            self.launch(self.task('three', cycles=2))
        self.finish(peer)
        self.assertEqual(len(self.rows('reservation')), 2)

    def test_stop_after_spawn_preserves_peer(self):
        first = self.launch(self.task('one'))
        peer = self.launch(self.task('two'))
        self.barrier(first, peer)
        original = peer.job.read_bytes()
        with cancel.boundary(first.scope):
            cancel.request(first.scope, 'synthetic stop')
        first.process.terminate()
        self.assertEqual(first.process.wait(timeout=10), 2)
        state = first.release()
        self.assertEqual(state['reason'], 'stop_at_safe_boundary')
        self.evidence.append(state)
        self.assertEqual(peer.job.read_bytes(), original)
        self.assertFalse(cancel.requested(peer.scope))
        self.finish(peer)

    def test_occupied_checkout_branch_scope_and_simulator(self):
        a = self.task('one', simulator=True)
        first = self.launch(a)
        for key, options in [('alias', dict(target=a[2].target, branch='one', filename='two.txt')),
                             ('two', dict(branch='one')), ('three', dict(filename='one.txt')),
                             ('four', dict(simulator=True))]:
            with self.subTest(key=key), self.assertRaisesRegex(CapacityBusy, 'Resource'):
                self.launch(self.task(key, **options))
        self.assertEqual(len(self.rows('reservation')), 1)
        self.finish(first)
        self.finish(self.launch(self.task('next', filename='one.txt', simulator=True)))

    def test_missing_approval_dirty_stale_and_changed_claims(self):
        with self.assertRaisesRegex(ValueError, 'allocation missing'):
            self.launch(self.task('one', bind=False))
        task = self.task('two')
        path = task[2].target / 'two.txt'
        path.write_text('dirty')
        with self.assertRaisesRegex(ValueError, 'clean fixture'):
            self.launch(task)
        git(path.parent, '-c', 'user.name=Fixture', '-c', 'user.email=test@example.invalid',
            '-c', 'commit.gpgsign=false', 'commit', '-qam', 'drift')
        with self.assertRaisesRegex(ValueError, 'Changed fixture'):
            self.launch(task)
        for delta in (dict(filename='../two.txt'), dict(filename='Two.txt'),
                      dict(filename='one.txt'), dict(simulator=True), dict(fail=True)):
            with self.assertRaises(ValueError):
                self.launch((*task[:2], replace(task[2], **delta), task[3]))
        self.assertEqual(self.rows('reservation'), [])

    def test_stop_before_and_after_charge(self):
        before = self.task('one')
        with cancel.boundary(before[3]):
            cancel.request(before[3], 'early')
        with self.assertRaises(cancel.Cancelled):
            self.launch(before)
        self.assertFalse(self.rows('reservation'))
        after = self.task('two')
        with self.assertRaisesRegex(ValueError, 'Changed fixture'):
            self.launch((*before[:3], after[3]))
        self.assertFalse(self.rows('reservation'))

        def interrupt(*args, **kwargs):
            token = reserve(*args, **kwargs)
            cancel.request(after[3], 'after charge')
            return token

        with patch.object(overlap, 'reserve', interrupt), self.assertRaises(cancel.Cancelled):
            self.launch(after)
        self.assertEqual(len(self.rows('reservation')), 1)
        self.assertEqual(len(self.rows('not_started')), 1)
        self.assertFalse(self.rows('probe_running'))
        self.assertFalse((after[3]['folder'] / 'job.json').exists())

    def test_missing_or_conflicting_proof_retains_capacity(self):
        first = self.launch(self.task('one', simulator=True))
        (first.job.parent / 'go').touch()
        first.process.wait(timeout=10)
        state = strict_read(first.job)
        with patch.object(cancel, 'group_members', return_value=[123]), self.assertRaises(cancel.Unverified):
            first.release()
        for delta in (dict(watchdog=os.getpid()), dict(group_quiescent=False),
                      dict(scope_hash=sha('other')), dict(status='running')):
            durable(first.job, dict(state, **delta))
            with self.assertRaises(ValueError):
                first.release()
        first.job.unlink()
        with self.assertRaises(FileNotFoundError):
            first.release()
        with self.assertRaises(CapacityBusy):
            self.launch(self.task('two', simulator=True))
        peer = self.launch(self.task('three'))
        with self.assertRaisesRegex(CapacityBusy, 'No free slot'):
            self.launch(self.task('four'))
        self.assertFalse(self.rows('probe_release'))
        self.finish(peer)

    def test_watchdog_loss_exits_worker_but_freezes_lease(self):
        first = self.launch(self.task('one', simulator=True))
        worker = strict_read(first.job)['pgid']
        first.process.kill()
        self.assertLess(first.process.wait(timeout=10), 0)
        until = time.monotonic() + 5
        while cancel.group_members(worker) and time.monotonic() < until:
            time.sleep(.02)
        self.assertFalse(cancel.group_members(worker))
        with self.assertRaises(ValueError):
            first.release()
        with self.assertRaises(CapacityBusy):
            self.launch(self.task('two', simulator=True))
        self.assertFalse(self.rows('probe_release'))

    def test_ordinary_and_synthetic_reservations_cannot_mix(self):
        a, b = self.task('one'), self.task('two')
        reserve(self.root, a[0], 'one', a[1], lambda: (a[0].baseline, False))
        with self.assertRaisesRegex(ValueError, 'Cannot mix'):
            self.launch(b)
        token = sha(self.rows('reservation')[0])
        with self.root._locked() as journal:
            journal.append('probe_release', dict(receipt=token,
                           running=sha('unverified'), proof=sha('unverified')))
        with self.assertRaisesRegex(ValueError, 'Invalid probe release'):
            reserve(self.root, b[0], 'two', b[1], lambda: (b[0].baseline, False))

    def test_fabricated_release_during_overlap_cannot_admit_third(self):
        first, peer = self.launch(self.task('one')), self.launch(self.task('two'))
        self.barrier(first, peer)
        third, terms, fixture, scope = self.task('three')
        running = self.rows('probe_running')[0]
        fake = dict(strict_read(first.job), status='finished', group_quiescent=True,
                    ended_at=time.time(), returncode=0, outcome='completed', reason='completed')
        with self.root._locked() as journal:
            journal.append('probe_release', dict(receipt=first.token, running=sha(running),
                           proof=sha(fake), state=fake, code=0, opening=sha('guessed')))
        with self.assertRaisesRegex(ValueError, 'Invalid probe release'):
            reserve(self.root, third, 'three', terms, lambda: (fixture.snapshot(), False),
                    probe=scope['hash'])
        self.barrier(first, peer)
        self.assertEqual(len(self.rows('reservation')), 2)

    def test_registration_loss_during_verification_freezes_slot(self):
        first = self.launch(self.task('one', simulator=True))
        (first.job.parent / 'go').touch()
        first.process.wait(timeout=10)
        verify = cancel.verify

        def lose_registration(scope, pid):
            registration, = scope['ledger'].glob('watchdog-*.json')
            registration.unlink()
            verify(scope, pid)

        with patch.object(cancel, 'verify', lose_registration), self.assertRaises((FileNotFoundError, ValueError)):
            first.release()
        with self.assertRaises(CapacityBusy):
            self.launch(self.task('two', simulator=True))
        self.assertFalse(self.rows('probe_release'))
