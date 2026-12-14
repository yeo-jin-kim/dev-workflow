"""M1 uses only temporary Git fixtures and operator files."""
import http.client
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import development_console as console
import project_registration as reg
import handoff_server as web
import workflow_jobs as jobs


class Registration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()/'controller'
        self.target = self.root.parent/'app with spaces'
        self.target.mkdir()
        for module in ('workflow_jobs','review_intake','delivery_handoff'):
            ctx = patch(module + '.ROOT', self.root)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.profile = self.root/'projects/walking-story.json'
        self.contract = self.root/'contracts/walking-story/registration.json'
        for f in (self.profile, self.contract):
            f.parent.mkdir(parents=True)
            shutil.copy(ROOT/f.relative_to(self.root), f)
        cfg = reg.read(self.profile)
        for name in cfg['documentation'] + cfg['protected_files']:
            dest = self.target/name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_text('fixture')
        self.package = self.target/'mobile/package.json'
        self.package.write_text(json.dumps({'name':'walking-story','scripts':dict.fromkeys(
            ['typecheck','test','lint'], 'exit 99')}))
        self.git('init','-q')
        self.git('checkout','-qb','main')
        self.git('add','.')
        self.git('-c','user.name=Test','-c','user.email=t@example.invalid','commit','-qm','fixture')
        self.git('remote','add','origin','git@github.com:yeo-jin-kim/walking-story.git')
        self.git('update-ref','refs/remotes/origin/main','HEAD')

    def git(self,*args):
        return reg.git(self.target,*args)

    def register(self):
        return reg.register(self.profile, self.target)

    def test_clean_registration_is_inert_idempotent_and_independent(self):
        result = self.register()
        self.assertEqual(result, self.register())
        self.assertFalse(result['enabled'])
        apps, default = console.registered_projects(registry=result['registry'])
        self.assertEqual(default,'walking-story')
        self.assertEqual(apps[default].listing(),[])
        self.assertFalse(hasattr(apps[default],'create'))
        with self.assertRaises(ValueError):
            console.Console(apps[default].path)
        self.assertFalse((self.root/'.local/work-items').exists())
        self.assertEqual(self.git('status','--porcelain'),'')

    def test_profile_contract_and_registration_drift(self):
        registry = self.register()['registry']
        for path in (self.profile,self.contract):
            before = path.read_text()
            path.write_text(json.dumps(dict(reg.read(path), extra='changed')))
            with self.assertRaises(ValueError):
                console.registered_projects(registry=registry)
            path.write_text(before)
        spec = reg.read(self.root/registry)
        spec['default'] = 'alias'
        spec['projects']['alias'] = spec['projects'].pop('walking-story')
        (self.root/registry).write_text(json.dumps(spec))
        with self.assertRaises(ValueError):
            console.registered_projects(registry=registry)

    def test_refuse_aliases_escapes_and_wrong_remote(self):
        link = self.target.parent/'alias'
        link.symlink_to(self.target)
        for target in [link, self.root, self.root.parent, self.target/'mobile']:
            with self.assertRaises(ValueError):
                reg.register(self.profile, target)
        cfg = reg.read(self.profile)
        self.profile.write_text(json.dumps(dict(cfg,allowed_prefixes=['../bad'])))
        with self.assertRaises(ValueError):
            self.register()
        self.profile.write_text(json.dumps(cfg))
        self.git('remote','set-url','--push','origin','git@github.com:other/app.git')
        with self.assertRaises(ValueError):
            self.register()

    def test_dirty_missing_and_incomplete_inputs(self):
        self.package.write_text('{}')
        with self.assertRaises(ValueError):
            self.register()
        self.git('-c','user.name=Test','-c','user.email=t@example.invalid','commit','-qam','change')
        with self.assertRaises(ValueError):
            self.register()
        self.git('update-ref','refs/remotes/origin/main','HEAD')
        self.package.write_text('{"name":"walking-story","scripts":{}}')
        self.git('-c','user.name=Test','-c','user.email=t@example.invalid','commit','-qam','missing')
        self.git('update-ref','refs/remotes/origin/main','HEAD')
        with self.assertRaisesRegex(ValueError,'checks'):
            self.register()

    def test_mixed_registry_is_additive(self):
        other = self.root.parent/'other'
        other.mkdir()
        profile = self.profile.parent/'existing.json'
        profile.write_text(json.dumps(dict(schema_version=1,enabled=True,target=str(other),
            checks=[['true']],browser={'fixture':True},delivery={'required_gates':['fixture']},
            max_seconds=300,max_cycles=1,planning_seconds=30,allowed_prefixes=['src/'])))
        source = self.profile.parent/'original.json'
        original = json.dumps(dict(schema_version=1,default='existing',projects={'existing':str(profile)}))
        source.write_text(original)
        result = reg.register(self.profile,self.target,source)
        self.assertEqual(source.read_text(),original)
        apps, default = console.registered_projects(registry=result['registry'])
        self.assertEqual(default,'existing')
        self.assertIsInstance(apps[default],console.Console)
        self.assertFalse(apps['walking-story'].cfg['enabled'])
        with self.assertRaises(ValueError):
            reg.register(self.profile,self.target,result['registry'])
        self.package.write_text('in progress')
        apps, default = console.registered_projects(registry=result['registry'])
        self.assertEqual(default, 'existing')
        self.assertTrue(apps[default].cfg['enabled'])
        self.assertTrue(apps['walking-story'].stale)
        self.assertFalse(apps['walking-story'].cfg['enabled'])
        self.assertIn('checkout_drift', apps['walking-story'].policy['activation_blockers'])
        with self.assertRaises(ValueError):
            self.register()
        self.profile.write_text(json.dumps(dict(reg.read(self.profile), name='other')))
        with self.assertRaises(ValueError):
            console.registered_projects(registry=result['registry'])

    def test_disabled_http_rejects_goals_and_review(self):
        registry = self.register()['registry']
        server = web.make_server(self.root/'.local/handoffs',goals_registry=registry)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        headers = {'Origin':'http://127.0.0.1:'+str(server.server_port),
                   'Content-Type':'application/json'}
        def call(path, body=None):
            conn = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            conn.request('GET' if body is None else 'POST',path,body,headers)
            response = conn.getresponse()
            data = json.loads(response.read())
            conn.close()
            return response.status,data
        headers['X-Review-Token'] = call('/api/session')[1]['token']
        self.assertEqual(call('/api/items')[0],403)
        headers.update({'X-Goal-Key':server.goal_access_key,'X-Goal-Project':'walking-story'})
        self.assertFalse(call('/api/goal-project')[1]['enabled'])
        self.assertEqual(call('/api/goals'),(200,[]))
        self.assertEqual(call('/api/goals','{}')[0],403)
        self.assertEqual(call('/api/items'),(200,[]))
        self.assertEqual(call('/api/items/'+'a'*64+'/retest','{}')[0],403)

    def test_scoped_http_without_network(self):
        import socket
        from types import SimpleNamespace
        registry = self.register()['registry']
        def local_server(address, handler):
            return SimpleNamespace(server_port=8123, handler=handler)
        with patch.object(web, 'ThreadingHTTPServer', local_server):
            server = web.make_server(self.root/'.local/handoffs', goals_registry=registry)

        def request(route, token='', body=None):
            method = 'POST' if body else 'GET'
            payload = body or ''
            lines = [f'{method} {route} HTTP/1.0', 'Host: 127.0.0.1:8123',
                     'Origin: http://127.0.0.1:8123','Content-Type: application/json',
                     'X-Goal-Project: walking-story' if token else 'Accept: application/json',
                     'X-Goal-Key: '+server.goal_access_key,'X-Review-Token: '+token,
                     'Content-Length: '+str(len(payload)), '', payload]
            client, handler = socket.socketpair()
            with client, handler:
                client.sendall('\r\n'.join(lines).encode())
                server.handler(handler, ('127.0.0.1', 8123), server)
                handler.shutdown(socket.SHUT_WR)
                response = http.client.HTTPResponse(client)
                response.begin()
                return response.status,json.loads(response.read())
        token = request('/api/session')[1]['token']
        self.assertEqual(request('/api/items',token),(200,[]))
        self.assertFalse(request('/api/goal-project',token)[1]['enabled'])
        for path in ['/api/goals','/api/goals/abc/approve','/api/items/'+'1'*64+'/retest']:
            self.assertEqual(request(path,token,'{}')[0],403)


