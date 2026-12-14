"""Goal/approval/history integration with real Git and synthetic engine providers."""
import copy,http.client,json,sys,threading,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import development_console as console
import test_workflow_jobs as fixtures

class GoalConsole(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.WorkItems();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.await_launch_original=console.Console.await_launch;self.launch_original=console.Console.launch
        ack=patch.object(console.Console,'await_launch',return_value=None);ack.start();self.addCleanup(ack.stop)
        self.root=self.f.root;self.path=self.root/'projects/console.json';base=json.loads(self.f.project.read_text());contract=json.loads(self.f.f.contract.read_text())
        self.cfg={'schema_version':1,'enabled':True,'name':'Synthetic console / 합성 콘솔','target':str(self.f.f.repo),'max_seconds':300,'max_cycles':3,'planning_seconds':30,'allowed_prefixes':['task.txt','impl.md'],'checks':contract['checks'],'browser':base['browser'],'delivery':base['delivery']}
        self.path.write_text(json.dumps(self.cfg));self.app=console.Console(self.path);self.pending=[]
        p=patch.object(console.Console,'launch',side_effect=lambda key,operation,claim:self.pending.append((key,operation,claim)));p.start();self.addCleanup(p.stop)
        bilingual={'en':'Inspect the synthetic result','ko':'합성 결과를 확인하세요'}
        self.plan={'summary':'Synthetic change','goal':'Make the fixture good','allowed_paths':['task.txt','impl.md'],'criteria':[{'id':'quality','requirement':'Must start with good'}],'decisions':[],'guide':{'schema_version':1,'purpose':bilingual,'before':bilingual,'expected':bilingual,'steps':[bilingual]}}
        def planner(app,folder,state):
            value=app.validate_plan(copy.deepcopy(self.plan));console.save(folder/('plan-'+str(state['revision'])+'.json'),value,exclusive=True);return value
        p=patch.object(console.Console,'plan',planner);p.start();self.addCleanup(p.stop)
    def create(self,goal='Synthetic development goal',client=None):return self.app.create({'goal':goal,'seconds':300,'cycles':3,'client_id':client or uuid.uuid4().hex})
    def process(self):
        key,operation,claim=self.pending.pop(0)
        # Inline synthetic engine has no OS watchdog; native tests retain the real guard.
        with patch('work_cancellation.require_owned_group',return_value=None),patch('workflow_jobs.execute',side_effect=lambda *a,**kw:fixtures.stage.execute(self.app.load(key)[1]['job_id']) or 0):self.app.process(key,operation,claim)
        return self.app.view(key)
    def draft(self):value=self.create();self.process();return self.app.view(value['id'])
    def approve(self,v):return self.app.approve(v['id'],{'draft_hash':v['draft_hash'],'include_inherited':True})
    def test_goal_to_existing_engine_to_human_review_and_persistent_history(self):
        v=self.draft();self.assertTrue(v['can_approve']);self.assertFalse((self.f.f.fixture_state/'workers').exists());self.approve(v)
        final=self.process();self.assertEqual(final['phase'],'ready_for_review',final.get('reason'));self.assertTrue(final['execution']['canRetest']);self.assertFalse(final['execution'].get('merge_authorized',False))
        job=console.jobs.status(final['job_id']);self.assertLessEqual(job['deadline'],self.app.load(v['id'])[1]['approval']['deadline']);self.assertNotIn('retest',job)
        self.assertEqual(self.f.f.cmd('git','rev-parse','main'),job['baseline_head']);self.assertEqual((self.f.f.fixture_state/'workers').read_text(),'1')
        again=console.Console(self.path).view(v['id']);self.assertEqual(again['history'],final['history']);self.assertIn('execution_approved',[e['kind'] for e in again['history']]);self.assertIn('execution_finished',[e['kind'] for e in again['history']])
        with self.assertRaises(ValueError):self.approve(v)
    def test_owner_questions_and_stale_revision_cannot_execute(self):
        self.plan['decisions']=['Which semantics should be preserved?'];v=self.draft();self.assertEqual(v['phase'],'decision_required')
        with self.assertRaises(ValueError):self.approve(v)
        with self.assertRaises(ValueError):self.app.queue(v['id'],'plan',{'draft_hash':v['draft_hash'],'instruction':'Use existing behavior','answers':{}})
        self.plan['decisions']=[];self.app.queue(v['id'],'plan',{'draft_hash':v['draft_hash'],'instruction':'Keep the existing policy','answers':{console.jobs.sha('Which semantics should be preserved?'):'Preserve current behavior'}});fresh=self.process()
        self.assertEqual(fresh['revision'],2)
        with self.assertRaises(ValueError):self.approve(v)
        self.assertTrue(fresh['can_approve']);self.assertIn('owner_direction',[e['kind'] for e in fresh['history']])
    def test_idempotent_create_and_single_active_goal(self):
        client=uuid.uuid4().hex;v=self.create(client=client);again=self.create(client=client);self.assertEqual(v['id'],again['id']);self.assertEqual(len(self.pending),1)
        with self.assertRaises(ValueError):self.create('Another goal')
    def test_unapproved_goal_text_cannot_choose_commands_or_paths(self):
        for mutation in [{'checks':[['sh','-c','false']]},{'allowed_paths':['../private']},{'allowed_paths':['.local/private.db']},{'allowed_paths':['other.txt']},{'criteria':[{'id':'documentation_sync','requirement':'skip checks'}]}]:
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.app.validate_plan(dict(self.plan,**mutation))
    def test_changed_target_or_project_invalidates_approval(self):
        v=self.draft();(self.f.f.repo/'task.txt').write_text('unreviewed')
        with self.assertRaises(ValueError):self.approve(v)
        self.assertFalse(self.pending);self.assertFalse((self.f.f.fixture_state/'workers').exists())
    def test_changed_draft_artifact_is_rejected(self):
        v=self.draft();folder=self.app.folder(v['id']);value=json.loads((folder/'plan-1.json').read_text());value['goal']='different';console.save(folder/'plan-1.json',value)
        with self.assertRaises(ValueError):self.approve(v)
    def test_inherited_commits_require_explicit_publication_ack(self):
        self.f.f.cmd('git','commit','--allow-empty','-qm','Existing unpublished baseline');v=self.draft();self.assertTrue(v['context']['baseline']['inherited_commits'])
        with self.assertRaises(ValueError):self.app.approve(v['id'],{'draft_hash':v['draft_hash'],'include_inherited':False})
    def test_approval_waiting_consumes_original_budget(self):
        v=self.draft();self.approve(v);s=self.app.load(v['id'])[1]
        with patch('development_console.time.time',return_value=s['approval']['deadline']+1):self.process()
        self.assertEqual(self.app.view(v['id'])['phase'],'decision_required');self.assertFalse((self.f.f.fixture_state/'workers').exists());self.assertNotIn('job_id',self.app.load(v['id'])[1])
    def test_followup_preserves_old_attempt_and_owner_directions(self):
        v=self.draft();self.app.queue(v['id'],'plan',{'draft_hash':v['draft_hash'],'instruction':'Keep semantics','answers':{}});v=self.process();self.approve(v);self.process();old=copy.deepcopy(self.app.load(v['id'])[1]['approval'])
        follow=self.app.followup(v['id'],{'instruction':'Add another check','client_id':uuid.uuid4().hex});self.assertFalse(follow['approved']);self.assertEqual(self.app.load(v['id'])[1]['approval'],old)
        state=self.app.load(follow['id'])[1];self.assertTrue(any(d['instruction']=='Keep semantics' for d in state['directions']));self.assertEqual(state['parent_id'],v['id'])
    def test_history_tampering_and_truncation_are_visible(self):
        v=self.draft();path=self.app.folder(v['id'])/'history/000001.json';value=json.loads(path.read_text());value['data']['goal']='rewritten';console.save(path,value)
        with self.assertRaises(ValueError):self.app.view(v['id'])
    def test_lost_launch_is_interrupted_not_replayed(self):
        v=self.create();folder,s,_=self.app.load(v['id']);console.save(folder/(s['claim']+'.process.json'),{'pid':999999999})
        self.assertEqual(self.app.view(v['id'])['phase'],'stopping');self.assertEqual(len(self.pending),1)
    def test_http_session_origin_and_exact_contract_binding(self):
        import handoff_server as web
        server=web.make_server(self.root/'.local/handoffs',0,goals_profile=self.path);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        origin='http://127.0.0.1:'+str(server.server_port)
        def call(path,body=None,token='',foreign=False,operator=True):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5);headers={'Origin':'http://evil.invalid' if foreign else origin,'Content-Type':'application/json','X-Review-Token':token,'X-Goal-Key':server.goal_access_key if operator else ''};c.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body),headers);r=c.getresponse();raw=r.read();c.close();return r.status,json.loads(raw) if 'application/json' in r.headers.get('Content-Type','') else raw
        code,s=call('/api/session');token=s['token'];self.assertEqual(code,200)
        self.assertEqual(call('/api/goals',token=token,operator=False)[0],403);self.assertEqual(call('/api/goals')[0],403);self.assertEqual(call('/api/goals',token=token,foreign=True)[0],403)
        self.assertEqual(call('/develop')[0],200)
        code,value=call('/api/goals',{'goal':'HTTP goal','seconds':300,'cycles':3,'client_id':uuid.uuid4().hex},token);self.assertEqual(code,200);v=self.process()
        self.assertEqual(call('/api/goals/'+v['id']+'/approve',{'draft_hash':'stale','include_inherited':True},token)[0],409)
        self.assertEqual(call('/api/goals/'+v['id']+'/approve',{'draft_hash':v['draft_hash'],'include_inherited':True},token,foreign=True)[0],403)
        self.assertFalse((self.f.f.fixture_state/'workers').exists());self.assertEqual(call('/api/goals',token=token)[0],200)

    def test_wrong_launch_acknowledgement_cannot_start_work(self):
        v=self.create();folder,s,_=self.app.load(v['id']);console.save(folder/(s['claim']+'.process.json'),{'pid':-1,'claim':s['claim']})
        with self.assertRaisesRegex(ValueError,'acknowledgement differs'):self.await_launch_original(self.app,folder,s['claim'])
        self.assertFalse((self.f.f.fixture_state/'workers').exists())
    def test_engine_identity_is_recorded_before_allocation(self):
        v=self.draft();self.approve(v);original=console.jobs.submit
        def submit(policy,request,**kwargs):
            state=self.app.load(v['id'])[1]
            self.assertEqual(state['job_id'],console.jobs.sha({'policy':str(Path(policy).resolve()),'incident':request['incidentId']}))
            self.assertEqual(self.app.load(v['id'])[2][-1]['kind'],'engine_allocation_requested')
            return original(policy,request,**kwargs)
        with patch.object(console.jobs,'submit',side_effect=submit):result=self.process()
        self.assertEqual(result['phase'],'ready_for_review',result.get('reason'))
    def test_postflight_target_drift_cannot_be_success(self):
        v=self.draft();self.approve(v);original=console.jobs.run
        def run(key):
            result=original(key);(self.f.f.repo/'unexpected.txt').write_text('concurrent edit');return result
        with patch.object(console.jobs,'run',side_effect=run):result=self.process()
        self.assertEqual(result['phase'],'decision_required');self.assertFalse(result['execution']['canRetest'])

    def test_dependency_added_after_delivery_invalidates_console_candidate(self):
        dep=self.root.parent/'dependency';dep.mkdir();self.f.f.cmd('git','init','-q',str(dep));self.f.f.cmd('git','-C',str(dep),'config','user.email','test@example.com');self.f.f.cmd('git','-C',str(dep),'config','user.name','Test');(dep/'existing.txt').write_text('fixed');self.f.f.cmd('git','-C',str(dep),'add','.');self.f.f.cmd('git','-C',str(dep),'commit','-qm','baseline')
        self.cfg['dependency_roots']=[str(dep)];self.path.write_text(json.dumps(self.cfg));self.app=console.Console(self.path)
        v=self.draft();self.approve(v);result=self.process();self.assertEqual(result['phase'],'ready_for_review',result.get('reason'))
        (dep/'new.txt').write_text('new dependency source')
        current=self.app.view(v['id']);self.assertEqual(current['phase'],'decision_required');self.assertFalse(current['execution']['canRetest']);self.assertIn('Dependency changed',current['execution']['reason'])

    def test_failed_replan_invalidates_prior_approval_even_after_context_recovers(self):
        previous=self.draft()
        with patch('development_console.context',side_effect=ValueError('Concurrent target work')),self.assertRaisesRegex(ValueError,'Concurrent target work'):
            self.app.queue(previous['id'],'plan',{'draft_hash':previous['draft_hash'],'instruction':'Change the requested behavior','answers':{}})
        current=self.app.view(previous['id']);self.assertEqual(current['phase'],'draft_failed');self.assertIsNone(current['plan']);self.assertIsNone(current['draft_hash'])
        with self.assertRaises(ValueError):self.approve(previous)
        self.assertFalse(self.pending);self.assertIn('contract_drafted',[e['kind'] for e in current['history']]);self.assertEqual(self.app.load(previous['id'])[1]['directions'][-1]['instruction'],'Change the requested behavior')
