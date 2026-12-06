"""Actual subprocess deadline and abrupt service-death checks, no domain writes."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

WATCHDOG=Path(__file__).resolve().parents[1]/'tools/node_job.py'
class WatchdogTests(unittest.TestCase):
    def run_case(self,crash):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);command=root/'command.json';job=root/'job.json'
            command.write_text(json.dumps([sys.executable,'-c','import time;time.sleep(30)']))
            script='''import os,subprocess,sys,time
argv=sys.argv[1:];argv[argv.index("PARENT")]=str(os.getpid())
p=subprocess.Popen(argv)
if "0.2" in argv:raise SystemExit(p.wait())
time.sleep(30)
'''
            args=[sys.executable,str(WATCHDOG),'--command',str(command),'--job',str(job),'--parent','PARENT','--duration','10' if crash else '0.2','--cwd',tmp]
            with (root/'log').open('w') as log:
                parent=subprocess.Popen([sys.executable,'-c',script,*args],stdout=log,stderr=log,start_new_session=True)
                try:
                    until=time.monotonic()+5
                    while not job.exists() and time.monotonic()<until:time.sleep(.02)
                    self.assertTrue(job.exists())
                    initial=json.loads(job.read_text())
                    if crash:os.kill(parent.pid,signal.SIGKILL)
                    parent.wait(timeout=5)
                    until=time.monotonic()+5
                    while json.loads(job.read_text())['status']!='finished' and time.monotonic()<until:time.sleep(.02)
                    final=json.loads(job.read_text());self.assertEqual(final['status'],'finished')
                    self.assertEqual(final['reason'],'service_disappeared' if crash else 'deadline_or_interrupt')
                    with self.assertRaises(ProcessLookupError):os.kill(initial['pid'],0)
                finally:
                    if parent.poll() is None:parent.kill();parent.wait()
    def test_wall_independent_watchdog_deadline_stops_actual_child(self):self.run_case(False)
    def test_abrupt_service_death_stops_actual_child(self):self.run_case(True)

    def test_late_completion_between_polls_is_not_success(self):
        from unittest.mock import patch,Mock
        sys.path.insert(0,str(WATCHDOG.parent))
        import node_job
        with tempfile.TemporaryDirectory() as tmp:
            process=Mock(pid=999999999,returncode=0);process.poll.return_value=0
            with patch.object(node_job.signal,'signal'),patch.object(node_job.subprocess,'Popen',return_value=process),patch.object(node_job.os,'getppid',return_value=42),patch.object(node_job.os,'killpg'),patch.object(node_job.time,'monotonic',side_effect=[0,0,.11]):
                code=node_job.supervise(['fixed'],tmp,Path(tmp)/'job.json',42,.1)
            self.assertEqual(code,2)
            self.assertEqual(json.loads((Path(tmp)/'job.json').read_text())['reason'],'deadline_or_interrupt')

    def test_exit_during_deadline_termination_preserves_finished_proof(self):
        from unittest.mock import patch,Mock
        sys.path.insert(0,str(WATCHDOG.parent))
        import node_job
        with tempfile.TemporaryDirectory() as tmp:
            process=Mock(pid=999999999,returncode=0);process.poll.return_value=None
            with patch.object(node_job.signal,'signal'),patch.object(node_job.subprocess,'Popen',return_value=process),patch.object(node_job.os,'getppid',return_value=42),patch.object(node_job.os,'killpg',side_effect=ProcessLookupError),patch.object(node_job.time,'monotonic',side_effect=[0,0,.11]):
                code=node_job.supervise(['fixed'],tmp,Path(tmp)/'job.json',42,.1)
            self.assertEqual(code,2)
            self.assertEqual(json.loads((Path(tmp)/'job.json').read_text())['status'],'finished')

    def test_expired_wall_deadline_refuses_even_with_remaining_monotonic_time(self):
        from unittest.mock import patch
        sys.path.insert(0,str(WATCHDOG.parent))
        import node_job
        with tempfile.TemporaryDirectory() as tmp:
            job=Path(tmp)/'job.json'
            with patch('node_job.subprocess.Popen',side_effect=AssertionError('expired grant must not launch')):
                code=node_job.supervise(['unused'],tmp,job,os.getppid(),duration=60,wall_deadline=time.time()-1)
            self.assertEqual(code,2)
            self.assertEqual(json.loads(job.read_text())['reason'],'deadline_or_interrupt')
