"""Registered target routing, self-development separation and existing engine proof."""
import copy,http.client,json,os,threading,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import test_development_console as fixture
import development_console as c
import handoff_server as web
import test_workflow_jobs as engine

class Projects(unittest.TestCase):
    create=fixture.GoalConsole.create
    process=fixture.GoalConsole.process
    draft=fixture.GoalConsole.draft
    approve=fixture.GoalConsole.approve
    def setUp(self):
        fixture.GoalConsole.setUp(self);self.other=self.root.parent/'controller-candidate'
        self.f.f.cmd('git','clone','-q',str(self.f.f.remote),str(self.other),cwd=self.root.parent)
        self.f.f.cmd('git','-C',str(self.other),'checkout','-q','main')
        for key,value in [('user.name','Fixture'),('user.email','fixture@example.invalid')]:self.f.f.cmd('git','-C',str(self.other),'config',key,value)
        self.other_profile=self.root/'projects/controller-candidate.json';cfg=dict(self.cfg,target=str(self.other),name='Controller candidate',description='Separate candidate; no activation')
        self.other_profile.write_text(json.dumps(cfg));self.registry=self.root/'projects/registry.json';self.registry.write_text(json.dumps({'schema_version':1,'default':'cora','projects':{'cora':str(self.path),'dev-workflow':str(self.other_profile)}}))
    def test_registered_registry_rejects_paths_duplicates_and_live_controller_target(self):
        apps,default=c.registered_projects(registry=self.registry);self.assertEqual(default,'cora');self.assertEqual(apps['dev-workflow'].target,self.other)
        with self.assertRaises(ValueError):c.registered_projects(self.path,self.registry)
        cfg=dict(self.cfg,target=str(self.root));self.other_profile.write_text(json.dumps(cfg))
        with self.assertRaisesRegex(ValueError,'Separate target'):c.registered_projects(registry=self.registry)
        self.other_profile.write_text(json.dumps(self.cfg))
        with self.assertRaisesRegex(ValueError,'distinct'):c.registered_projects(registry=self.registry)
    def test_foreign_goal_cannot_be_read_approved_or_revised_through_other_project(self):
        server=web.make_server(self.root/'.local/handoffs',0,goals_registry=self.registry);threading.Thread(target=server.serve_forever,daemon=True).start();self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        origin='http://127.0.0.1:'+str(server.server_port)
        def call(path,body=None,project='cora',authorized=True):
            conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5);headers={'Origin':origin,'Content-Type':'application/json','X-Review-Token':token,'X-Goal-Key':server.goal_access_key if authorized else '', 'X-Goal-Project':project};conn.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body),headers);r=conn.getresponse();value=json.loads(r.read());conn.close();return r.status,value
        conn=http.client.HTTPConnection('127.0.0.1',server.server_port);conn.request('GET','/api/session');token=json.loads(conn.getresponse().read())['token'];conn.close()
        self.assertEqual(call('/api/goal-projects',authorized=False)[0],403);self.assertEqual(len(call('/api/goal-projects')[1]['projects']),2)
        self.assertEqual(call('/api/goal-project',project='../projects/arbitrary.json')[0],409)
        previous=self.draft();self.assertEqual(call('/api/goals',project='dev-workflow')[1],[])
        self.assertEqual(call('/api/goals/'+previous['id'],project='dev-workflow')[0],409)
        self.assertEqual(call('/api/goals/'+previous['id']+'/approve',{'draft_hash':previous['draft_hash'],'include_inherited':True},project='dev-workflow')[0],409)
        self.assertEqual(call('/api/goals/'+previous['id']+'/revise',{'draft_hash':previous['draft_hash'],'instruction':'Wrong target','answers':{}},project='dev-workflow')[0],409)
        self.assertEqual(call('/api/goals/'+previous['id']+'/stop',{'binding':previous['stop_binding'],'reason':'Wrong project stop'},project='dev-workflow')[0],409)
        self.assertFalse(self.pending);self.assertFalse((self.f.f.fixture_state/'workers').exists());self.assertEqual(call('/api/goals/'+previous['id'])[1]['project_id'],'cora')
        code,created=call('/api/goals',{'goal':'Only controller candidate','seconds':300,'cycles':3,'client_id':uuid.uuid4().hex},project='dev-workflow');self.assertEqual(code,200);self.assertEqual(created['project_id'],'dev-workflow');self.assertEqual(c.Console(self.other_profile).load(created['id'])[1]['profile_path'],str(self.other_profile));self.assertEqual([r['id'] for r in call('/api/goals')[1]],[previous['id']])
    def test_separate_controller_candidate_executes_without_mutating_running_controller(self):
        app=c.Console(self.other_profile);v=app.create({'goal':'Synthetic controller candidate','seconds':300,'cycles':3,'client_id':uuid.uuid4().hex})
        def process():
            key,operation,claim=self.pending.pop(0)
            with patch('work_cancellation.require_owned_group',return_value=None),patch.dict(os.environ,{'FIXTURE_TARGET':str(self.other)}),patch('workflow_jobs.execute',side_effect=lambda *a,**kw:engine.stage.execute(app.load(key)[1]['job_id']) or 0):app.process(key,operation,claim)
            return app.view(key)
        v=process();before=c.manifest(self.root)['digest'];original=(self.f.f.repo/'task.txt').read_text()
        app.approve(v['id'],{'draft_hash':v['draft_hash'],'include_inherited':True});result=process()
        self.assertEqual(result['phase'],'ready_for_review',result.get('reason'));self.assertTrue(result['execution']['canRetest']);self.assertEqual(c.manifest(self.root)['digest'],before);self.assertEqual((self.f.f.repo/'task.txt').read_text(),original);self.assertTrue((self.other/'task.txt').read_text().startswith('good'))
        job=c.jobs.status(result['job_id']);self.assertEqual(self.f.f.cmd('git','-C',str(self.other),'rev-parse','main'),job['baseline_head'])
