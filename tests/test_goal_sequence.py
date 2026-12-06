"""Sequence gates and restart faults; synthetic jobs, no model or target mutation."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import goal_sequence as g

class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve();self.plan=self.root/'plan.json';self.policy=self.root/'policy.json';self.policy.write_text('{}')
        self.cfg={'schema_version':1,'enabled':True,'id':'test','total_seconds':100,'max_reserved_cycles':4,'tasks':[]}
        for name in ['first','second']:
            self.cfg['tasks'].append({'id':name,'policy':str(self.policy),'advance_on':'human_pass','request':{'incidentId':name,'route':'task','summary':name,'payload':{}}})
        self.plan.write_text(json.dumps(self.cfg));self.target=self.root/'target';self.target.mkdir();self.observed={'head':'base','branch':'candidate','digest':'base'}
        self.states={};self.dispatched=[]
        for obj,name,value in [(g,'ROOT',self.root),(g.jobs,'ROOT',self.root)]:
            p=patch.object(obj,name,value);p.start();self.addCleanup(p.stop)
        mocks={'control_file':lambda p,scope:Path(p),'manifest':lambda p:{'digest':'fixed-controller'},'baseline':lambda target:dict(self.observed),'notify':lambda *a:None}
        for name,value in mocks.items():
            p=patch.object(g,name,value);p.start();self.addCleanup(p.stop)
        def config(path,route):return self.policy,{'total_seconds':30,'max_cycles':2},self.target,{'files':{str(self.policy):hashlib.sha256(self.policy.read_bytes()).hexdigest()}}
        p=patch.object(g.jobs,'configuration',side_effect=config);p.start();self.addCleanup(p.stop)
        p=patch.object(g.jobs,'submit',side_effect=self.submit);p.start();self.addCleanup(p.stop)
        for method in ['run','status']:
            p=patch.object(g.jobs,method,side_effect=lambda key:self.states[key]);p.start();self.addCleanup(p.stop)
    def submit(self,policy,request,deadline=None):
        key=g.jobs.sha({'policy':str(self.policy),'incident':request['incidentId']});self.dispatched.append(request['incidentId'])
        report=self.root/(request['incidentId']+'.report.json');report.write_text('{}')
        self.states[key]={'id':key,'status':'awaiting_human_retest','canRetest':True,'source_sha':'candidate','candidate_digest':'digest','report':str(report)}
        return self.states[key]
    def approve(self):return g.approve(self.plan,'Synthetic owner grant')['id']
    def test_wait_for_human_then_advance_without_reexecuting(self):
        key=self.approve();out=g.run(key);self.assertEqual(out['status'],'awaiting_human_retest');self.assertEqual(self.dispatched,['first'])
        first=next(iter(self.states.values()));first['retest']={'decision':'pass','source_sha':'candidate','candidate_digest':'digest'}
        self.assertEqual(g.run(key)['status'],'awaiting_human_retest');self.assertEqual(self.dispatched,['first','second'])
        list(self.states.values())[1]['retest']={'decision':'pass','source_sha':'candidate','candidate_digest':'digest'}
        self.assertEqual(g.run(key)['status'],'completed');self.assertEqual(g.run(key)['status'],'completed');self.assertEqual(len(self.dispatched),2)
    def test_explicit_auto_delivery_stops_on_negative_or_missing_proof(self):
        self.cfg['tasks'][0]['advance_on']='verified_delivery';self.plan.write_text(json.dumps(self.cfg));key=self.approve()
        self.assertEqual(g.run(key)['status'],'awaiting_human_retest');self.assertEqual(len(self.dispatched),2)
        second=list(self.states.values())[1];second['retest']={'decision':'hold','source_sha':'candidate','candidate_digest':'digest'}
        self.assertEqual(g.run(key)['status'],'decision_required')
    def test_drift_needs_explicit_next_baseline_without_new_checkout(self):
        key=self.approve();g.run(key);first=next(iter(self.states.values()));first['retest']={'decision':'pass','source_sha':'candidate','candidate_digest':'digest'}
        self.observed['head']='owner-approved-integrated-head'
        self.assertEqual(g.run(key)['status'],'decision_required');self.assertEqual(self.dispatched,['first'])
        receipt=g.authorize_baseline(key,'second','Synthetic owner authorization of current baseline')
        self.assertEqual(receipt['baseline']['head'],self.observed['head']);self.assertEqual(g.run(key)['status'],'awaiting_human_retest')
    def test_ambiguous_claim_does_not_submit(self):
        key=self.approve();(g.folder(key)/'first.dispatch.json').write_text('{}')
        self.assertEqual(g.run(key)['status'],'interrupted');self.assertEqual(self.dispatched,[])
    def test_no_renewal_after_state_or_journal_loss(self):
        key=self.approve();(self.root/'.local/goal-sequence-journal'/(key+'.json')).unlink()
        with self.assertRaises(ValueError):self.approve()
        self.assertEqual(g.run(key)['status'],'decision_required')
    def test_limits_and_task_authority_are_frozen(self):
        key=self.approve();self.policy.write_text('{"changed":true}')
        self.assertEqual(g.run(key)['status'],'decision_required');self.assertEqual(self.dispatched,[])
    def test_expired_plan_does_not_launch(self):
        key=self.approve()
        with patch.object(g.time,'time',return_value=time.time()+101):self.assertEqual(g.run(key)['status'],'budget_exhausted')
        self.assertEqual(self.dispatched,[])

    def test_completed_human_notes_and_terminal_decisions_are_rechecked(self):
        key=self.approve();g.run(key)
        first=next(iter(self.states.values()));good={'decision':'pass','source_sha':'candidate','candidate_digest':'digest'}
        first['retest']=dict(good);g.run(key)
        del first['retest']
        self.assertEqual(g.run(key)['status'],'decision_required')
        first['retest']=dict(good)
        list(self.states.values())[1]['retest']=dict(good)
        # Restoring notes alone never clears a sequence-level decision.
        self.assertEqual(g.run(key)['status'],'decision_required')
        g.reconcile(key,'Synthetic explicit reconciliation after restored proof')
        self.assertEqual(g.run(key)['status'],'completed')

    def test_completed_stale_pass_or_raw_proof_failure_stops_progress(self):
        key=self.approve();g.run(key);first=next(iter(self.states.values()))
        first['retest']={'decision':'pass','source_sha':'candidate','candidate_digest':'digest'};g.run(key)
        first['retest']['source_sha']='stale'
        self.assertEqual(g.run(key)['status'],'decision_required')
        self.assertEqual(len(self.dispatched),2)
        with patch.object(g.jobs,'status',side_effect=ValueError('Raw proof changed')):
            with self.assertRaisesRegex(ValueError,'Raw proof'):g.reconcile(key,'Synthetic request cannot override changed proof')

    def test_invalid_note_never_advances(self):
        key=self.approve();g.run(key);first=next(iter(self.states.values()));first['retest']=['invalid']
        self.assertEqual(g.run(key)['status'],'decision_required');self.assertEqual(self.dispatched,['first'])

class DeliveryIntegration(unittest.TestCase):
    def test_real_controller_sequence_to_human_gate(self):
        import test_workflow_jobs as fixtures
        import workflow_job_stage as stage
        f=fixtures.WorkItems();f.setUp();self.addCleanup(f.doCleanups)
        plan=f.root/'projects/sequence.json'
        plan.write_text(json.dumps({'schema_version':1,'enabled':True,'id':'integration','total_seconds':300,'max_reserved_cycles':3,
                                    'tasks':[{'id':'first','policy':str(f.policy),'request':f.request}]}))
        with patch.object(g,'ROOT',f.root),patch.object(g,'notify'):
            key=g.approve(plan,'Synthetic integration authorization')['id']
            def launch(argv,*args,**kwargs):
                command=g.jobs.read(Path(argv[argv.index('--command')+1]))
                stage.execute(command[command.index('--id')+1]);return 0
            with patch.object(g.jobs,'execute',side_effect=launch):
                state=g.run(key)
                self.assertEqual(state['status'],'awaiting_human_retest',state.get('reason'))
                job=state['tasks']['first']['job_id'];g.jobs.retest(job,'pass','Synthetic inspection of the exact controller fixture')
                state=g.run(key)
                self.assertEqual(state['status'],'completed',state.get('reason'))
                self.assertEqual(int((f.f.fixture_state/'workers').read_text()),1)
                self.assertFalse(g.jobs.status(job)['retest']['merge_authorized'])
