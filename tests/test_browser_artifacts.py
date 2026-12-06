"""Validator output separation and immutable input enforcement."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import browser_artifacts as a

class Artifacts(unittest.TestCase):
    def test_output_is_bound_but_never_exempts_harness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);d=root/'browser';d.mkdir();(d/'index.html').write_text('input')
            cfg={'validator_outputs':['report.json']};before=a.prepare(d,cfg)
            (d/'report.json').write_text('{"passed":true}');a.seal(root,cfg,before)
            self.assertEqual(a.verify(root,cfg,a.hashes(d)),{k:v['sha256'] for k,v in before.items() if v['type']=='file'})
            (d/'report.json').write_text('tamper')
            with self.assertRaises(ValueError):a.verify(root,cfg,a.hashes(d))
            (d/'report.json').write_text('{"passed":true}');(d/'index.html').write_text('tamper')
            with self.assertRaises(ValueError):a.verify(root,cfg,a.hashes(d))
    def test_overlap_undeclared_missing_and_traversal_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);d=root/'browser';d.mkdir();(d/'index.html').write_text('input')
            for name in ['index.html','../escape','/absolute','a/./b','browser-result.json']:
                with self.assertRaises(ValueError):a.prepare(d,{'validator_outputs':[name]})
            cfg={'validator_outputs':['report']};before=a.prepare(d,cfg)
            with self.assertRaises(ValueError):a.seal(root,cfg,before)
            (d/'report').write_text('ok');(d/'extra').write_text('undeclared')
            with self.assertRaises(ValueError):a.seal(root,cfg,before)

class ClockAllowance(unittest.TestCase):
    def test_sleep_does_not_renew_and_backward_drift_stops(self):
        from unittest.mock import patch
        import workflow_jobs as j
        state={'created_at':100,'created_monotonic':10,'boot_reference':90,'deadline':200,'deadline_monotonic':110}
        with patch.object(j.time,'time',return_value=180),patch.object(j.time,'monotonic',return_value=20):
            self.assertEqual(j.remaining(state),20)
        with patch.object(j.time,'time',return_value=201),patch.object(j.time,'monotonic',return_value=20):
            with self.assertRaises(TimeoutError):j.remaining(state)
        with patch.object(j.time,'time',return_value=120),patch.object(j.time,'monotonic',return_value=40):
            with self.assertRaises(ValueError):j.remaining(state)

class TimeoutDiagnostics(unittest.TestCase):
    def test_shared_group_timeout_is_recorded_before_caller_termination(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);log=root/'phase.log'
            script="import os,sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from development_loop import execute;os.environ['DEV_WORKFLOW_GROUP_BOUNDARY']=str(os.getpgrp());execute([sys.executable,'-c','import time;time.sleep(30)'],Path(sys.argv[2]),Path(sys.argv[3]),.1)"
            p=subprocess.Popen([sys.executable,'-c',script,str(Path(a.__file__).parent),str(root),str(log)],start_new_session=True)
            try:
                p.wait(timeout=5)
                receipt=json.loads((root/'phase-termination.json').read_text())
                self.assertEqual(receipt['reason'],'phase_timeout');self.assertNotEqual(p.returncode,0)
            finally:
                if p.poll() is None:p.kill();p.wait()

class ClockHighWater(unittest.TestCase):
    def test_observed_forward_jump_cannot_be_rolled_back_to_renew(self):
        from unittest.mock import patch
        import bounded_clock as clock
        with tempfile.TemporaryDirectory() as tmp:
            watermark=Path(tmp)/'clock.json'
            with patch.object(clock.time,'time',return_value=180),patch.object(clock.time,'monotonic',return_value=20):
                self.assertEqual(clock.remaining(100,10,200,110,watermark),20)
            # Still ahead of the original boot offset, but behind observed time.
            with patch.object(clock.time,'time',return_value=150),patch.object(clock.time,'monotonic',return_value=21):
                with self.assertRaises(ValueError):clock.remaining(100,10,200,110,watermark)

class HarnessTree(unittest.TestCase):
    def test_directory_mode_and_special_entries_are_bound(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);d=root/'browser';d.mkdir();f=d/'index.html';f.write_text('input')
            before=a.prepare(d,{})
            (d/'empty').mkdir()
            with self.assertRaises(ValueError):a.seal(root,{},before)
            (d/'empty').rmdir();f.chmod(0o700)
            with self.assertRaises(ValueError):a.seal(root,{},before)
            f.chmod(before['index.html']['mode']);os.mkfifo(d/'pipe')
            with self.assertRaises(ValueError):a.hashes(d)