class WorkItemScope(unittest.TestCase):
    def test_identical_incident_names_isolate_allocations_and_proof(self):
        import test_workflow_jobs as fixtures
        from types import SimpleNamespace
        fixture = fixtures.WorkItems()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        first = fixture.submit()
        second_target = fixture.f.repo.parent/'second'
        shutil.copytree(fixture.f.repo, second_target)
        project = fixture.root/'projects/second.json'
        project.write_text(json.dumps(dict(reg.read(fixture.project),root=str(second_target))))
        policy = fixture.root/'projects/second-policy.json'
        cfg = reg.read(fixture.policy)
        cfg['routes']['task']['project'] = str(project)
        policy.write_text(json.dumps(cfg))
        second = jobs.submit(str(policy),fixture.request)
        self.assertNotEqual(first['id'],second['id'])
        for own, foreign, path in [(first,second,fixture.project),(second,first,project)]:
            app = SimpleNamespace(cfg={'enabled':True},path=path,target=Path(own['target']))
            self.assertTrue(reg.owns_work_item(app, own['id']))
            self.assertFalse(reg.owns_work_item(app, foreign['id']))
            app.path = fixture.root/'projects/wrong.json'
            self.assertFalse(reg.owns_work_item(app, own['id']))
            self.assertTrue(jobs.allocation_path(own['id']).is_file())
            self.assertFalse((jobs.location(own['id'])/'retest.json').exists())

    def test_existing_delivery_can_only_be_reviewed_under_bound_profile(self):
        import test_development_console as fixtures
        case = fixtures.GoalConsole()
        case.setUp()
        self.addCleanup(case.doCleanups)
        draft = case.draft()
        case.approve(draft)
        result = case.process()
        self.assertEqual(result['phase'], 'ready_for_review', result.get('reason'))
        key = result['job_id']
        self.assertTrue(reg.owns_work_item(case.app, key))
        alias = case.path.with_name('renamed.json')
        shutil.copy(case.path, alias)
        self.assertFalse(reg.owns_work_item(console.Console(alias), key))
        case.path.write_text(json.dumps(dict(case.cfg, name='changed')))
        self.assertFalse(reg.owns_work_item(case.app, key))
