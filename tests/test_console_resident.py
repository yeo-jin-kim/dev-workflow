"""Synthetic grants and targets only. No launchd or real worker services."""
import json
import os
import sys
import unittest
from unittest.mock import patch

import test_development_console as fixture
import console_resident as bridge
import development_console as console
import resident_runner as runner
import resident_service as service


def prepare(case):
    p = patch.object(runner, 'ROOT', case.root)
    p.start()
    case.addCleanup(p.stop)
    case.cfg['execution_dispatch'] = 'resident'
    case.path.write_text(json.dumps(case.cfg))
    case.app = console.Console(case.path)
    case.config = case.root/'projects/.local/runner.json'
    case.config.parent.mkdir(exist_ok=True)
    case.waiting = case.approve(case.draft())
    case.key = case.waiting['id']
    case.grant = dict(schema_version=1, enabled=True, authorization_reference='Synthetic',
                      id='test', total_seconds=320, console_goal=case.waiting['console_goal'])
    console.save(case.config, case.grant)


class ResidentConsole(unittest.TestCase):
    create = fixture.GoalConsole.create
    draft = fixture.GoalConsole.draft
    approve = fixture.GoalConsole.approve
    process = fixture.GoalConsole.process

    def setUp(self):
        fixture.GoalConsole.setUp(self)
        prepare(self)
        self.folder, self.state, _ = self.app.load(self.key)
        self.approval = self.state['approval']

    def test_exclusive_dispatch_restart_and_original_engine(self):
        self.assertEqual(self.waiting['phase'], 'awaiting_resident')
        self.assertFalse(self.pending)
        with self.assertRaises(ValueError):
            self.create()
        with self.assertRaisesRegex(ValueError, 'resident admission'):
            self.launch_original(self.app, self.key, 'run', self.state['claim'])
        with self.assertRaisesRegex(ValueError, 'activation required'):
            runner.Resident(self.config)
        value = service.activate(self.config, 'Synthetic')
        journal = value.journal.read_bytes()
        runner.stop(value.folder, 'Pause before dispatch')
        self.assertFalse(value.tick())
        self.assertFalse(service.resume(self.config, 'Resume')['budget_renewed'])
        self.assertEqual(journal, value.journal.read_bytes())
        with patch.object(console.Console, '_launch', side_effect=lambda *a: self.pending.append(a)):
            self.assertFalse(value.tick())
            self.assertFalse(runner.Resident(self.config).tick())
            service.supervise(self.config)  # consumed grant returns before spawn
        self.assertEqual(self.pending, [(self.key, 'run', self.state['claim'])])
        console.save(self.folder/(self.state['claim']+'.process.json'),
                     dict(pid=os.getpid(), claim=self.state['claim'], operation='run'))
        final = self.process()
        self.assertEqual(final['phase'], 'ready_for_review', final.get('reason'))
        self.assertEqual(self.app.load(self.key)[1]['approval'], self.approval)
        job = console.jobs.status(final['job_id'])
        self.assertLessEqual(job['deadline'], self.approval['deadline'])
        self.assertLessEqual(job['deadline_monotonic'], self.approval['monotonic_deadline'])
        self.assertEqual(job['max_cycles'], 3)
        self.assertEqual((self.f.f.fixture_state/'workers').read_text(), '1')
        self.assertFalse(job['merge_authorized'])
        with patch('workflow_jobs.os.getpid', return_value=987654), self.assertRaisesRegex(ValueError, 'admitted console'):
            console.jobs.run(final['job_id'])

    def test_waiting_stop_and_crash_recovery(self):
        value = service.activate(self.config, 'Synthetic')
        with patch.object(bridge, 'prove_unstarted', side_effect=OSError('simulated crash')):
            with self.assertRaises(OSError):
                self.app.request_stop(self.key, dict(binding=self.waiting['stop_binding'], reason='Synthetic'))
        self.assertEqual(console.Console(self.path).view(self.key)['phase'], 'stopped')
        with self.assertRaises(ValueError):
            value.tick()
        self.assertNotIn('job_id', self.app.load(self.key)[1])
        self.assertEqual(self.app.load(self.key)[1]['approval'], self.approval)

    def test_stop_before_dispatch(self):
        stopped = self.app.request_stop(self.key, dict(binding=self.waiting['stop_binding'], reason='Stop'))
        self.assertEqual(stopped['phase'], 'stopped')
        with self.assertRaises(ValueError):
            service.activate(self.config, 'Synthetic')

    def test_waiting_timeout_no_reapproval_or_renewal(self):
        value = service.activate(self.config, 'Synthetic')
        with patch('time.time', return_value=self.approval['deadline']+1):
            self.assertEqual(self.app.view(self.key)['phase'], 'decision_required')
        with self.assertRaises(ValueError):
            self.approve(self.waiting)
        with self.assertRaises(ValueError):
            value.tick()
        self.assertNotIn('job_id', self.app.load(self.key)[1])

    def test_binding_and_lifetime_before_allocation(self):
        spec = self.grant['console_goal']
        for override in [dict(work_items=['1'*64]), dict(sequences=['1'*64]), dict(evidence_only=True),
                         dict(total_seconds=1), dict(console_goal=dict(spec, claim='0'*32)),
                         dict(console_goal=dict(spec, scope_sha256='0'*64)), dict(console_goal=None)]:
            console.save(self.config, dict(self.grant, **override))
            with self.subTest(override=override), self.assertRaises(ValueError):
                service.activate(self.config, 'Synthetic')
        self.assertFalse((self.root/'.local/resident-journal/test.json').exists())

    def test_stale_activation_and_changed_environment(self):
        value = service.activate(self.config, 'Synthetic')
        with patch.dict(os.environ, {'PATH': os.environ['PATH']+':/changed'}):
            with self.assertRaisesRegex(ValueError, 'runtime'):
                value.tick()
        receipt = value.folder/'activation.json'
        console.save(receipt, dict(console.read(receipt), allocation='wrong'))
        with self.assertRaisesRegex(ValueError, 'activation'):
            value.tick()
        self.assertEqual(self.app.view(self.key)['phase'], 'awaiting_resident')

    def test_lost_receipt_and_competing_grant_never_replay(self):
        first = service.activate(self.config, 'Synthetic')
        other = self.config.with_name('other.json')
        console.save(other, dict(self.grant, id='other'))
        second = service.activate(other, 'Synthetic')
        with patch.object(console.Console, '_launch', side_effect=KeyboardInterrupt) as launch:
            with self.assertRaises(KeyboardInterrupt):
                first.tick()
            self.assertFalse(runner.Resident(self.config).tick())
            with self.assertRaises(ValueError):
                second.tick()
            launch.assert_called_once()
        with patch('time.time', return_value=self.approval['at']+40):
            self.assertEqual(self.app.view(self.key)['phase'], 'stopping')
        self.assertNotIn('job_id', self.app.load(self.key)[1])

    def test_runtime_rejects_unshared_clocks(self):
        with patch.object(sys, 'platform', 'darwin'), patch.object(sys, 'version_info', (3, 9)):
            with self.assertRaisesRegex(ValueError, 'shared macOS'):
                bridge.runtime()
        with patch('subprocess.check_output', return_value=b'-1'), self.assertRaisesRegex(ValueError, 'clock'):
            bridge.runtime(probe=True)

    def admit_without_worker(self):
        value = service.activate(self.config, 'Synthetic')
        with patch.object(console.Console, '_launch', side_effect=lambda *a: self.pending.append(a)):
            self.assertFalse(value.tick())
        console.save(self.folder/(self.state['claim']+'.process.json'),
                     dict(pid=os.getpid(), claim=self.state['claim'], operation='run'))

    def test_expiry_during_locked_context_does_not_materialize(self):
        self.admit_without_worker()
        clock = console.time.time
        calls = []
        def check(*args):
            calls.append(args)
        def now():
            return self.approval['deadline']+1 if len(calls) >= 2 else clock()
        with patch.object(console, 'check_context', side_effect=check), patch('time.time', side_effect=now):
            result = self.process()
        self.assertEqual(result['phase'], 'decision_required')
        self.assertIn('deadline', result['reason'])
        self.assertFalse((self.root/'projects/.local'/('console-'+self.key+'-policy.json')).exists())
        self.assertEqual(self.f.f.cmd('git', 'branch', '--show-current'), self.state['context']['baseline']['branch'])
        self.assertIsNone(result['job_id'])

    def test_expiry_after_policy_does_not_change_branch(self):
        self.admit_without_worker()
        real = self.app.materialize
        clock = console.time.time
        created = []
        def materialize(*args):
            created.append(real(*args))
            return created[-1]
        def now():
            return self.approval['deadline']+1 if created else clock()
        with patch.object(self.app, 'materialize', side_effect=materialize), patch('time.time', side_effect=now):
            result = self.process()
        self.assertTrue(created)
        self.assertEqual(result['phase'], 'decision_required')
        self.assertEqual(self.f.f.cmd('git', 'branch', '--show-current'), self.state['context']['baseline']['branch'])
        self.assertIsNone(result['job_id'])

    def test_unallocated_policy_cannot_start_a_fresh_cli_allowance(self):
        self.admit_without_worker()
        with patch.object(console.jobs, 'submit', side_effect=OSError('interrupted')) as submit:
            result = self.process()
        self.assertEqual(result['phase'], 'decision_required')
        policy, request = submit.call_args.args
        journal = console.jobs.allocation_path(result['job_id'])
        self.assertFalse(journal.exists())
        with self.assertRaisesRegex(ValueError, 'scope'):
            console.jobs.submit(policy, request)
        from delivery_loop import Delivery
        from pathlib import Path
        project = Path(console.read(policy)['routes']['development']['project'])
        with self.assertRaisesRegex(ValueError, 'scope'):
            Delivery(project, self.root/'.local/fresh', 10, 1)
        with console.cancel.bound(self.state['cancel_scope'], self.state['cancel_scope_hash']):
            with patch.object(os, 'getpid', return_value=-1), self.assertRaisesRegex(ValueError, 'admitted'):
                console.jobs.submit(policy, request)
            console.cancel.request(console.cancel.scope(), 'Synthetic stop')
            with self.assertRaises(console.cancel.Cancelled):
                console.jobs.submit(policy, request)
        self.assertFalse(journal.exists())
