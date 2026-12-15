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

    def test_registry_requires_bound_key_even_when_every_project_is_enabled(self):
        def start(**options):
            server = web.make_server(self.root/'.local/handoffs', **options)
            self.addCleanup(server.server_close)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            return server

        single = start(goals_profile=self.path)
        server = start(goals_registry=self.registry)
        origin = 'http://127.0.0.1:' + str(server.server_port)
        token = ''
        def request(path, key='', project=None, body=None):
            conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            conn.putrequest('POST' if body is not None else 'GET', path)
            conn.putheader('Origin', origin)
            conn.putheader('X-Review-Token', token)
            conn.putheader('X-Goal-Key', key)
            if project is not None:
                for name in project if isinstance(project, list) else [project]:
                    conn.putheader('X-Goal-Project', name)
            payload = json.dumps(body).encode() if body is not None else b''
            conn.putheader('Content-Length', str(len(payload)))
            conn.putheader('Content-Type', 'application/json')
            conn.endheaders(payload)
            response = conn.getresponse()
            value = json.loads(response.read())
            conn.close()
            return response.status, value

        token = request('/api/session')[1]['token']
        keys = server.project_access_keys
        owner = server.goal_access_key
        self.assertEqual(len(set([owner, single.goal_access_key, *keys.values()])), 4)
        draft = self.draft()
        route = '/api/goals/' + draft['id']
        approval = dict(draft_hash=draft['draft_hash'], include_inherited=True)
        for key in ('', single.goal_access_key, *keys.values()):
            for path in ('/api/items', '/api/operations', '/api/notifications', '/api/goal-projects', route):
                self.assertEqual(request(path, key)[0], 403)
            self.assertEqual(request(route+'/approve', key, body=approval)[0], 403)
            self.assertEqual(request('/other/path/'+'a'*64+'/retest', key, body={})[0], 403)
        for project, key in keys.items():
            other, = set(keys) - {project}
            code, listing = request('/api/goal-projects', key, project)
            self.assertEqual((code, listing['default']), (200, project))
            self.assertEqual([v['id'] for v in listing['projects']], [project])
            for wrong in (other, [project, other], ''):
                self.assertEqual(request(route, key, wrong)[0], 403)
                self.assertEqual(request(route+'/approve', key, wrong, approval)[0], 403)
            self.assertEqual(request('/api/notifications', key, project)[0], 403)
        self.assertEqual(request(route+'/approve', keys['dev-workflow'], 'dev-workflow', approval)[0], 409)
        self.assertEqual(self.app.load(draft['id'])[1]['phase'], 'contract_ready')
        self.assertEqual(request(route+'/approve', keys['cora'], 'cora', approval)[0], 200)
        done = self.process()
        self.assertEqual(done['phase'], 'ready_for_review')
        path = '/api/items/' + done['job_id']
        self.assertEqual(request(path, owner)[0], 200)
        code, detail = request(path, keys['cora'], 'cora')
        self.assertEqual(code, 200)
        note = dict(binding=detail['reviewBinding'], decision='hold', reason='Synthetic fixture')
        for key, project in [('', None), (keys['cora'], None), (keys['dev-workflow'], 'cora')]:
            self.assertEqual(request(path, key, project)[0], 403)
            self.assertEqual(request(path+'/retest', key, project, note)[0], 403)
        other = keys['dev-workflow']
        self.assertEqual(request('/api/items', other, 'dev-workflow'), (200, []))
        self.assertEqual(request(path, other, 'dev-workflow')[0], 409)
        self.assertEqual(request(path+'/retest', other, 'dev-workflow', note)[0], 403)
        code, result = request(path+'/retest', keys['cora'], 'cora', note)
        self.assertEqual(code, 200)
        self.assertFalse(result['merge_authorized'])

    def test_damaged_history_does_not_identify_or_block_a_verified_foreign_goal(self):
        draft = self.draft()
        other = c.Console(self.other_profile)
        folder = self.app.folder(draft['id'])
        (folder/'history'/'000001.json').write_text('{}')
        self.assertEqual(other.listing(), [])
        other.available()
        self.assertEqual(self.app.listing()[0]['phase'], 'history_invalid')
        with self.assertRaises(ValueError):
            self.app.available()
        (folder/'state.json').write_text('{}')
        for app in (self.app, other):
            self.assertEqual(app.listing(), [])
            with self.assertRaisesRegex(ValueError, 'Unverified goal ownership'):
                app.available()
