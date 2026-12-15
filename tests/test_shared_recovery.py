"""Kill disposable managed controllers only. Real Git, watchdog and synthetic W1 providers."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import test_shared_dispatch as fixtures
from test_shared_dispatch import configure, rows, jobs, sha, durable, cancel

TOOLS = Path(__file__).resolve().parents[1] / 'tools'


class Recovery(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.work.WorkItems()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.app = self.f.f
        self.root, self.target, self.path = self.f.root, self.app.repo, self.f.policy
        self.key = sha(dict(policy=str(self.path), incident='one'))
        self.folder = jobs.location(self.key)
        self.marker = self.app.base / 'killed'
        self.private = self.target / '.local/backup'
        self.private.parent.mkdir()
        self.private.write_bytes(b'private fixture')
        shutil.copytree(TOOLS, self.root / 'tools', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(TOOLS.parent / 'schemas', self.root / 'schemas', dirs_exist_ok=True)
        (self.root / '.gitignore').write_text('.local/\n__pycache__/\n*.pyc\n')
        browser = self.app.bindir / 'synthetic-browser'
        browser.write_text("""#!/usr/bin/env python3
import sys
print('Synthetic Chrome' if '--version' in sys.argv else '<pre id="results">{"status":"PASS","userAgent":"HeadlessChrome synthetic fixture"}</pre>')
""")
        browser.chmod(0o755)
        project = jobs.read(self.f.project)
        project['browser']['prepare'] = [sys.executable, '-c',
            'from pathlib import Path; import sys; p=Path(sys.argv[1]); p.mkdir(parents=True, exist_ok=True); '
            '(p/"index.html").write_text("synthetic browser fixture")', '{evidence}/browser']
        durable(self.f.project, project)

    def instrument(self, module, line, condition='True', after=False, capture_child=False):
        # Fault points exist ONLY in the disposable copy before it is pinned.
        file = self.root / 'tools' / (module + '.py')
        source = file.read_text().splitlines()
        index, = [i for i, text in enumerate(source) if text.strip() == line]
        indent = source[index][:len(source[index]) - len(line)]
        snippet = f"""if {condition}:
    import os as fault_os
    from pathlib import Path as FaultPath
    FaultPath({str(self.marker)!r}).write_text(str(fault_os.getpid()))
    fault_os.kill(fault_os.getpid(), 9)"""
        if capture_child:
            snippet = snippet.replace('str(fault_os.getpid())', 'str(process.pid)')
        source.insert(index + int(after), '\n'.join(indent + text for text in snippet.splitlines()))
        file.write_text('\n'.join(source) + '\n')

    def prepare(self):
        configure(self, 'work', {'work': [self.key, sha(self.f.request)]})
        self.initial = self.f.submit()
        self.allocation = jobs.allocation_path(self.key).read_bytes()
        self.main = self.app.cmd('git', 'rev-parse', 'main', cwd=self.app.remote)

    def cli(self, action):
        return subprocess.run([sys.executable, '-B', str(self.root / 'tools/workflow_jobs.py'),
                               action, '--id', self.key], cwd=self.root, capture_output=True,
                              text=True, timeout=80, start_new_session=True)

    def check_restart(self, phase, *, workers=0, pushed=False, charged=True, child=False, orphan=False, killed_watchdog=False):
        self.prepare()
        result = self.cli('run')
        state = jobs.read(self.folder / 'state.json')
        self.assertTrue(self.marker.exists(), (result.stderr[-400:], state.get('reason')))
        self.assertEqual(result.returncode, 0 if child or killed_watchdog else -signal.SIGKILL)
        if child:
            self.assertEqual(int(self.marker.read_text()), jobs.read(self.folder / 'watchdog.json')['pid'])
            self.assertEqual(jobs.read(self.folder / 'watchdog.json')['returncode'], -signal.SIGKILL)
        # A watchdog whose parent died before acknowledgement must leave first.
        transfers = []
        if phase != 'unverified':
            with self.store.observation() as events:
                transfers = [e['data'] for e in events if e['kind'] == 'transfer']
        if orphan:
            transfers.append(dict(pid=int(self.marker.read_text())))
        for event in transfers:
            end = time.monotonic() + 10
            while cancel.group_members(event['pid']) and time.monotonic() < end:
                time.sleep(.02)
            self.assertFalse(cancel.group_members(event['pid']))
        before = {p: p.read_bytes() for p in Path(self.store.path).iterdir()}
        saved = (self.folder / 'state.json').read_bytes()
        work = (self.target / 'task.txt').read_bytes()
        head = self.app.cmd('git', 'rev-parse', 'HEAD')
        for action in ('status', 'run', 'status'):
            observed = self.cli(action)
            if action == 'run' and observed.returncode:
                self.assertRegex(observed.stderr, 'Already reserved|FileExistsError|inventory mismatch|no replay')
                continue
            self.assertEqual(observed.returncode, 0, observed.stderr)
            view = json.loads(observed.stdout)
            self.assertEqual(view['deadline'], self.initial['deadline'])
            self.assertEqual(view['deadline_monotonic'], self.initial['deadline_monotonic'])
            self.assertEqual(view['canRetest'], phase == 'receipt_verified')
            self.assertEqual(view['reconciliation']['phase'], phase, view.get('reason'))
            self.assertFalse(view['reconciliation']['release'] or view['reconciliation']['replay'])
            self.assertFalse(view['merge_authorized'])
        self.assertEqual(before, {p: p.read_bytes() for p in Path(self.store.path).iterdir()})
        self.assertEqual(jobs.allocation_path(self.key).read_bytes(), self.allocation)
        self.assertEqual((self.folder / 'state.json').read_bytes(), saved)
        self.assertEqual(self.private.read_bytes(), b'private fixture')
        self.assertEqual((self.target / 'task.txt').read_bytes(), work)
        self.assertEqual(self.app.cmd('git', 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.app.cmd('git', 'rev-parse', 'main', cwd=self.app.remote), self.main)
        actual = self.app.cmd('git', 'ls-remote', 'origin', 'refs/heads/work')
        self.assertEqual(actual, head + '\trefs/heads/work' if pushed else '')
        counter = self.app.fixture_state / 'workers'
        self.assertEqual(int(counter.read_text()) if counter.exists() else 0, workers)
        if phase != 'unverified':
            receipts = rows(self.store, 'reservation')
            self.assertEqual(len(receipts), int(charged))
            if charged:
                self.assertEqual(receipts[0]['terms'], jobs.read(self.folder / 'ticket.json')['terms'])
                self.assertEqual(sha(receipts[0]), view['reconciliation']['reservation'])
        return view

    def test_expired_work_deadline_precedes_charge(self):
        configure(self, 'work', {'work': [self.key, sha(self.f.request)]})
        state = jobs.submit(str(self.path), self.f.request, deadline=time.time()+20)
        with patch('time.time', return_value=state['deadline']+1), self.assertRaises(TimeoutError):
            jobs.run(self.key)
        self.assertFalse((self.folder / 'admitting.json').exists())
        self.assertFalse(rows(self.store, 'reservation'))

    def test_expiry_during_marker_precedes_charge(self):
        configure(self, 'work', {'work': [self.key, sha(self.f.request)]})
        state = jobs.submit(str(self.path), self.f.request, deadline=time.time()+20)
        now = time.time
        marker = self.folder / 'admitting.json'
        with patch('time.time', side_effect=lambda: state['deadline']+1 if marker.exists() else now()):
            with self.assertRaises(TimeoutError):
                jobs.run(self.key)
        self.assertTrue(marker.exists())
        self.assertFalse(rows(self.store, 'reservation'))
        with self.assertRaisesRegex(ValueError, 'no replay'):
            jobs.run(self.key)

    def test_changed_request_before_charge(self):
        self.prepare()
        durable(self.folder / 'request.json', dict(self.f.request, summary='Changed'))
        with self.assertRaisesRegex(ValueError, 'request evidence'):
            jobs.run(self.key)
        self.assertFalse(rows(self.store, 'reservation'))

    def test_unsealed_managed_work_cannot_import_review(self):
        import review_resume
        self.prepare()
        durable(self.folder / 'state.json', dict(self.initial, status='decision_required'))
        with self.assertRaisesRegex(ValueError, 'original completion'):
            review_resume.parent_inputs(self.key)
        durable(self.folder / 'review-resume.json', dict(id=sha('foreign')))
        with self.assertRaisesRegex(ValueError, 'original completion'):
            jobs.retest(self.key, 'pass', 'Cannot use a foreign result')
        self.assertFalse((self.folder / 'retest.json').exists())

    def test_lost_state_does_not_renew_allocation(self):
        self.prepare()
        (self.folder / 'state.json').unlink()
        with self.assertRaisesRegex(ValueError, 'state missing'):
            self.f.submit()
        self.assertNotEqual(self.cli('run').returncode, 0)
        self.assertFalse(rows(self.store, 'reservation'))
        self.assertEqual(jobs.allocation_path(self.key).read_bytes(), self.allocation)

    def test_before_reservation(self):
        self.instrument('shared_journal', "event = dict(kind=kind, previous=self.tip, data=data)",
                        "kind == 'reservation'")
        self.check_restart('admission_uncertain', charged=False)

    def test_torn_reservation(self):
        self.instrument('shared_journal', "durable(path / f'{number}.json', encoded, exclusive=True)",
                        "kind == 'reservation'", after=True)
        self.check_restart('unverified')
        with self.assertRaisesRegex(ValueError, 'inventory'):
            rows(self.store, 'reservation')

    def test_after_reservation(self):
        self.instrument('shared_reservation', "journal.append('reservation', receipt)", after=True)
        self.check_restart('reserved')

    def test_before_spawn(self):
        self.instrument('shared_dispatch', 'process = subprocess.Popen(argv, env=env, **kwargs)')
        self.check_restart('spawn_uncertain')

    def test_spawn_before_transfer(self):
        self.instrument('shared_dispatch', 'process = subprocess.Popen(argv, env=env, **kwargs)',
                        after=True, capture_child=True)
        self.check_restart('spawn_uncertain', orphan=True)

    def test_worker_spawn_before_transfer(self):
        self.instrument('shared_dispatch', 'process = subprocess.Popen(argv, env=env, **kwargs)',
                        "role == 'worker'", after=True, capture_child=True)
        self.check_restart('spawn_uncertain', orphan=True, killed_watchdog=True)

    def test_after_transfer(self):
        self.instrument('shared_journal', "durable(path / 'head.json', self.root._head(number, sha(event)))", "kind == 'transfer'", after=True)
        self.check_restart('spawn_uncertain')

    def test_dirty_files_survive_worker_crash(self):
        self.instrument('delivery_publish', "self.capture(['git', '--literal-pathspecs', 'add', '--all', '--', *paths], 'stage-reviewed-paths')")
        self.check_restart('spawn_uncertain', workers=1, child=True)
        self.assertTrue(self.app.cmd('git', 'status', '--porcelain'))
        self.assertTrue((self.target / 'task.txt').read_text().startswith('good'))

    def test_before_push(self):
        self.instrument('shared_journal', "durable(path / 'head.json', self.root._head(number, sha(event)))", "kind == 'publication_intent'", after=True)
        self.check_restart('publication_uncertain', workers=1, child=True)

    def test_after_push_before_confirmation(self):
        self.instrument('delivery_publish', 'confirm(intent)')
        self.check_restart('publication_uncertain', workers=1, child=True, pushed=True)

    def test_after_push_confirmation(self):
        self.instrument('delivery_publish', 'confirm(intent)', after=True)
        self.check_restart('published_unsealed', workers=1, child=True, pushed=True)

    def test_before_work_receipt(self):
        self.instrument('shared_recovery', "journal.append('work_receipt', proof)")
        self.check_restart('published_unsealed', workers=1, pushed=True)
        self.assertEqual(jobs.read(self.folder / 'state.json')['status'], 'awaiting_human_retest')
        with self.assertRaisesRegex(ValueError, 'No verified'):
            jobs.retest(self.key, 'pass', 'Cannot accept unsealed result')
        import shared_recovery
        with self.store._locked() as journal:
            token = sha(next(e['data'] for e in journal.events if e['kind'] == 'reservation'))
            events = [e for e in journal.events if e['data'].get('receipt') == token]
            last, _ = shared_recovery._publications(events, token)
            with self.assertRaisesRegex(ValueError, 'owner proof'):
                shared_recovery._proof(self.folder, jobs.read(self.folder / 'state.json'),
                                       events, last, token, sha('lost handle'))

    def test_torn_work_receipt(self):
        self.instrument('shared_journal', "durable(path / f'{number}.json', encoded, exclusive=True)",
                        "kind == 'work_receipt'", after=True)
        self.check_restart('unverified', workers=1, pushed=True)

    def test_after_work_receipt_and_conflicts(self):
        self.instrument('shared_recovery', "journal.append('work_receipt', proof)", after=True)
        self.check_restart('receipt_verified', workers=1, pushed=True)
        job = self.folder / 'watchdog.json'
        value = jobs.read(job)
        for change in (dict(pid=os.getpid()), dict(watchdog=os.getpid()), dict(reason='deadline_or_interrupt')):
            durable(job, dict(value, **change))
            self.assertFalse(jobs.status(self.key)['canRetest'])
        job.unlink()
        self.assertFalse(jobs.status(self.key)['canRetest'])
        durable(job, value)
        self.assertTrue(jobs.status(self.key)['canRetest'])
        ticket = self.folder / 'ticket.json'
        archived = jobs.read(ticket)
        durable(ticket, dict(archived, entry='other'))
        self.assertFalse(jobs.status(self.key)['canRetest'])
        durable(ticket, archived)
        receipt, = rows(self.store, 'work_receipt')
        with self.store._locked() as journal:
            journal.append('work_receipt', dict(receipt, owner=os.getpid()))
        self.assertFalse(jobs.status(self.key)['canRetest'])
        self.assertFalse(jobs.run(self.key)['canRetest'])
