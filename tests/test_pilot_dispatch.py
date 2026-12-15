"""Two isolated W3 controllers, temporary Git remotes and synthetic providers only."""
from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import test_shared_recovery as recovery
from test_shared_dispatch import (Binding, Ceiling, LEVELS, Root, Terms, durable,
                                  fingerprint, gate, jobs, manifest, rows, sha)


class Pilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.approval = self.base/'approval.json'
        self.cases = []
        for name in ('alpha', 'beta'):
            case = recovery.Recovery()
            self.addCleanup(case.doCleanups)
            case.setUp()
            self.cases.append(case)
            case.name = name
            project = jobs.read(case.f.project)
            project['delivery']['head'] = name
            case.app.cmd('git', 'checkout', '-qb', name)
            durable(case.f.project, project)
            case.env = dict(os.environ, **case.app.env)
            self.assertEqual(shutil.which('codex', path=case.env['PATH']), str(case.app.bindir/'codex'))
            # Hold each synthetic implementation until the test observes both PIDs.
            exe = case.app.bindir/'codex'
            exe.write_text(exe.read_text().replace("  value='good-'+str(count)", f"""
  import time
  barrier=Path({str(self.base)!r})
  (barrier/{name!r}).write_text(str(os.getpid()))
  end=time.monotonic()+30
  while not (barrier/'go').exists():
   if time.monotonic()>=end:sys.exit(9)
   time.sleep(.02)
  value='good-'+str(count)"""))
        self.store = Root.provision(self.base/'journal', [p for c in self.cases for p in (c.root,c.target)])
        now, tick = time.time()-1, time.monotonic()-1
        self.members = []
        for c in self.cases:
            keys = ('global', c.name, c.name+'plan', c.name+'queue', c.name+'repo', c.name+'task')
            caps = tuple(Ceiling(level, key, 600 if i == 0 else 300, 6 if i == 0 else 3,
                                 now, tick, now+300, tick+300)
                         for i, (level, key) in enumerate(zip(LEVELS, keys)))
            resources = (c.name,) if c.name == 'alpha' else ('beta', 'simulator')
            terms = Terms(300, 3, 2, caps, sha(str(c.target)), sha([str(c.target), c.name]), resources)
            authority = fingerprint([c.path, c.f.project, c.app.contract])
            binding = Binding(keys[-1], c.name+'grant', c.name, 'task', keys[2], ('one',), '',
                              sha([str(c.target), c.name]), gate.baseline(c.target),
                              manifest(c.root)['digest'], sha(authority), sha(asdict(terms)))
            spec = asdict(binding)
            del spec['request']
            ticket = dict(version=2, root=asdict(self.store), binding=spec, terms=asdict(terms),
                          authority=authority, target=str(c.target), branch=c.name, execution_branch=c.name,
                          incident='one', entry='work', steps={'work': sha([c.key, sha(c.f.request)])})
            self.members.append(dict(controller=str(c.root), repository=c.env['FIXTURE_REPO'], ticket=ticket))

    def prepare(self, bind=2, enabled=True):
        approval = dict(path=str(self.approval), parallel_delivery=enabled, authorization_reference='synthetic pair', members=self.members)
        durable(self.approval, approval, exclusive=True)
        for i, (c, member) in enumerate(zip(self.cases, self.members)):
            item = member['ticket']
            binding = Binding(**item['binding'], request=sha(['work', item['steps'], sha(approval)]))
            if i < bind:
                self.store.bind(binding, 'one')
            data = dict(item, binding=asdict(binding), pilot_approval=str(self.approval))
            durable(c.root/'projects/.local/dispatch.json', data, exclusive=True)
            durable(c.root/'.local/dispatch-pin.json', sha(data), exclusive=True)
            c.request = c.app.base/'request.json'
            durable(c.request, c.f.request)

    def command(self, c, action):
        args = ['--policy', str(c.path), '--request', str(c.request)] if action == 'submit' else ['--id', c.key]
        return [sys.executable, '-B', str(c.root/'tools/workflow_jobs.py'), action, *args]

    def call(self, c, action='submit', error=None):
        p = subprocess.run(self.command(c, action), env=c.env, cwd=c.root, text=True,
                           capture_output=True, timeout=30)
        if error:
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(error, p.stderr)
        else:
            self.assertEqual(p.returncode, 0, p.stderr[-800:])
            return json.loads(p.stdout)

    def test_approval_disabled(self):
        self.prepare(enabled=False)
        self.call(self.cases[0], error='Separate owner approval')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_copied_approval_cannot_split_revocation(self):
        self.prepare()
        c = self.cases[1]
        other = self.base/'copied.json'
        durable(other, jobs.read(self.approval), exclusive=True)
        path = c.root/'projects/.local/dispatch.json'
        changed = dict(jobs.read(path), pilot_approval=str(other))
        durable(path, changed)
        durable(c.root/'.local/dispatch-pin.json', sha(changed))
        self.call(c, error='Separate owner approval')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_underfunded_first_member_prevents_second_start(self):
        ticket = self.members[0]['ticket']
        ticket['terms']['ceilings'][1]['seconds'] = 299
        ticket['binding']['limits'] = sha(ticket['terms'])
        self.prepare()
        self.call(self.cases[1], error='project budget exhausted')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_underfunded_second_member_prevents_first_start(self):
        ticket = self.members[1]['ticket']
        ticket['terms']['ceilings'][2]['cycles'] = 2
        ticket['binding']['limits'] = sha(ticket['terms'])
        self.prepare()
        self.call(self.cases[0], error='plan budget exhausted')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_missing_peer_binding(self):
        self.prepare(bind=1)
        self.call(self.cases[0], error='unexpected pilot binding')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_non_delivery_entry_blocked(self):
        self.members[1]['ticket']['entry'] = 'resident'
        self.prepare()
        self.call(self.cases[0], error='Invalid pilot member')

    def test_changed_approval_after_intake(self):
        self.prepare()
        c = self.cases[0]
        initial = self.call(c)
        durable(self.approval, dict(jobs.read(self.approval), authorization_reference='other'))
        self.call(c, 'run', 'differs from approved member')
        self.assertEqual(jobs.read(c.folder/'state.json')['deadline'], initial['deadline'])
        self.assertFalse(rows(self.store, 'reservation'))

    def test_over_global_limit_before_first_reservation(self):
        for m in self.members:
            ticket = m['ticket']
            ticket['terms']['ceilings'][0]['seconds'] = 599
            ticket['binding']['limits'] = sha(ticket['terms'])
        self.prepare()
        self.call(self.cases[0], error='global budget exhausted')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_overlapping_resources_before_first_reservation(self):
        ticket = self.members[0]['ticket']
        ticket['terms']['resources'] = ('simulator',)
        ticket['binding']['limits'] = sha(ticket['terms'])
        self.prepare()
        self.call(self.cases[1], error='Resource reserved')
        self.assertFalse(rows(self.store, 'reservation'))

    def test_completion_race_only_accepts_peer_progress(self):
        from types import SimpleNamespace
        from pilot_dispatch import PilotRoot
        a, b = dict(allocation='a'), dict(allocation='b')
        events = [dict(kind='reservation', data=r) for r in (a, b)]
        tip = sha(events[-1])
        events.append(dict(previous=tip, kind='work_receipt', data=dict(receipt=sha(b))))
        journal = SimpleNamespace(events=events)
        PilotRoot.check_peer_append(journal, sha(a), 2, tip)
        with self.assertRaisesRegex(ValueError, 'prefix changed'):
            PilotRoot.check_peer_append(journal, sha(a), 2, 'moved')
        for key in (sha(a), sha('unknown')):
            events[-1]['data']['receipt'] = key
            with self.assertRaisesRegex(ValueError, 'proof changed'):
                PilotRoot.check_peer_append(journal, sha(a), 2, tip)

    def pair(self, fail=False, revoke=False):
        self.prepare()
        initial = [self.call(c) for c in self.cases]
        if fail:
            self.cases[0].env['FIXTURE_FAULT'] = 'decision'
        running = []
        try:
            for c in self.cases:
                running.append(subprocess.Popen(self.command(c, 'run'), cwd=c.root, env=c.env,
                                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True))
            until = time.monotonic()+28
            while not all((self.base/c.name).exists() for c in self.cases):
                if any(p.poll() is not None for p in running) or time.monotonic()>=until:
                    for c in self.cases:
                        if (c.folder/'runner.log').exists():
                            print((c.folder/'runner.log').read_text()[-600:])
                    self.fail('Both synthetic implementations did not enter the barrier')
                time.sleep(.05)
            pids = [int((self.base/c.name).read_text()) for c in self.cases]
            self.assertEqual(len(set(pids)), 2)
            for pid in pids:
                os.kill(pid, 0)
            self.assertEqual(len(rows(self.store, 'reservation')), 2)
            first = self.cases[0]
            self.call(first, 'run', 'no replay')
            if revoke == 'both':
                self.approval.rename(self.approval.with_suffix('.withdrawn'))
                for c, proc in zip(self.cases, running):
                    proc.wait(timeout=12)
                    self.assertEqual(jobs.read(c.folder/'watchdog.json')['reason'], 'deadline_or_interrupt')
            elif revoke:
                pin = first.root/'.local/dispatch-pin.json'
                pin.rename(pin.with_suffix('.withdrawn'))
                running[0].wait(timeout=12)
                self.assertEqual(jobs.read(first.folder/'watchdog.json')['reason'], 'deadline_or_interrupt')
                self.assertIsNone(running[1].poll())
        finally:
            (self.base/'go').touch()
            for p in running:
                _, stderr = p.communicate(timeout=80)
                self.assertEqual(p.returncode, 0, stderr[-700:])
        for i, c in enumerate(self.cases):
            result = self.call(c, 'status')
            self.assertEqual(result['deadline'], initial[i]['deadline'])
            self.assertFalse(result['merge_authorized'])
            if revoke == 'both' or ((fail or revoke) and not i):
                self.assertEqual(result['status'], 'decision_required')
            else:
                self.assertEqual(result['status'], 'awaiting_human_retest', result.get('reason'))
                self.assertEqual(result['reconciliation']['phase'], 'receipt_verified')
                self.assertTrue(result['canRetest'])
            self.call(c, 'run')
            self.assertEqual((c.app.fixture_state/'workers').read_text(), '1')
        expected = 0 if revoke == 'both' else 1 if fail or revoke else 2
        self.assertEqual(len(rows(self.store, 'work_receipt')), expected)
        self.assertEqual(len(rows(self.store, 'reservation')), 2)

    def test_overlapping_w3_delivery_and_receipts(self):
        self.pair()

    def test_peer_failure_preserves_receipt(self):
        self.pair(fail=True)

    def test_withdrawing_one_pin_stops_only_its_owned_worker(self):
        self.pair(revoke=True)

    def test_withdrawing_shared_approval_stops_both(self):
        self.pair(revoke='both')
