"""Durable work-item integration. Model/browser/GitHub fixtures are synthetic."""
import json
import os
from pathlib import Path
import shutil
import sys
import time
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import workflow_jobs as j
import workflow_job_stage as stage
import test_delivery_loop as fixture


class WorkItems(unittest.TestCase):
    def setUp(self):
        self.f=fixture.DeliveryTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.control;(self.root/'projects').mkdir()
        (self.root/'.gitignore').write_text('.local/\n')
        self.project=self.root/'projects/task.json';project=json.loads(self.f.project.read_text());project['delivery']['mode']='branch_report';self.project.write_text(json.dumps(project))
        self.policy=self.root/'projects/jobs.json'
        self.cfg={'schema_version':1,'enabled':True,'authorization_reference':'Synthetic owner test grant',
                  'routes':{'task':{'engine':'delivery','project':str(self.project),'total_seconds':300,'max_cycles':3}}}
        self.policy.write_text(json.dumps(self.cfg))
        self.request={'incidentId':'one','route':'task','summary':'Synthetic integration job','payload':{}}
        for module in ['workflow_jobs','review_intake','delivery_handoff','approved_queue']:
            p=patch(module+'.ROOT',self.root);p.start();self.addCleanup(p.stop)
        p=patch('approved_queue.verify_browser',return_value=None);p.start();self.addCleanup(p.stop)

    def submit(self):return j.submit(str(self.policy),self.request)

    def process(self,key):
        def launch(*args,**kwargs):stage.execute(key);return 0
        with patch('workflow_jobs.execute',side_effect=launch):return j.run(key)

    def test_delivery_to_retest_no_manual_handoff_and_duplicate(self):
        s=self.submit();deadline=s['deadline'];out=self.process(s['id'])
        self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'));self.assertEqual(out['deadline'],deadline)
        self.assertTrue(out['proof']);self.assertTrue(out['source_sha']);self.assertFalse(out['merge_authorized'])
        self.assertEqual(j.retest(s['id'],'pass','Actual synthetic assertions inspected')['candidate_digest'],out['candidate_digest'])
        self.assertFalse(j.status(s['id'])['retest']['merge_authorized'])
        # Same submission after publication cannot allocate another worker or budget.
        again=self.submit();self.assertEqual(again['id'],s['id']);self.assertEqual(again['deadline'],deadline)
        with patch('workflow_jobs.execute',side_effect=AssertionError('duplicate execution')):j.run(s['id'])
        self.assertEqual(int((self.f.fixture_state/'workers').read_text()),1)
        self.assertEqual(self.f.cmd('git','rev-parse','main'),s['baseline_head'])

    def test_failed_check_repaired_in_existing_engine(self):
        os.environ['FIXTURE_FAULT']='check_repair'
        out=self.process(self.submit()['id']);self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'))
        d=j.read(Path(out['engine_state']));self.assertEqual(d['budget']['cycles'],2)

    def test_single_grant_incident_allowlist_prevents_new_id_budget(self):
        self.cfg['routes']['task']['allowed_incident_ids']=['one'];self.policy.write_text(json.dumps(self.cfg))
        original=self.submit();self.request['incidentId']='two'
        with self.assertRaisesRegex(ValueError,'not approved'):self.submit()
        self.assertEqual(len(list((self.root/'.local/work-item-journal').glob('*.json'))),1)
        self.assertEqual(j.status(original['id'])['deadline'],original['deadline'])

    def test_changed_request_route_or_authority_cannot_renew(self):
        s=self.submit();self.request['summary']='Changed request'
        with self.assertRaisesRegex(ValueError,'Existing incident changed'):self.submit()
        self.request['summary']='Synthetic integration job';self.cfg['routes']['task']['total_seconds']=301
        self.policy.write_text(json.dumps(self.cfg))
        with self.assertRaises(ValueError):self.submit()
        self.assertEqual(j.read(j.location(s['id'])/'state.json')['deadline'],s['deadline'])

    def test_unknown_route_cannot_supply_command(self):
        self.request['route']='arbitrary'
        with self.assertRaisesRegex(ValueError,'No approved route'):self.submit()
        self.request['route']='task';self.request['command']=['echo','bad']
        with self.assertRaises(ValueError):self.submit()

    def test_queued_source_drift_blocks_dispatch(self):
        s=self.submit();(self.f.repo/'task.txt').write_text('unrelated')
        with patch('workflow_jobs.execute',side_effect=AssertionError('must not dispatch')):
            out=j.run(s['id'])
        self.assertEqual(out['status'],'decision_required');self.assertIn('baseline moved',out['reason'])

    def test_expiry_and_rollback_do_not_renew(self):
        s=self.submit()
        with patch('workflow_jobs.time.time',return_value=s['created_at']+301),patch('workflow_jobs.time.monotonic',return_value=s['created_monotonic']+301):out=j.run(s['id'])
        self.assertEqual(out['status'],'budget_exhausted')
        with self.assertRaises(ValueError):
            with patch('workflow_jobs.time.time',return_value=s['created_at']-1):j.remaining(s)

    def test_interrupted_dispatch_never_replayed(self):
        s=self.submit();f=j.location(s['id']);s['status']='dispatched';j.save(f/'state.json',s)
        with patch('workflow_jobs.execute',side_effect=AssertionError('must not replay')):out=j.run(s['id'])
        self.assertEqual(out['status'],'interrupted')

    def test_proof_tampering_and_source_drift_block_retest(self):
        s=self.submit();out=self.process(s['id']);p=Path(out['report']);original=p.read_bytes();p.write_text('{}')
        with self.assertRaisesRegex(ValueError,'evidence changed'):j.retest(s['id'],'pass','do not accept')
        p.write_bytes(original);(self.f.repo/'task.txt').write_text('changed after review')
        with self.assertRaisesRegex(ValueError,'source changed'):j.retest(s['id'],'pass','do not accept')

    def test_same_tree_new_commit_cannot_reuse_human_acceptance(self):
        key=self.submit()['id'];self.process(key)
        self.f.cmd('git','commit','--allow-empty','-m','Unreviewed revision with same tree')
        with self.assertRaisesRegex(ValueError,'commit changed'):j.retest(key,'pass','Must refuse')

    def test_relative_target_configuration_keeps_report_validation(self):
        value=json.loads(self.project.read_text());value['root']=os.path.relpath(self.f.repo,self.root);self.project.write_text(json.dumps(value))
        out=self.process(self.submit()['id']);self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'))

    def test_intake_deadline_is_shared(self):
        cutoff=time.time()+140;s=j.submit(str(self.policy),self.request,deadline=cutoff)
        self.assertLessEqual(s['deadline'],cutoff);self.assertLessEqual(s['deadline_monotonic']-s['created_monotonic'],140)

    def test_missing_state_cannot_recreate_incident(self):
        s=self.submit();(j.location(s['id'])/'state.json').unlink()
        with self.assertRaisesRegex(ValueError,'state missing'):self.submit()

    def test_deleted_whole_work_item_cannot_allocate_again(self):
        state=self.submit();key=state['id'];shutil.rmtree(j.location(key))
        with self.assertRaisesRegex(ValueError,'state missing'):self.submit()
        self.assertEqual(j.read(j.allocation_path(key))['identity']['deadline'],state['deadline'])

    def test_deleted_entire_run_store_keeps_external_allocation(self):
        state=self.submit();shutil.rmtree(j.location(state['id']).parent)
        with self.assertRaisesRegex(ValueError,'state missing'):self.submit()

    def test_journal_refuses_changed_deadline(self):
        state=self.submit();state['deadline']+=1;j.save(j.location(state['id'])/'state.json',state)
        with self.assertRaisesRegex(ValueError,'allocation identity'):j.status(state['id'])

    def test_audited_controller_upgrade_revalidates_proof_without_execution(self):
        key=self.submit()['id'];result=self.process(key);deadline=result['deadline']
        (self.root/'upgrade.py').write_text('# synthetic audited controller upgrade')
        self.assertFalse(j.status(key)['canRetest']);self.assertTrue(j.status(key)['controllerRevalidationRequired'])
        with self.assertRaises(ValueError):j.retest(key,'pass','Cannot bypass revalidation')
        with patch('workflow_jobs.execute',side_effect=AssertionError('must not restart')):
            self.assertEqual(j.run(key)['deadline'],deadline)
            receipt=j.revalidate(key,'Synthetic operator verification; no new allowance')
        self.assertFalse(receipt['execution_authorized']);self.assertFalse(receipt['merge_authorized'])
        self.assertTrue(j.status(key)['canRetest']);self.assertEqual(j.status(key)['deadline'],deadline)
        self.assertEqual(j.revalidate(key,'Repeated verification'),receipt)
        self.assertEqual(j.retest(key,'hold','Synthetic note after revalidation')['source_sha'],result['source_sha'])

    def test_upgrade_cannot_revalidate_drifted_proof_or_running_work(self):
        key=self.submit()['id'];(self.root/'upgrade.py').write_text('# new controller')
        with self.assertRaisesRegex(ValueError,'Only completed'):j.revalidate(key,'No execution recovery')
        with self.assertRaises(ValueError):j.run(key)

    def test_format_clarified_semantic_review_is_the_bound_raw_receipt(self):
        os.environ['FIXTURE_FAULT']='format_review';out=self.process(self.submit()['id'])
        self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'))
        self.assertTrue(any(Path(p).name=='review-format.json' for p in out['proof']))

    def test_quality_delivery_reuses_cycles_and_verifies_candidate(self):
        # The real quality protocol has its own subprocess/evidence tests. This test
        # exercises the new bridge with a fixed recorded quality outcome.
        from development_loop import digest
        qp=self.root/'projects/quality.json';qp.write_text('{}')
        history=self.root/'.local/quality-improvement/episode/1-evaluate';history.mkdir(parents=True)
        (history/'step.json').write_text('{"status":"synthetic"}')
        result={'status':'awaiting_human_retest','cycles':2,'history':[{'directory':str(history),'files':{'step.json':'fixture'}}]}
        class Protocol:
            def __init__(this,*a):this.folder=history.parent;this.file=this.folder/'state.json';this.state={}
            def run(this,**kwargs):
                self.assertEqual(kwargs['deadline'],state['deadline'])
                (self.f.repo/'task.txt').write_text('good-quality');(self.f.repo/'impl.md').write_text('Synthetic quality docs')
                result['candidate_digest']=digest(self.f.repo);j.save(this.file,result);return result
            def check(this):self.assertEqual(this.state['candidate_digest'],digest(self.f.repo))
        state=self.submit();folder=j.location(state['id']);state['status']='running'
        route={**self.cfg['routes']['task'],'quality_policy':str(qp)}
        with patch('quality_improvement.Protocol',Protocol):stage.deliver(folder,state,route,self.f.repo,quality=True)
        out=j.status(state['id']);self.assertEqual(out['status'],'awaiting_human_retest',out.get('reason'))
        self.assertEqual(j.read(Path(out['engine_state']))['budget']['cycles'],2)
        self.assertIn(str(history/'step.json'),out['proof'])
        self.assertFalse((self.f.fixture_state/'workers').exists())

    def test_phase_timeout_stops_inherited_descendants(self):
        import subprocess
        heartbeat=self.f.base/'heartbeat'
        child="import time; from pathlib import Path; p=Path("+repr(str(heartbeat))+"); " + "\nwhile True: p.write_text(str(time.time())); time.sleep(.03)"
        grandparent="import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',"+repr(child)+"]); time.sleep(30)"
        script="import os,sys; from pathlib import Path; sys.path.insert(0,"+repr(str(Path(j.__file__).parent))+"); from development_loop import execute; os.environ['DEV_WORKFLOW_GROUP_BOUNDARY']=str(os.getpgrp()); execute([sys.executable,'-c',"+repr(grandparent)+"],Path('.'),Path("+repr(str(self.f.base/'group.log'))+"),.5)"
        p=subprocess.Popen([sys.executable,'-c',script],start_new_session=True)
        try:
            p.wait(timeout=5);self.assertNotEqual(p.returncode,0)
            self.assertTrue(heartbeat.exists());old=heartbeat.read_text();time.sleep(.2);self.assertEqual(heartbeat.read_text(),old)
        finally:
            try:os.killpg(p.pid,9)
            except ProcessLookupError:pass

    def test_http_console_lists_job_and_saves_notes_without_merge(self):
        import http.client, threading
        import handoff_server as web
        key=self.submit()['id'];self.process(key)
        server=web.make_server(self.root/'.local/handoffs',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        origin='http://127.0.0.1:'+str(server.server_port)
        def request(path,body=None,token=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
            headers={'Origin':origin,'Content-Type':'application/json','X-Review-Token':token or ''}
            c.request('POST' if body is not None else 'GET',path,json.dumps(body) if body is not None else None,headers)
            r=c.getresponse();data=json.loads(r.read());c.close();return r.status,data
        try:
            _,session=request('/api/session');token=session['token']
            code,items=request('/api/items',token=token);self.assertEqual(code,200);self.assertTrue(any(v['id']==key for v in items))
            code,item=request('/api/items/'+key,token=token);self.assertTrue(item['canRetest']);self.assertEqual(item['kind'],'work_item')
            code,_=request('/api/items/'+key+'/retest',{'decision':'pass','reason':'Synthetic HTTP test','binding':item['reviewBinding']},token);self.assertEqual(code,200)
            self.assertFalse(j.status(key)['retest']['merge_authorized'])
            code,_=request('/api/items/'+key+'/retest',{'decision':'pass','reason':'stale','binding':{**item['reviewBinding'],'source_sha':'old'}},token);self.assertEqual(code,409)
            code,_=request('/api/items/'+key+'/merge',{},token);self.assertEqual(code,409)
            code,_=request('/api/items/'+key+'/retest',{'decision':'pass','reason':'No token'});self.assertEqual(code,403)
        finally:server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main()
