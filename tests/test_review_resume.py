"""Synthetic reviews, real local Git; no live model or production acceptance."""
import json
import os
import subprocess
import sys
from pathlib import Path
import shutil
import time
import unittest
from unittest.mock import patch

import test_workflow_jobs as fixtures
import review_resume as r
import workflow_jobs as j
from delivery_evidence import manifest


class ReviewResumeTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.WorkItems(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
        original = self.f.submit()
        process=subprocess.Popen([sys.executable,'-c','pass'],start_new_session=True);process.wait()
        self.dead_pgid=process.pid
        with patch.dict(os.environ,{'DEV_WORKFLOW_GROUP_BOUNDARY':str(self.dead_pgid)}), \
             patch('workflow_job_stage.os.getpid',return_value=-1):
            self.f.process(original['id'])
        self.parent = j.location(original['id']); self.old = self.parent/'delivery/state.json'
        state = j.read(self.old); self.attempt = Path(state['attempts'][-1]['folder'])
        j.save(self.attempt/'browser-result.json', {'status':'PASS','fixture':'synthetic'})
        # Synthetic supervisor timeout after passing verification/publication/CI.
        for name in ['review.json', 'review-format.json', 'review-execution.json']:
            (self.attempt/name).unlink(missing_ok=True)
        for name in ['last_review', 'last_review_path', 'accepted_digest', 'report']:
            state.pop(name, None)
        state['status'] = 'reviewing'; j.save(self.old, state)
        parent = j.read(self.parent/'state.json'); parent.update(status='decision_required', proof={})
        j.save(self.parent/'state.json', parent)
        j.save(self.parent/'watchdog.json', {'status':'finished','returncode':-15,'pgid':self.dead_pgid})
        self.grant = self.f.root/'projects/review-grant.json'
        self.value = {'schema_version':1,'enabled':True,'kind':'review_only','grant_id':'owner-extension-one',
                      'work_item':original['id'],'candidate_sha':state['published_sha'],
                      'candidate_digest':manifest(self.f.f.repo)['digest'],'seconds':300,'repair_cycles':0,
                      'authorization_reference':'Synthetic owner review-only extension; no repairs'}
        j.save(self.grant, self.value)

    def allocate(self):return r.allocate(str(self.grant))

    def process(self, key):
        def launch(*args, **kwargs):
            folder=r.folder_for(key)
            watchdog={'status':'running','pid':os.getpid(),'pgid':os.getpid(),'watchdog':os.getppid()}
            j.save(folder/'watchdog.json',watchdog)
            with patch('review_resume.os.getpgrp',return_value=os.getpid()):r.execute(key)
            j.save(folder/'watchdog.json',{**watchdog,'status':'finished','returncode':0,'reason':'completed'})
            return 0
        with patch('workflow_jobs.execute', side_effect=launch), \
             patch('delivery_loop.Delivery.implement', side_effect=AssertionError('worker forbidden')), \
             patch('delivery_publish.Publisher.publish', side_effect=AssertionError('publication forbidden')):
            return r.run(key)

    def test_resume_only_review_and_handoff_preserves_originals_and_cycles(self):
        before = r.hashes(self.parent/'delivery'); original = (self.parent/'state.json').read_bytes()
        state = self.allocate(); deadline = state['deadline']; workers = (self.f.f.fixture_state/'workers').read_text()
        out = self.process(state['id'])
        self.assertEqual(out['status'], 'awaiting_human_retest', out.get('reason'))
        self.assertEqual(out['original_budget'], j.read(self.old)['budget'])
        self.assertEqual(out['repair_cycles'], 0)
        self.assertEqual(r.hashes(self.parent/'delivery'), before)
        self.assertEqual((self.parent/'state.json').read_bytes(), original)
        self.assertEqual((self.f.f.fixture_state/'workers').read_text(), workers)
        repeated = self.allocate(); self.assertEqual(repeated['deadline'], deadline)
        with patch('workflow_jobs.execute', side_effect=AssertionError('duplicate dispatch')):r.run(state['id'])
        projected = j.status(self.value['work_item'])
        self.assertTrue(projected['canRetest']); self.assertEqual(projected['original_status'],'decision_required')
        note = j.retest(self.value['work_item'],'hold','Synthetic UI test, not owner acceptance')
        self.assertEqual(note['source_sha'],self.value['candidate_sha']); self.assertFalse(note['merge_authorized'])

    def test_foreign_success_cannot_replace_another_interrupted_job(self):
        recovery = self.allocate()
        self.assertEqual(self.process(recovery['id'])['status'], 'awaiting_human_retest')
        other = j.submit(str(self.f.policy), dict(self.f.request, incidentId='other'))
        folder = j.location(other['id'])
        j.save(folder/'state.json', dict(other, status='decision_required'))
        j.save(folder/'review-resume.json', {'id': recovery['id']})
        with self.assertRaisesRegex(ValueError, 'Foreign recovery pointer'):
            j.retest(other['id'], 'pass', 'Foreign result')
        self.assertFalse((folder/'retest.json').exists())
        self.assertTrue(j.status(self.value['work_item'])['canRetest'])

    def test_new_authorization_required_and_cannot_expand_repairs(self):
        for updates in [{'enabled':False},{'repair_cycles':1},{'authorization_reference':''},{'seconds':0}]:
            with self.subTest(updates=updates):
                j.save(self.grant,{**self.value,**updates})
                with self.assertRaises(ValueError):self.allocate()

    def test_real_verdict_or_decision_cannot_be_retried(self):
        for updates in [{'last_review':{'verdict':'changes_requested'}},{'decision_requests':['Owner semantic choice']}]:
            old = self.old.read_bytes(); s=j.read(self.old);s.update(updates);j.save(self.old,s)
            with self.assertRaisesRegex(ValueError,'genuine'):self.allocate()
            self.old.write_bytes(old)
        j.save(self.attempt/'review.json',{'verdict':'changes_requested'})
        with self.assertRaisesRegex(ValueError,'verdict'):self.allocate()

    def test_worker_termination_and_candidate_identity_required(self):
        j.save(self.parent/'watchdog.json',{'status':'running'})
        with self.assertRaisesRegex(ValueError,'termination'):self.allocate()
        j.save(self.parent/'watchdog.json',{'status':'finished','returncode':-15,'pgid':self.dead_pgid})
        self.value['candidate_sha']='0'*40;j.save(self.grant,self.value)
        with self.assertRaisesRegex(ValueError,'exact unchanged'):self.allocate()

    def test_missing_or_mutated_checks_cannot_reuse_tests(self):
        p=self.attempt/'check-0-execution.json';s=j.read(p);s['exit_code']=1;j.save(p,s)
        with self.assertRaisesRegex(ValueError,'passing checks'):self.allocate()

    def test_journal_loss_or_mutated_grant_never_renews_time(self):
        s=self.allocate();j.save(self.grant,{**self.value,'seconds':600})
        with self.assertRaisesRegex(ValueError,'changed'):self.allocate()
        j.save(self.grant,self.value);shutil.rmtree(r.folder_for(s['id']))
        with self.assertRaisesRegex(ValueError,'missing'):self.allocate()

    def test_candidate_or_original_proof_drift_stops_before_review(self):
        s=self.allocate();p=self.attempt/'check-0.log';p.write_text('tampered')
        with self.assertRaisesRegex(ValueError,'proof changed'):self.process(s['id'])

    def test_same_content_new_commit_is_not_same_candidate(self):
        s=self.allocate();self.f.f.cmd('git','commit','--allow-empty','-m','Unreviewed revision')
        with self.assertRaisesRegex(ValueError,'candidate changed'):self.process(s['id'])

    def test_negative_review_stops_without_worker_or_acceptance(self):
        s=self.allocate();(self.f.f.fixture_state/'reject_review').write_text('synthetic genuine rejection')
        out=self.process(s['id']);self.assertEqual(out['status'],'changes_requested')
        self.assertFalse(j.status(self.value['work_item'])['canRetest'])
        self.value['grant_id']='second';self.grant=self.f.root/'projects/.local/second-review-grant.json';self.grant.parent.mkdir(exist_ok=True);j.save(self.grant,self.value)
        with self.assertRaisesRegex(ValueError,'decision'):self.allocate()

    def test_expiry_and_incomplete_dispatch_are_not_replayed(self):
        s=self.allocate()
        with patch('review_resume.time.time',return_value=s['deadline']+1):
            self.assertEqual(self.process(s['id'])['status'],'budget_exhausted')
        self.assertEqual(self.allocate()['deadline'],s['deadline'])

    def test_failed_ci_or_moving_base_never_produces_handoff(self):
        s=self.allocate()
        with patch('delivery_publish.Publisher.ci',return_value={'status':'failed'}):
            out=self.process(s['id'])
        self.assertEqual(out['status'],'decision_required');self.assertNotIn('report',out)

    def test_report_tamper_disables_retest(self):
        s=self.allocate();out=self.process(s['id']);self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'))
        Path(out['report']).write_text('{}')
        with self.assertRaisesRegex(ValueError,'proof changed'):j.retest(self.value['work_item'],'pass','no acceptance')

    def test_lost_dispatch_is_preserved_without_replay(self):
        s=self.allocate();folder=r.folder_for(s['id']);state=j.read(folder/'state.json')
        state['status']='running';j.save(folder/'state.json',state)
        with patch('workflow_jobs.execute',side_effect=AssertionError('replay forbidden')):
            self.assertEqual(r.run(s['id'])['status'],'interrupted')

    def test_added_original_receipt_and_controller_changes_are_detected(self):
        s=self.allocate();extra=self.attempt/'unexpected.json';j.save(extra,{'synthetic':'new evidence'})
        with self.assertRaisesRegex(ValueError,'evidence set changed'):self.process(s['id'])
        extra.unlink();(self.f.root/'changed-controller.txt').write_text('new code')
        with self.assertRaisesRegex(ValueError,'controller changed'):self.process(s['id'])

    def test_group_launch_bookkeeping_does_not_hide_other_environment_drift(self):
        import os
        from delivery_evidence import environment_identity
        with patch.dict(os.environ,{'DEV_WORKFLOW_GROUP_BOUNDARY':'777'}):
            expected=environment_identity()
        with patch.dict(os.environ,{'DEV_WORKFLOW_GROUP_BOUNDARY':'888'}):
            self.assertEqual(r.verification_environment({'pgid':777}),expected)
            with patch.dict(os.environ,{'MODEL_ID':'different'}):
                self.assertNotEqual(r.verification_environment({'pgid':777}),expected)

    def test_interrupted_recovery_with_final_verdict_cannot_be_replaced(self):
        state=self.allocate();folder=r.folder_for(state['id'])
        p=folder/'delivery/attempt-001';p.mkdir(parents=True)
        j.save(p/'review.json',{'verdict':'changes_requested','blocking_findings':['real issue']})
        r.checkpoint(folder,state,'interrupted')
        self.value['grant_id']='new-review';self.grant=self.f.root/'projects/.local/new-grant.json';self.grant.parent.mkdir(exist_ok=True);j.save(self.grant,self.value)
        with self.assertRaisesRegex(ValueError,'verdict/decision'):self.allocate()

    def test_mutable_status_and_report_cannot_forge_acceptance(self):
        s=self.allocate();folder=r.folder_for(s['id']);state=j.read(folder/'state.json')
        state.update(status='awaiting_human_retest',proof={},report='forged')
        j.save(folder/'state.json',state)
        with self.assertRaisesRegex(ValueError,'outcome'):j.status(self.value['work_item'])

    def test_finished_watchdog_without_group_identity_is_not_termination_proof(self):
        j.save(self.parent/'watchdog.json',{'status':'finished','returncode':-15,'pgid':None})
        with self.assertRaisesRegex(ValueError,'process-group identity'):self.allocate()

    def test_editing_running_state_to_queued_cannot_dispatch_again(self):
        s=self.allocate();folder=r.folder_for(s['id'])
        tombstone= self.f.root/'.local/review-resume-journal'/(s['id']+'.dispatch.json')
        j.save(tombstone,{'id':s['id']})
        with patch('workflow_jobs.execute',side_effect=AssertionError('duplicate worker')):
            with self.assertRaisesRegex(ValueError,'already dispatched'):r.run(s['id'])

    def test_internal_execute_cannot_bypass_dispatch(self):
        s=self.allocate();folder=r.folder_for(s['id']);s['status']='running';j.save(folder/'state.json',s)
        with self.assertRaisesRegex(ValueError,'dispatch tombstone'):r.execute(s['id'])

    def test_internal_worker_identity_and_single_claim_required(self):
        s=self.allocate();folder=r.folder_for(s['id']);s['status']='running';j.save(folder/'state.json',s)
        journal=self.f.root/'.local/review-resume-journal'
        j.save(journal/(s['id']+'.dispatch.json'),{'id':s['id']})
        j.save(folder/'watchdog.json',{'status':'running','pid':-1,'pgid':-1,'watchdog':-1})
        with self.assertRaisesRegex(ValueError,'supervisor/worker'):r.execute(s['id'])
        identity={'status':'running','pid':os.getpid(),'pgid':os.getpid(),'watchdog':os.getppid()}
        j.save(folder/'watchdog.json',identity)
        with patch('review_resume.os.getpgrp',return_value=os.getpid()):
            r.claim_worker(folder,s)
            with self.assertRaises(FileExistsError):r.claim_worker(folder,s)

    def test_check_alias_cannot_replace_required_original_check(self):
        p=self.attempt/'check-0-execution.json';p.rename(self.attempt/'check-00-execution.json')
        with self.assertRaisesRegex(ValueError,'All original checks'):self.allocate()

    def test_success_requires_sealed_clean_supervisor_completion(self):
        s=self.allocate();out=self.process(s['id']);self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'))
        path=r.folder_for(s['id'])/'watchdog.json';raw=path.read_bytes();watchdog=j.read(path)
        for change in [{'status':'running'},{'returncode':-15}]:
            j.save(path,{**watchdog,**change})
            with self.assertRaisesRegex(ValueError,'supervisor proof changed'):j.status(self.value['work_item'])
        path.write_bytes(raw)
        seal=self.f.root/'.local/review-resume-journal'/(s['id']+'.supervisor.json');seal.unlink()
        self.assertFalse(j.status(self.value['work_item'])['canRetest'])

    def test_failed_supervision_cannot_be_upgraded_by_editing_watchdog(self):
        s=self.allocate();folder=r.folder_for(s['id'])
        def failed_launch(*args,**kwargs):
            watchdog={'status':'running','pid':os.getpid(),'pgid':os.getpid(),'watchdog':os.getppid()}
            j.save(folder/'watchdog.json',watchdog)
            with patch('review_resume.os.getpgrp',return_value=os.getpid()):r.execute(s['id'])
            j.save(folder/'watchdog.json',{**watchdog,'status':'finished','reason':'deadline_or_interrupt','returncode':-15})
            return 2
        with patch('workflow_jobs.execute',side_effect=failed_launch):
            with self.assertRaisesRegex(ValueError,'clean termination'):r.run(s['id'])
        p=folder/'watchdog.json';w=j.read(p);j.save(p,{**w,'reason':'completed','returncode':0})
        with self.assertRaisesRegex(ValueError,'clean termination'):j.status(self.value['work_item'])
