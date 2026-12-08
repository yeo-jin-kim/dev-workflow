"""Revision-bound review/quality gates and real-Git chained synthetic delivery."""
import json
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import human_review as human
import workflow_health as health
import goal_sequence as sequence
import test_workflow_jobs as fixtures


class ReviewAndHealth(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve();(self.root/'.local').mkdir();(self.root/'projects').mkdir()
        p=patch.object(human.jobs,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        self.report=self.root/'.local/report.json';self.r={'report_id':'report','source_sha':'head','target_sha':'base','reviewed_digest':'digest'};self.report.write_text(json.dumps(self.r))
        self.state={'id':'a'*64,'canRetest':True,'status':'awaiting_human_retest','report':str(self.report),'source_sha':'head','candidate_digest':'digest'}
        p=patch.object(human.jobs,'status',return_value=self.state);p.start();self.addCleanup(p.stop)
        p=patch('review_intake.ROOT',self.root);p.start();self.addCleanup(p.stop)
        self.guide=self.root/'projects/guide.json';self.g={'schema_version':1,'purpose':{'en':'Purpose','ko':'목적'},'before':{'en':'Before','ko':'이전'},'expected':{'en':'Expected','ko':'기대'},'steps':[{'en':'Try','ko':'확인'}]};self.guide.write_text(json.dumps(self.g))
    def test_guide_binding_and_tamper_never_authorize_a_different_revision(self):
        value=human.attach(self.state['id'],self.guide,'Synthetic operator guide')
        self.assertEqual(human.resolve(self.state['id'],self.r)['status'],'current')
        self.assertEqual(human.resolve(self.state['id'],dict(self.r,source_sha='different'))['status'],'stale')
        folder=self.root/'.local/review-guides'/self.state['id'];path=folder/(value['digest']+'.json');data=json.loads(path.read_text());data['guide']['expected']['ko']='변조';path.write_text(json.dumps(data))
        self.assertEqual(human.resolve(self.state['id'],self.r)['status'],'invalid')
    def test_incomplete_translation_and_stale_candidate_refused(self):
        del self.g['expected']['ko'];self.guide.write_text(json.dumps(self.g))
        with self.assertRaises(ValueError):human.attach(self.state['id'],self.guide,'reference')
        self.state['canRetest']=False
        with self.assertRaises(ValueError):human.attach(self.state['id'],self.guide,'reference')
    def test_quality_registration_is_idempotent_and_not_owner_acceptance(self):
        first=health.record(self.state['id'],'incident','Synthetic evidence')
        self.assertEqual(first,health.record(self.state['id'],'incident','Synthetic evidence'))
        self.assertFalse(first['owner_accepted']);self.assertFalse(first['merge_authorized'])
        self.state['retest']={'decision':'hold','source_sha':'head','candidate_digest':'digest'}
        with self.assertRaises(ValueError):health.record(self.state['id'],'incident','Synthetic evidence')
    def test_failed_replay_only_notifies_once_and_never_dispatches(self):
        evidence=self.root/'.local/replay.json';evidence.write_text('{"result":"failed"}')
        with patch('resident_runner.ROOT',self.root),patch.object(human.jobs,'run',side_effect=AssertionError('No automatic repair')):
            a=health.observe('incident',False,evidence,'Controlled failed comparator')
            self.assertEqual(a,health.observe('incident',False,evidence,'Controlled failed comparator'))
            self.assertEqual(len(list((self.root/'.local/notifications').glob('*.json'))),1)
        self.assertFalse(a['execution_authorized'])


class SameCheckoutChain(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.WorkItems();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.root
        p=patch.object(sequence,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        self.plan=self.root/'projects/chain.json';self.cfg={'schema_version':1,'enabled':True,'id':'real-git-chain','total_seconds':600,'max_reserved_cycles':6,'tasks':[]}
        for name in ['first','second']:
            self.cfg['tasks'].append({'id':name,'policy':str(self.f.policy),'advance_on':'verified_delivery','request':{'incidentId':name,'route':'task','summary':'Synthetic chained edit','payload':{}}})
        self.cfg['tasks'][1]['baseline_from']='first';self.plan.write_text(json.dumps(self.cfg))
    def test_two_commits_advance_without_new_checkout_and_history_stays_checked(self):
        key=sequence.approve(self.plan,'Synthetic approved same-checkout chain')['id']
        original_run=sequence.jobs.run
        def run(key):
            with patch('workflow_jobs.execute',side_effect=lambda *args,**kw: fixtures.stage.execute(key) or 0):return original_run(key)
        with patch.object(sequence.jobs,'run',side_effect=run):
            result=sequence.run(key)
        self.assertEqual(result['status'],'completed',result.get('reason'))
        self.assertEqual(int((self.f.f.fixture_state/'workers').read_text()),2)
        first,second=result['tasks'].values();self.assertNotEqual(first['source_sha'],second['source_sha'])
        self.assertEqual(sequence.run(key)['status'],'completed')
        metrics=health.summary();self.assertEqual(metrics['recorded_deliveries'],2);self.assertEqual(metrics['current_verified'],1);self.assertEqual(metrics['recorded_delivery_rate'],1.0)
        # A raw proof edit is not excused by the verified successor.
        state=json.loads((sequence.jobs.location(first['job_id'])/'state.json').read_text())
        proof=Path(next(iter(state['proof'])));proof.write_text(proof.read_text()+' ')
        self.assertEqual(sequence.run(key)['status'],'decision_required')
    def test_baseline_reference_must_be_previous_task(self):
        self.cfg['tasks'][1]['baseline_from']='not-a-task';self.plan.write_text(json.dumps(self.cfg))
        with self.assertRaises(ValueError):sequence.approve(self.plan,'Synthetic invalid chain')

    def test_required_project_guide_is_attached_without_fabricating_acceptance(self):
        guide=self.root/'projects/review-guide.json'
        guide.write_text(json.dumps({'schema_version':1,'purpose':{'en':'Purpose','ko':'목적'},'before':{'en':'Before','ko':'이전'},'expected':{'en':'Expected','ko':'기대'},'steps':[{'en':'Inspect','ko':'확인'}]}))
        project=json.loads(self.f.project.read_text());project['human_review_guide']=str(guide);self.f.project.write_text(json.dumps(project))
        self.f.cfg['routes']['task']['require_review_guide']=True;self.f.policy.write_text(json.dumps(self.f.cfg))
        value=self.f.process(self.f.submit()['id'])
        self.assertTrue(value['canRetest'],value.get('reason'))
        report=json.loads(Path(value['report']).read_text())
        self.assertEqual(human.resolve(value['id'],report)['status'],'current')
        self.assertNotIn('retest',value)
        note=sequence.jobs.retest(value['id'],'pass','Synthetic human checked this exact guide')
        self.assertTrue(note['review_guide_digest'])
        human.attach(value['id'],guide,'Synthetic changed guide reference')
        self.assertTrue(sequence.jobs.status(value['id'])['retest']['guide_stale'])
        folder=self.root/'.local/review-guides'/value['id'];(folder/'current.json').unlink()
        with self.assertRaisesRegex(ValueError,'guide required'):sequence.jobs.retest(value['id'],'pass','Cannot pass without guide')

    def test_unapproved_successor_identity_cannot_explain_historical_checkout(self):
        key=sequence.approve(self.plan,'Synthetic owner chain')['id'];original=sequence.jobs.run
        def run(key):
            with patch('workflow_jobs.execute',side_effect=lambda *args,**kw:fixtures.stage.execute(key) or 0):return original(key)
        with patch.object(sequence.jobs,'run',side_effect=run):self.assertEqual(sequence.run(key)['status'],'completed')
        path=sequence.folder(key)/'state.json';value=json.loads(path.read_text());value['tasks']['second']['job_id']='0'*64;path.write_text(json.dumps(value))
        result=sequence.run(key);self.assertEqual(result['status'],'decision_required');self.assertIn('identity',result['reason'])

    def test_missing_intermediate_human_note_blocks_three_task_history(self):
        self.cfg['total_seconds']=900;self.cfg['max_reserved_cycles']=9;self.cfg['tasks'][1]['advance_on']='human_pass'
        self.cfg['tasks'].append({'id':'third','policy':str(self.f.policy),'advance_on':'verified_delivery','baseline_from':'second','request':{'incidentId':'third','route':'task','summary':'Synthetic third edit','payload':{}}});self.plan.write_text(json.dumps(self.cfg))
        key=sequence.approve(self.plan,'Synthetic owner three-task chain')['id'];original=sequence.jobs.run
        def run(key):
            with patch('workflow_jobs.execute',side_effect=lambda *args,**kw:fixtures.stage.execute(key) or 0):return original(key)
        with patch.object(sequence.jobs,'run',side_effect=run):
            result=sequence.run(key);self.assertEqual(result['status'],'awaiting_human_retest',result.get('reason'))
            second=result['tasks']['second']['job_id'];sequence.jobs.retest(second,'pass','Synthetic human checked second candidate')
            result=sequence.run(key);self.assertEqual(result['status'],'completed',result.get('reason'))
        (sequence.jobs.location(second)/'retest.json').unlink()
        self.assertEqual(sequence.run(key)['status'],'decision_required')

    def test_wrong_submitted_identity_is_never_executed(self):
        key=sequence.approve(self.plan,'Synthetic owner exact identity')['id']
        with patch.object(sequence.jobs,'submit',return_value={'id':'0'*64}),patch.object(sequence.jobs,'run',side_effect=AssertionError('Wrong task must not execute')):
            result=sequence.run(key)
        self.assertEqual(result['status'],'decision_required');self.assertIn('identity',result['reason'])

    def test_missing_dispatch_claim_blocks_historical_continuity(self):
        key=sequence.approve(self.plan,'Synthetic owner chain')['id'];original=sequence.jobs.run
        def run(key):
            with patch('workflow_jobs.execute',side_effect=lambda *args,**kw:fixtures.stage.execute(key) or 0):return original(key)
        with patch.object(sequence.jobs,'run',side_effect=run):self.assertEqual(sequence.run(key)['status'],'completed')
        (sequence.folder(key)/'second.dispatch.json').unlink()
        self.assertEqual(sequence.run(key)['status'],'decision_required')
