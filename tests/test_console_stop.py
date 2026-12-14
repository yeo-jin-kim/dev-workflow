"""Stop identity and crash boundaries; no real model or target publication."""
import json,subprocess,sys,unittest,uuid
from unittest.mock import patch
import test_development_console as fixture
import development_console as c
import work_cancellation as cancel
class StopRules(unittest.TestCase):
    create=fixture.GoalConsole.create;draft=fixture.GoalConsole.draft;process=fixture.GoalConsole.process;approve=fixture.GoalConsole.approve
    def setUp(self):fixture.GoalConsole.setUp(self)
    def stop(self,v):return self.app.request_stop(v['id'],{'binding':v['stop_binding'],'reason':'Synthetic owner stop'})
    def test_stop_before_launch_is_idempotent_and_followup_needs_new_approval(self):
        v=self.create();self.stop(v)
        with patch('development_console.subprocess.Popen',side_effect=AssertionError('No launch after stop')):self.launch_original(self.app,v['id'],'plan',self.app.load(v['id'])[1]['claim'])
        stopped=self.app.view(v['id']);self.assertEqual(stopped['phase'],'stopped');self.stop(v);self.assertEqual(sum(e['kind']=='stop_requested' for e in self.app.view(v['id'])['history']),1)
        with self.assertRaises(ValueError):self.app.queue(v['id'],'plan',{'draft_hash':None,'instruction':'Do not restart','answers':{}})
        follow=self.app.followup(v['id'],{'instruction':'New work','client_id':uuid.uuid4().hex});self.assertFalse(follow['approved']);self.assertEqual(follow['request'],dict(follow['request'],seconds=v['request']['seconds']))
    def test_stale_claim_cannot_cancel_revised_draft(self):
        previous=self.draft();self.app.queue(previous['id'],'plan',{'draft_hash':previous['draft_hash'],'instruction':'Revise scope','answers':{}});fresh=self.app.view(previous['id'])
        with self.assertRaises(ValueError):self.stop(previous)
        self.assertNotEqual(previous['stop_binding'],fresh['stop_binding']);self.assertIsNone(fresh['stop'])
    def test_persisted_stop_recovers_after_server_restart_without_renewal(self):
        v=self.draft();self.approve(v);v=self.app.view(v['id']);before=dict(self.app.load(v['id'])[1]['approval']);s=self.app.load(v['id'])[1];scope=cancel.scope(s['cancel_scope'],s['cancel_scope_hash'])
        # Simulate death after the durable request but before the goal journal update.
        with cancel.boundary(scope,allow_stop=True):cancel.request(scope,'Persisted request')
        restored=c.Console(self.path).view(v['id']);self.assertEqual(restored['phase'],'stop_requested');self.assertEqual(self.app.load(v['id'])[1]['approval'],before);self.assertIn('stop_requested_recovered',[e['kind'] for e in restored['history']])
    def test_unrelated_pid_is_never_signaled_or_claimed_stopped(self):
        v=self.create();self.stop(v);folder,s,_=self.app.load(v['id']);other=subprocess.Popen([sys.executable,'-c','import time;time.sleep(20)'],start_new_session=True)
        try:
            c.save(folder/(s['claim']+'.process.json'),{'pid':other.pid,'claim':s['claim']});c.save(folder/(s['claim']+'.stop-complete.json'),{'scope_hash':s['cancel_scope_hash'],'kind':'quiescent','root_pid':other.pid})
            current=self.app.view(v['id']);self.assertEqual(current['phase'],'stopping');self.assertIsNone(other.poll());self.assertIn('verification',current['reason'])
        finally:other.terminate();other.wait()

    def test_missing_watchdog_acknowledgement_cannot_become_stopped(self):
        v=self.create();self.stop(v);folder,state,_=self.app.load(v['id']);scope=cancel.scope(state['cancel_scope'],state['cancel_scope_hash']);scope['ledger'].mkdir()
        c.save(scope['ledger']/'missing.json',{'kind':'watchdog','scope_hash':scope['hash'],'job':str(folder/'missing-watchdog.json')})
        c.save(folder/(state['claim']+'.process.json'),{'pid':999999999,'claim':state['claim']});c.save(folder/(state['claim']+'.stop-complete.json'),{'scope_hash':scope['hash'],'kind':'quiescent','root_pid':999999999})
        result=c.Console(self.path).view(v['id']);self.assertEqual(result['phase'],'stopping');self.assertFalse(result['can_approve'])
        with self.assertRaises(ValueError):self.app.followup(v['id'],{'instruction':'Cannot bypass unverified termination','client_id':uuid.uuid4().hex})

    def test_publication_observation_uses_subcommand_not_an_argument(self):
        v=self.create();_,state,_=self.app.load(v['id']);scope=cancel.scope(state['cancel_scope'],state['cancel_scope_hash']);scope['ledger'].mkdir()
        for n,argv in enumerate([['git','log','--grep','push'],['git','-c','credential.helper=','push','origin','HEAD']]):
            c.save(scope['ledger']/(str(n)+'.json'),{'kind':'command','status':'finished','returncode':0,'argv':argv,'scope_hash':scope['hash']})
        self.assertEqual([r['action'] for r in cancel.publication_observations(scope)],['git push'])
    def test_direct_runner_and_stage_cannot_bypass_recorded_stop(self):
        v=self.draft();self.approve(v);folder,state,_=self.app.load(v['id']);scope=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        with cancel.bound(state['cancel_scope'],state['cancel_scope_hash']):
            policy,branch,request=self.app.materialize(folder,state)
            job=c.jobs.submit(policy,request)
        self.stop(self.app.view(v['id']))
        self.assertIn('cancellation',c.jobs.read(c.jobs.allocation_path(job['id']))['identity'])
        with patch('workflow_jobs.execute',side_effect=AssertionError('Stopped allocation must not dispatch')),self.assertRaises(cancel.Cancelled):c.jobs.run(job['id'])
        self.assertEqual(c.jobs.read(c.jobs.location(job['id'])/'state.json')['status'],'stopping')
        import workflow_job_stage
        with self.assertRaises(cancel.Cancelled):workflow_job_stage.execute(job['id'])
        altered=c.jobs.read(c.jobs.location(job['id'])/'state.json');altered.pop('cancellation');c.save(c.jobs.location(job['id'])/'state.json',altered)
        with self.assertRaises(ValueError):c.jobs.run(job['id'])

    def test_environment_string_alone_cannot_authorize_shared_group(self):
        v=self.create();_,state,_=self.app.load(v['id'])
        from development_loop import execute
        import os
        with cancel.bound(state['cancel_scope'],state['cancel_scope_hash']),patch.dict(os.environ,{'DEV_WORKFLOW_GROUP_BOUNDARY':str(os.getpgrp())}),patch('work_cancellation.subprocess.Popen',side_effect=AssertionError('Unverified group must not launch')):
            with self.assertRaises(cancel.Unverified):execute([sys.executable,'-c','pass'],self.root,self.app.folder(v['id'])/'blocked.log',1)

    def test_orphaned_launch_blocks_followup_and_other_goal_before_stop_proof(self):
        v=self.create();folder,state,_=self.app.load(v['id']);c.save(folder/(state['claim']+'.process.json'),{'pid':999999999,'claim':state['claim']})
        self.assertEqual(self.app.view(v['id'])['phase'],'stopping');self.assertEqual(self.app.load(v['id'])[1]['phase'],'stopping')
        with self.assertRaises(ValueError):self.app.followup(v['id'],{'instruction':'Cannot bypass orphan','client_id':uuid.uuid4().hex})
        with self.assertRaises(ValueError):self.create('Cannot overlap unverified worker')

    def test_unknown_or_incomplete_process_proof_is_rejected(self):
        v=self.create();_,state,_=self.app.load(v['id']);scope=cancel.scope(state['cancel_scope'],state['cancel_scope_hash']);scope['ledger'].mkdir()
        for record in [{'kind':'unknown'}, {'kind':'command','status':'finished','argv':['git'],'pid':123,'pgid':456,'parent':789,'session':False}, {'kind':'command','status':'finished','argv':['git'],'pid':123,'pgid':456,'parent':789,'session':False,'returncode':0,'ended_at':1}]:
            c.save(scope['ledger']/'bad.json',dict(record,scope_hash=scope['hash']))
            with patch('work_cancellation.group_members',return_value=[]),self.assertRaises(cancel.Unverified):cancel.verify(scope,999)

    def test_watchdog_rechecks_deadline_after_admission_lock(self):
        import contextlib,os,time,node_job
        v=self.create();folder,_,_=self.app.load(v['id'])
        @contextlib.contextmanager
        def delayed():
            time.sleep(.03)
            yield
        with patch('work_cancellation.boundary',delayed),patch('node_job.signal.signal'),patch('node_job.subprocess.Popen',side_effect=AssertionError('Expired command must not launch')):
            self.assertEqual(node_job.supervise(['never'],str(self.root),folder/'expired.json',os.getppid(),deadline=time.monotonic()+.01),2)
        self.assertIsNone(c.read(folder/'expired.json')['pgid'])
