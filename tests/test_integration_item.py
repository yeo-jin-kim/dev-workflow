"""Disposable W3 jobs. Local Git, synthetic model, validator and GitHub receipts."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import test_workflow_jobs as work
import integration_item as integration
from test_approved_queue import synthetic_browser
from approved_queue import verify_browser
from workflow_jobs import read, save, submit, retest, location, sha
from delivery_evidence import git, manifest


class Combined(unittest.TestCase):
    def setUp(self):
        self.case = work.WorkItems()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.f = self.case.f
        self.f.browser_mock.side_effect = synthetic_browser
        verifier = patch('approved_queue.verify_browser', verify_browser)
        verifier.start()
        self.addCleanup(verifier.stop)
        self.controller = self.case.root
        self.projects = self.controller / 'projects/.local'
        self.contracts = self.controller / 'contracts/.local'
        for path in (self.projects, self.contracts):
            path.mkdir()
        self.project = self.projects / 'combined.json'
        self.policy = self.projects / 'job.json'
        self.request = dict(self.case.request, incidentId='combine')
        self.target = self.f.base / 'combined'
        self.base = git(self.f.repo, 'rev-parse', 'HEAD')

    def checkout(self, root, branch):
        self.f.cmd('git', 'clone', '-q', '-b', 'main', str(self.f.remote), str(root))
        for key, value in [('user.name', 'Fixture'), ('user.email', 'fixture@example.invalid')]:
            git(root, 'config', key, value)
        git(root, 'checkout', '-qb', branch)

    def prepare(self, *, broken=False, decide=True):
        other = self.f.base / 'other'
        self.checkout(other, 'other')
        cfg = read(self.case.project)
        second_contract = self.contracts / 'second.json'
        second_project = self.projects / 'other.json'
        second_policy = self.projects / 'other-job.json'
        second = self.f.contract.read_text().replace('task.txt', 'other.txt').replace('impl.md', 'other.md')
        save(second_contract, json.loads(second))
        save(second_project, dict(cfg, root=str(other), contract=str(second_contract),
                                  delivery=dict(cfg['delivery'], head='other')))
        save(second_policy, dict(self.case.cfg, routes={'task': dict(self.case.cfg['routes']['task'],
                                                                   project=str(second_project))}))
        a = self.case.process(self.case.submit()['id'])
        self.assertTrue(a['canRetest'], a.get('reason'))
        if decide:
            retest(a['id'], 'pass', 'Inspected synthetic first delivery')
        fake = self.f.bindir / 'codex'
        other_fake = work.fixture.FAKE.replace('task.txt', 'other.txt').replace('impl.md', 'other.md')
        fake.write_text(other_fake.replace("['git','diff','--name-only',baseline]",
                                           "['git','ls-files','--others','--exclude-standard']"))
        with patch.dict(os.environ, FIXTURE_TARGET=str(other)):
            b = self.case.process(submit(str(second_policy), dict(self.case.request, incidentId='two'))['id'])
        self.assertTrue(b['canRetest'], b.get('reason'))
        fake.write_text(work.fixture.FAKE)
        self.checkout(self.target, 'integration')
        os.environ['FIXTURE_TARGET'] = str(self.target)
        self.originals = [self.f.repo, other]
        self.before = self.snapshot()
        heads = [dict(work_item=s['id'], branch=s['source_branch'], head=s['source_sha'], reads=[],
                      writes=paths, interfaces=[], human=i == 0) for i, (s, paths) in enumerate(
                      [(a, ['task.txt', 'impl.md']), (b, ['other.txt', 'other.md'])])]
        self.plan = dict(repository=cfg['delivery']['repository'], base=self.base, heads=heads,
                         regression=0, interaction=1, resources=['test-store'])
        contract = read(self.f.contract)
        contract['allowed_paths'] += heads[1]['writes']
        op = '==' if broken else '!='
        contract['checks'].append([sys.executable, '-c',
            'import socket,sys; from pathlib import Path; '
            'a,b,port=sys.argv[1:]; assert Path(a).is_dir() and Path(b).is_dir() and a!=b; '
            's=socket.socket(); s.bind(("127.0.0.1",int(port))); s.close(); '
            'x=Path("task.txt").read_text(); y=Path("other.txt").read_text(); '
            'assert x.startswith("good") and y.startswith("good") and x ' + op + ' y',
            '{test_store}', '{derived_data}', '{test_port}'])
        path = self.contracts / 'integration.json'
        save(path, contract)
        save(self.project, dict(cfg, root=str(self.target), contract=str(path),
                                delivery=dict(cfg['delivery'], head='integration'),
                                integration_sha256=sha(self.plan)))
        self.route = dict(self.case.cfg['routes']['task'], project=str(self.project),
                          integration=self.plan, allowed_incident_ids=['combine'])
        self.pin()

    def pin(self):
        save(self.project, dict(read(self.project), integration_sha256=sha(self.plan)))
        save(self.policy, dict(self.case.cfg, routes={'task': self.route}))

    def snapshot(self):
        return [(git(p, 'rev-parse', 'HEAD'), manifest(p)['digest'], git(p, 'status', '--porcelain'))
                for p in self.originals]

    def process(self):
        allocated = submit(str(self.policy), self.request)
        result = self.case.process(allocated['id'])
        self.assertEqual(result['deadline'], allocated['deadline'])
        self.assertEqual(self.snapshot(), self.before)
        self.assertEqual((self.f.fixture_state / 'workers').read_text(), '2')
        self.assertFalse(result['merge_authorized'] or result['production_apply_authorized'])
        return result

    def test_combined_revision_gets_fresh_gates_and_human_decision(self):
        self.prepare()
        result = self.process()
        self.assertTrue(result['canRetest'], result.get('reason'))
        head = result['source_sha']
        self.assertNotIn('retest', result)
        self.assertEqual(result['integration'], integration.lineage(self.plan, head))
        report = read(result['report'])
        self.assertEqual(report['identity']['integration'], result['integration'])
        self.assertEqual(report['ci']['head'], head)
        self.assertEqual(report['review']['verdict'], 'pass')
        self.assertEqual(len(report['verification'][-1]['checks']), 2)
        self.assertEqual(report['verification'][-1]['browser']['status'], 'PASS')
        self.assertEqual(report['budget']['cycles'], 1)
        self.assertEqual(git(self.f.remote, 'rev-parse', 'refs/heads/integration'), head)
        self.assertEqual(git(self.f.remote, 'rev-parse', 'refs/heads/main'), self.base)
        for source in reversed(self.plan['heads']):
            self.assertEqual(git(self.target, 'rev-parse', head + '^2'), source['head'])
            head = git(self.target, 'rev-parse', head + '^1')
        self.assertEqual(head, self.base)
        note = retest(result['id'], 'pass', 'Synthetic combined case inspected')
        self.assertEqual(note['source_sha'], result['source_sha'])
        self.assertFalse(note['merge_authorized'])
        again = submit(str(self.policy), self.request)
        self.assertEqual(again['deadline'], result['deadline'])
        git(self.f.remote, 'update-ref', 'refs/heads/main', result['source_sha'])
        with self.assertRaisesRegex(ValueError, 'ref changed'):
            retest(result['id'], 'pass', 'Do not accept stale integration')

    def test_clean_merge_broken_interaction_preserves_originals_without_push(self):
        self.prepare(broken=True)
        result = self.process()
        self.assertEqual(result['status'], 'decision_required')
        self.assertIn('checks_and_validate', result['reason'])
        self.assertFalse(result['canRetest'])
        self.assertEqual(git(self.target, 'status', '--porcelain'), '')
        self.assertEqual(result['integration']['combined'], git(self.target, 'rev-parse', 'HEAD'))
        self.assertFalse(git(self.target, 'ls-remote', 'origin', 'refs/heads/integration'))
        attempt = location(result['id']) / 'delivery/integration'
        self.assertEqual(read(attempt / 'check-0-execution.json')['exit_code'], 0)
        self.assertNotEqual(read(attempt / 'check-1-execution.json')['exit_code'], 0)
        self.assertFalse((attempt / 'review.json').exists())
        self.assertEqual(self.case.process(result['id'])['status'], 'decision_required')

    def test_approval_scope_head_order_and_missing_human_pass(self):
        self.prepare(decide=False)
        self.plan['heads'].reverse()
        save(self.policy, dict(self.case.cfg, routes={'task': self.route}))
        with self.assertRaisesRegex(ValueError, 'pinned'):
            submit(str(self.policy), self.request)
        self.plan['heads'].reverse()
        self.plan['heads'][1]['reads'] = ['TASK.txt']
        self.pin()
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            submit(str(self.policy), self.request)
        self.plan['heads'][1]['reads'] = []
        self.pin()
        with self.assertRaises(ValueError):
            submit(str(self.policy), dict(self.request, incidentId='second-grant'))
        result = self.process()
        self.assertIn('human decision', result['reason'])
        self.assertEqual(git(self.target, 'rev-parse', 'HEAD'), self.base)

    def test_base_advance_after_checks_blocks_before_publication(self):
        self.prepare()
        original = work.fixture.Delivery.publish_unaccepted_candidate

        def advance(delivery):
            git(self.f.remote, 'update-ref', 'refs/heads/main', self.plan['heads'][0]['head'])
            return original(delivery)

        with patch.object(work.fixture.Delivery, 'publish_unaccepted_candidate', advance):
            result = self.process()
        self.assertEqual(result['status'], 'decision_required')
        self.assertRegex(result['reason'], 'base changed|ref changed')
        self.assertFalse(git(self.target, 'ls-remote', 'origin', 'refs/heads/integration'))
        self.assertEqual(git(self.target, 'rev-parse', 'HEAD'), result['integration']['combined'])

    def test_interrupted_merge_preserves_checkout_and_never_replays(self):
        self.prepare()
        hook = self.target / '.git/hooks/pre-merge-commit'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o700)
        result = self.process()
        self.assertEqual(result['status'], 'decision_required')
        self.assertIn('preparation failure', result['reason'])
        self.assertFalse(result['canRetest'])
        pending = git(self.target, 'rev-parse', 'MERGE_HEAD')
        self.assertEqual(pending, self.plan['heads'][0]['head'])
        self.assertFalse(git(self.target, 'ls-remote', 'origin', 'refs/heads/integration'))
        self.case.process(result['id'])
        self.assertEqual(git(self.target, 'rev-parse', 'MERGE_HEAD'), pending)

    def test_dedicated_grant_and_test_storage(self):
        from delivery_loop import Delivery
        self.prepare()
        with self.assertRaises(ValueError):
            Delivery(self.project, self.f.base / 'unapproved')
        command = ['check', '{test_store}', '{derived_data}', '{test_port}']
        first, second = [integration.isolated_check(command, self.f.base, i) for i in (1, 2)]
        self.assertEqual(first[-1], '0')
        self.assertEqual(len(set(first[1:3] + second[1:3])), 4)
        with patch.object(integration, 'check_sources', side_effect=ValueError('stale source')):
            result = self.process()
        self.assertEqual(result['status'], 'decision_required')
        self.assertIn('stale source', result['reason'])

    def test_redirected_push_cannot_publish_to_other_repository(self):
        self.prepare()
        foreign = self.f.base / 'foreign.git'
        git(self.target, 'init', '--bare', '-q', str(foreign))
        git(self.target, 'remote', 'set-url', '--push', 'origin', str(foreign))
        result = self.process()
        self.assertFalse(git(foreign, 'for-each-ref'))
        self.assertFalse(result['canRetest'])
        self.assertIn('push destination', result['reason'])

    def test_hook_cannot_omit_an_approved_source_file(self):
        self.prepare()
        from delivery_evidence import Recorder
        original = Recorder.command

        def omit_file(recorder, argv, label, **kwargs):
            code = original(recorder, argv, label, **kwargs)
            if label == 'combine-1' and not code:
                # Simulate a hook that produces a clean but incomplete merge tree.
                git(self.target, 'rm', '-q', 'other.md')
                git(self.target, 'commit', '-q', '--amend', '--no-edit')
                self.assertFalse(git(self.target, 'status', '--porcelain'))
            return code

        with patch.object(Recorder, 'command', omit_file):
            result = self.process()
        self.assertFalse(result['canRetest'])
        self.assertIn('source tree', result['reason'])
        self.assertFalse(git(self.target, 'ls-remote', 'origin', 'refs/heads/integration'))

    def test_withdrawn_source_decision_blocks_combined_reuse(self):
        import workflow_jobs as jobs
        self.prepare()
        result = self.process()
        self.assertTrue(result['canRetest'], result.get('reason'))
        retest(result['id'], 'pass', 'Synthetic integration inspected')
        retest(self.plan['heads'][0]['work_item'], 'hold', 'Withdraw source decision')
        self.assertFalse(jobs.status(result['id'])['canRetest'])
        with self.assertRaises(ValueError):
            jobs.revalidate(result['id'], 'No recertification on stale approval')
        with self.assertRaises(ValueError):
            integration.rules.verified_source(result['id'], self.plan['repository'], result['source_sha'], human=True)
