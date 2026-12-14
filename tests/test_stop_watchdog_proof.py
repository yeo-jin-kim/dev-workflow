"""Actual deadline cleanup can close an incomplete command without inventing success."""
import json,os,subprocess,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import work_cancellation as cancel
TOOLS=Path(__file__).resolve().parents[1]/'tools'
class StopWatchdogProof(unittest.TestCase):
    def test_deadline_group_receipt_closes_killed_command_after_stop(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();folder=root/'.local/development-console'/('a'*32);folder.mkdir(parents=True)
            state={'id':'a'*32,'claim':'b'*32,'profile_path':str(root/'projects/fixture.json'),'revision':1,'draft_hash':None};path,digest=cancel.prepare(root,folder,state,'plan');scope=cancel.scope(path,digest);marker=folder/'started';command=folder/'command.json'
            worker='import os,sys; from pathlib import Path; import development_loop; os.environ["DEV_WORKFLOW_GROUP_BOUNDARY"]=str(os.getpgrp()); development_loop.execute([sys.executable,"-c",'+repr('from pathlib import Path; import time; Path('+repr(str(marker))+').write_text("started");time.sleep(20)')+'],Path('+repr(str(root))+'),Path('+repr(str(folder/'leaf.log'))+'),15)'
            command.write_text(json.dumps([sys.executable,'-c',worker]))
            parent='import os,sys; from pathlib import Path; import work_cancellation as c; from development_loop import execute\nwith c.bound(sys.argv[1],sys.argv[2]):\n try:\n  execute([sys.executable,sys.argv[3],"--command",sys.argv[4],"--job",sys.argv[5],"--parent",str(os.getpid()),"--duration","1.5","--cwd",sys.argv[6]],Path(sys.argv[6]),Path(sys.argv[7]),8);c.check()\n except c.Cancelled:c.completion(c.scope())\n'
            env=dict(os.environ,PYTHONPATH=str(TOOLS));process=subprocess.Popen([sys.executable,'-c',parent,path,digest,str(TOOLS/'node_job.py'),str(command),str(folder/'watchdog.json'),str(root),str(folder/'parent.log')],env=env,start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                until=time.monotonic()+5
                while not marker.exists() and time.monotonic()<until:time.sleep(.01)
                self.assertTrue(marker.exists())
                with cancel.boundary(scope,allow_stop=True):cancel.request(scope,'Stop before original watchdog deadline')
                out,error=process.communicate(timeout=8);self.assertEqual(process.returncode,0,error)
                self.assertTrue((folder/(state['claim']+'.stop-complete.json')).exists());records=[json.loads(p.read_text()) for p in scope['ledger'].glob('*.json')]
                self.assertTrue(any(r.get('kind')=='command' and r.get('status')=='running' for r in records));self.assertEqual(json.loads((folder/'watchdog.json').read_text())['group_quiescent'],True)
            finally:
                if process.poll() is None:process.kill();process.wait()
    def test_capture_timeout_with_live_descendant_cannot_confirm_stop(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();folder=root/'.local/development-console'/('c'*32);folder.mkdir(parents=True)
            state={'id':'c'*32,'claim':'d'*32,'profile_path':str(root/'projects/fixture.json'),'revision':1,'draft_hash':None};path,digest=cancel.prepare(root,folder,state,'plan');scope=cancel.scope(path,digest);marker=folder/'started';refused=folder/'refused'
            child='import subprocess,sys,time;from pathlib import Path;subprocess.Popen([sys.executable,"-c","import time;time.sleep(1.5)"]);Path('+repr(str(marker))+').write_text("started");time.sleep(20)'
            parent='import sys,subprocess;from pathlib import Path;import work_cancellation as c\nwith c.bound(sys.argv[1],sys.argv[2]):\n try:c.capture([sys.executable,"-c",sys.argv[3]],Path(sys.argv[4]),.7)\n except subprocess.TimeoutExpired:\n  try:c.completion(c.scope())\n  except c.Unverified:Path(sys.argv[5]).write_text("termination refused")\n'
            process=subprocess.Popen([sys.executable,'-c',parent,path,digest,child,str(root),str(refused)],env=dict(os.environ,PYTHONPATH=str(TOOLS)),start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                until=time.monotonic()+5
                while not marker.exists() and time.monotonic()<until:time.sleep(.01)
                self.assertTrue(marker.exists())
                with cancel.boundary(scope,allow_stop=True):cancel.request(scope,'Stop during capture')
                _,error=process.communicate(timeout=5);self.assertEqual(process.returncode,0,error);self.assertTrue(refused.exists());self.assertFalse((folder/(state['claim']+'.stop-complete.json')).exists())
                until=time.monotonic()+3
                while cancel.group_members(process.pid) and time.monotonic()<until:time.sleep(.02)
                self.assertEqual(cancel.group_members(process.pid),[])
                cancel.verify(scope,process.pid)  # Root-group proof closes interrupted capture only after descendants end.
            finally:
                if process.poll() is None:process.kill();process.wait()
