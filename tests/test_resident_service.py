"""Service stop/resume never renews a resident's original journal."""
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import resident_service as service
import test_resident_runner as fixtures

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.ResidentTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
    def test_stop_resume_preserves_original_deadline_and_history(self):
        resident=service.activate(self.f.path,'Synthetic service owner authorization')
        original=resident.journal.read_bytes();(resident.folder/'stop').write_text('{"reason":"operator"}')
        self.assertFalse(resident.guard())
        receipt=service.resume(self.f.path,'Synthetic resume within existing window')
        self.assertFalse(receipt['budget_renewed']);self.assertEqual(resident.journal.read_bytes(),original)
        self.assertTrue(resident.guard());self.assertEqual(len(list((resident.folder/'resumes').glob('*.json'))),1)
    def test_expired_grant_cannot_resume_or_activate(self):
        resident=service.activate(self.f.path,'Synthetic initial authorization');(resident.folder/'stop').write_text('{}')
        with patch('bounded_clock.time.time',return_value=time.time()+100):
            with self.assertRaises(TimeoutError):service.resume(self.f.path,'Do not renew')
            with self.assertRaises(ValueError):service.activate(self.f.path,'Do not renew')
        self.assertTrue((resident.folder/'stop').exists())
    def test_supervise_requires_explicit_activation(self):
        with self.assertRaisesRegex(ValueError,'Activate'):service.supervise(self.f.path)
    def test_launch_agent_does_not_accept_arbitrary_destination(self):
        service.activate(self.f.path,'Synthetic activation')
        with self.assertRaisesRegex(ValueError,'LaunchAgents'):service.launch_agent(self.f.path,self.f.root/'arbitrary.plist')
    def test_missing_resume_reference_cannot_clear_stop(self):
        resident=service.activate(self.f.path,'Synthetic activation');(resident.folder/'stop').write_text('{}')
        with self.assertRaises(ValueError):service.resume(self.f.path,'')
        self.assertTrue((resident.folder/'stop').exists())

    def test_surviving_child_lease_prevents_supervisor_respawn(self):
        import os,fcntl
        resident=service.activate(self.f.path,'Synthetic activation');fd=os.open(resident.folder/'service.lock',os.O_CREAT|os.O_RDWR,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with patch.object(service.subprocess,'Popen',side_effect=AssertionError('Do not duplicate surviving runner')):service.supervise(self.f.path)
            self.assertEqual(json.loads((resident.folder/'supervisor.json').read_text())['status'],'resident_already_running')
            with self.assertRaisesRegex(ValueError,'lifetime lease'):resident.run(once=True)
        finally:os.close(fd)

    def test_inherited_lease_must_match_exact_service_inode(self):
        import os
        resident=service.activate(self.f.path,'Synthetic activation');(resident.folder/'service.lock').touch();fd=os.open(self.f.root/'foreign.lock',os.O_CREAT|os.O_RDWR,0o600)
        with self.assertRaisesRegex(ValueError,'Invalid inherited'):resident.run(once=True,lease_fd=fd)

    def test_launch_agent_preserves_operator_executable_path(self):
        import os,plistlib
        service.activate(self.f.path,'Synthetic activation')
        destination=self.f.root/'Library/LaunchAgents'/('dev.workflow.'+self.f.cfg['id']+'.plist')
        with patch.object(service.Path,'home',return_value=self.f.root),patch.dict(os.environ,{'PATH':'/fixture/tools:/usr/bin:/bin'}):service.launch_agent(self.f.path,destination)
        self.assertEqual(plistlib.loads(destination.read_bytes())['EnvironmentVariables']['PATH'],'/fixture/tools:/usr/bin:/bin')
