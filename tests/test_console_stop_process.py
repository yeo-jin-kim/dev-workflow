"""Actual controlled subprocess stop; model/browser/GitHub CLIs are synthetic."""
import json,os,shutil,subprocess,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_development_console as fixture
import development_console as c
import work_cancellation as cancel
TOOLS=Path(__file__).resolve().parents[1]/'tools'
class ProcessStops(unittest.TestCase):
    create=fixture.GoalConsole.create;draft=fixture.GoalConsole.draft;process=fixture.GoalConsole.process;approve=fixture.GoalConsole.approve
    def setUp(self):
        fixture.GoalConsole.setUp(self);self.base=self.root.parent
        shutil.copytree(TOOLS,self.root/'tools',ignore=shutil.ignore_patterns('__pycache__'));shutil.copytree(TOOLS.parent/'schemas',self.root/'schemas',dirs_exist_ok=True)
        (self.root/'.gitignore').write_text('.local/\n__pycache__/\n*.pyc\n')
        p=patch.object(c,'__file__',str(self.root/'tools/development_console.py'));p.start();self.addCleanup(p.stop)
        self.marker=self.base/'started.json';self.private=self.root/'.local';self.private.mkdir(exist_ok=True);(self.private/'plan.json').write_text(json.dumps(self.plan))
        p=patch.dict(os.environ,{'STOP_STARTED':str(self.marker),'STOP_FIXTURE_PLAN':str(self.private/'plan.json')});p.start();self.addCleanup(p.stop)
        planner=self.f.f.bindir/'planner';planner.write_text('''#!/usr/bin/env python3
import json,os,subprocess,sys,time
from pathlib import Path
child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'])
Path(os.environ['STOP_STARTED']).write_text(json.dumps({'child':child.pid,'group':os.getpgrp()}))
time.sleep(1.3)
Path(sys.argv[sys.argv.index('-o')+1]).write_text(Path(os.environ['STOP_FIXTURE_PLAN']).read_text())
''');planner.chmod(0o755);self.cfg['planner_executable']=str(planner)
        self.path.write_text(json.dumps(self.cfg));self.app=c.Console(self.path)
        browser=self.f.f.bindir/'synthetic-browser';browser.write_text('''#!/usr/bin/env python3
import sys
print('Synthetic Chrome' if '--version' in sys.argv else '<pre id="results">{"status":"PASS","userAgent":"HeadlessChrome synthetic fixture"}</pre>')
''');browser.chmod(0o755)
        prepare='from pathlib import Path; import sys; p=Path(sys.argv[1]); p.mkdir(parents=True,exist_ok=True); (p/"index.html").write_text("synthetic browser fixture")'
        self.cfg['browser']['prepare']=[sys.executable,'-c',prepare,'{evidence}/browser'];self.path.write_text(json.dumps(self.cfg));self.app=c.Console(self.path)
        codex=self.f.f.bindir/'codex';script=codex.read_text();script=script.replace("if schema=='implementation.schema.json':", "if schema=='implementation.schema.json':\n  if not os.environ.get('STOP_PUSH'):\n   child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);Path(os.environ['STOP_STARTED']).write_text(json.dumps({'child':child.pid,'group':os.getpgrp()}));__import__('time').sleep(1.3)")
        codex.write_text(script)
        self.other=subprocess.Popen([sys.executable,'-c','import time;time.sleep(40)'],start_new_session=True);self.addCleanup(self.cleanup_other)
    def cleanup_other(self):
        if self.other.poll() is None:self.other.terminate()
        self.other.wait()
    def wait(self,predicate,seconds=20):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            try:
                result=predicate()
                if result:return result
            except (ValueError,FileNotFoundError,json.JSONDecodeError):pass
            time.sleep(.03)
        saved=TOOLS.parent/'.local/safe-cancellation'/self._testMethodName;saved.mkdir(exist_ok=True)
        shutil.copytree(self.root/'.local',saved/'evidence',dirs_exist_ok=True)
        states=[json.loads(p.read_text()) for p in (self.root/'.local/development-console').glob('*/state.json')]
        self.fail('Controlled process fixture timed out: '+str([(s['phase'],s.get('reason')) for s in states]))
    def launch(self,v):
        s=self.app.load(v['id'])[1];self.pending.clear();self.launch_original(self.app,v['id'],'run' if s.get('approval') else 'plan',s['claim'])
    def finish_stop(self,v):
        self.wait(lambda:self.marker.exists());started=json.loads(self.marker.read_text());s=self.app.load(v['id'])[1];approval=dict(s.get('approval') or {})
        requested=self.app.request_stop(v['id'],{'binding':v['stop_binding'],'reason':'Native synthetic process stop'});self.assertEqual(requested['phase'],'stop_requested');self.assertIsNone(self.other.poll())
        # Reopening the controller does not replay work or reset the allowance.
        restored=c.Console(self.path);done=self.wait(lambda:(x if (x:=restored.view(v['id']))['phase']=='stopped' else None));self.assertFalse(done['execution']['canRetest'] if done.get('execution') else False)
        self.assertEqual(restored.load(v['id'])[1].get('approval') or {},approval);self.assertIsNone(self.other.poll())
        if started.get('group'):self.assertEqual(cancel.group_members(started['group']),[])
        return done
    def test_actual_planner_group_and_descendant_stop_before_draft_adoption(self):
        v=self.create();self.launch(v);done=self.finish_stop(v);self.assertIsNone(done['plan']);self.assertIsNone(done['job_id'])
    def test_actual_implementation_stops_before_checks_retry_or_publication(self):
        v=self.draft();self.approve(v);v=self.app.view(v['id']);self.launch(v);done=self.finish_stop(v)
        self.assertTrue((self.f.f.repo/'task.txt').read_text().startswith('good'));self.assertEqual((self.f.f.fixture_state/'workers').read_text(),'1');self.assertFalse((self.f.f.fixture_state/'cihead').exists())
        self.assertEqual(c.jobs.run(done['job_id'])['status'],'stopped');self.assertEqual((self.f.f.fixture_state/'workers').read_text(),'1')
    def test_inflight_atomic_push_finishes_and_is_preserved_without_following_ci(self):
        real_git=shutil.which('git');wrapper=self.f.f.bindir/'git'
        script='#!'+sys.executable+'\nimport os,sys,time,json,subprocess\nfrom pathlib import Path\na=sys.argv[1:]\nif "push" in a:\n Path(os.environ["STOP_STARTED"]).write_text(json.dumps({"push":True}));time.sleep(1.3)\nraise SystemExit(subprocess.call(['+repr(real_git)+',*a]))\n'
        wrapper.write_text(script);wrapper.chmod(0o755)
        with patch.dict(os.environ,{'STOP_PUSH':'1'}):
            v=self.draft();self.approve(v);v=self.app.view(v['id']);self.launch(v);done=self.finish_stop(v)
        scope=c.jobs.status(done['job_id']);branch=self.f.f.cmd('git','branch','--show-current');head=self.f.f.cmd('git','rev-parse','HEAD')
        self.assertEqual(self.f.f.cmd('git','--git-dir',str(self.f.f.remote),'rev-parse','refs/heads/'+branch),head);self.assertFalse((self.f.f.fixture_state/'cihead').exists());self.assertTrue(any(r['action']=='git push' for r in done['stop']['publication_commands']));self.assertEqual(scope['status'],'stopped')

    def test_resident_handoff_detached_root_stops_without_replay(self):
        import test_console_resident as handoff
        import resident_service as service
        handoff.prepare(self)
        resident=service.activate(self.config,'Synthetic activation')
        self.assertFalse(resident.tick())
        self.assertFalse(resident.tick())
        done=self.finish_stop(self.waiting)
        self.assertEqual(done['phase'],'stopped')
        self.assertEqual(sum(e['kind']=='resident_admitted' for e in done['history']),1)
