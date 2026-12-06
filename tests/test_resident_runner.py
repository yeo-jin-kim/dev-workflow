"""Resident dispatch faults; engine fixtures are synthetic, not real AI runs."""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import resident_runner as r

class ResidentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
        self.key='a'*64;self.path=self.root/'resident.json'
        self.cfg={'schema_version':1,'id':'test','enabled':True,'authorization_reference':'Synthetic owner authorization','total_seconds':30,'poll_seconds':1,'work_items':[self.key]}
        self.path.write_text(json.dumps(self.cfg));self.state={'status':'queued','deadline':time.time()+10}
        for obj,name,value in [(r,'ROOT',self.root),(r.jobs,'ROOT',self.root)]:
            p=patch.object(obj,name,value);p.start();self.addCleanup(p.stop)
        for name,value in [('control_file',lambda path,scope:Path(path)),('manifest',lambda root:{'digest':'fixed-controller'})]:
            p=patch.object(r,name,value);p.start();self.addCleanup(p.stop)
        self.load=patch.object(r.jobs,'load',return_value=None);self.load.start();self.addCleanup(self.load.stop)
        p=patch.object(r.jobs,'status',side_effect=lambda key:dict(self.state));p.start();self.addCleanup(p.stop)
    def test_single_dispatch_and_notification_across_restart(self):
        def execute(key):self.state['status']='awaiting_human_retest';return self.state
        with patch.object(r.jobs,'run',side_effect=execute) as run:
            resident=r.Resident(self.path);resident.tick();r.Resident(self.path).tick()
            self.assertEqual(run.call_count,1)
        self.assertEqual(len(list((self.root/'.local/notifications').glob('*.json'))),1)
    def test_ambiguous_claim_never_replays(self):
        resident=r.Resident(self.path)
        (resident.folder/(self.key+'.dispatch.json')).write_text('{}');self.state['status']='running'
        with patch.object(r.jobs,'run',side_effect=AssertionError('must not replay')):resident.tick()
        self.assertEqual(json.loads(next((self.root/'.local/notifications').glob('*.json')).read_text())['status'],'interrupted')
    def test_lost_journal_and_changed_grant_do_not_renew(self):
        resident=r.Resident(self.path);resident.journal.unlink()
        with self.assertRaisesRegex(ValueError,'no renewed'):r.Resident(self.path)
    def test_expired_or_stopped_resident_does_not_run(self):
        resident=r.Resident(self.path);(resident.folder/'stop').write_text('{}')
        with patch.object(r.jobs,'run',side_effect=AssertionError('stopped')):self.assertFalse(resident.tick())
    def test_job_cannot_outlive_resident(self):
        self.state['deadline']=time.time()+1000
        with patch.object(r.jobs,'run',side_effect=AssertionError('outlives service')):r.Resident(self.path).tick()
        self.assertTrue((self.root/'.local/residents/test/attention.json').exists())
    def test_disabled_example_is_not_a_grant(self):
        self.cfg['enabled']=False;self.path.write_text(json.dumps(self.cfg))
        with self.assertRaises(ValueError):r.Resident(self.path)

    def test_sequence_errors_keep_keyed_history_and_service_reason(self):
        import goal_sequence as sequence
        self.cfg.update(work_items=[],sequences=[self.key]);self.path.write_text(json.dumps(self.cfg))
        with patch.object(sequence,'load',return_value=(None,{'deadline':time.time()+10},{})):
            resident=r.Resident(self.path)
        for error in [ValueError('Authority changed'),TimeoutError('Sequence expired')]:
            with patch.object(sequence,'load',side_effect=error):resident.run(once=True)
        history=list((resident.folder/'attention').glob('*.json'));self.assertEqual(len(history),2)
        service=json.loads((resident.folder/'service.json').read_text())
        self.assertEqual(service['failure']['reason'],'Sequence expired')
        self.assertEqual(service['status'],'budget_exhausted')
        self.assertEqual(len(list((self.root/'.local/notifications').glob('*.json'))),2)

    def test_initial_sequence_load_failure_is_preserved_without_allocation(self):
        import goal_sequence as sequence
        self.cfg.update(work_items=[],sequences=[self.key]);self.path.write_text(json.dumps(self.cfg))
        for _ in range(2):
            with patch.object(sequence,'load',side_effect=ValueError('Sequence approval missing')):
                with self.assertRaisesRegex(ValueError,'approval missing'):r.Resident(self.path)
        folder=self.root/'.local/residents/test'
        self.assertEqual(len(list((folder/'attention').glob('*.json'))),1)
        service=json.loads((folder/'service.json').read_text())
        self.assertEqual(service['phase'],'initialization');self.assertEqual(service['failure']['reason'],'Sequence approval missing')
        self.assertFalse((self.root/'.local/resident-journal/test.json').exists())
        self.assertEqual(len(list((self.root/'.local/notifications').glob('*.json'))),1)
