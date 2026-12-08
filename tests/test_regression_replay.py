"""Replay orchestration faults with a synthetic browser adapter; no model runs."""
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import regression_replay as replay

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve();self.control=self.root/'controller';self.target=self.root/'target';(self.control/'projects').mkdir(parents=True);(self.control/'.local').mkdir();self.target.mkdir();(self.target/'source').write_text('original')
        self.project=self.control/'projects/project.json';self.config=self.control/'projects/replay.json'
        self.project.write_text(json.dumps({'root':str(self.target),'protected_files':[],'browser':{'executable':'synthetic-browser','prepare':['synthetic-prepare','{evidence}/browser'],'validate':['synthetic-validate'],'result_file':'browser-result.json','validator_outputs':[]}}))
        self.cfg={'schema_version':1,'enabled':True,'project':str(self.project),'incident':'fixture','authorization_reference':'Synthetic comparator authority','total_seconds':120};self.config.write_text(json.dumps(self.cfg));self.drift=False
        mocks=[patch.object(replay.jobs,'ROOT',self.control),patch('review_intake.ROOT',self.control),patch('resident_runner.ROOT',self.control),patch.object(replay,'manifest',side_effect=lambda p:{'digest':hashlib.sha256((self.target/'source').read_bytes()).hexdigest() if p==self.target else 'controller'}),patch.object(replay,'browser_run',return_value={'status':'PASS'}),patch('browser_artifacts.seal',return_value=None)]
        for p in mocks:p.start();self.addCleanup(p.stop)
        test=self
        class Recorder:
            def __init__(self,root,state,persist,budget,folder,guard):self.folder=folder;self.guard=guard
            def command(self,argv,label,**kwargs):
                self.guard()
                if label=='prepare':
                    (self.folder/'browser/index.html').write_text('Synthetic browser fixture')
                    if test.drift:(test.target/'source').write_text('unexpected source mutation')
                self.guard();return 0
        p=patch.object(replay,'Recorder',Recorder);p.start();self.addCleanup(p.stop)
    def test_success_preserves_bound_result_without_repair_dispatch(self):
        with patch.object(replay.jobs,'run',side_effect=AssertionError('No repair')):
            result=replay.run(self.config)
        self.assertEqual(result['status'],'passed');self.assertFalse(result['merge_authorized']);self.assertFalse(result['execution_authorized'])
        self.assertEqual(len(list((self.control/'.local/quality-replays').glob('*.json'))),1)
    def test_source_mutation_is_failed_evidence_and_local_decision(self):
        self.drift=True;result=replay.run(self.config)
        self.assertEqual(result['status'],'failed');self.assertIn('changed',result['reason'])
        self.assertEqual(len(list((self.control/'.local/notifications').glob('*.json'))),1)
    def test_unbounded_replay_refused_before_execution(self):
        self.cfg['total_seconds']=3600;self.config.write_text(json.dumps(self.cfg))
        with self.assertRaises(ValueError):replay.run(self.config)
        self.assertEqual(len(list((self.control/'.local/regression-preflight').glob('*.json'))),1)
        self.assertEqual(len(list((self.control/'.local/quality-replays').glob('*.json'))),1)
        self.assertEqual(len(list((self.control/'.local/notifications').glob('*.json'))),1)

    def test_mutation_and_browser_exception_still_checks_final_integrity(self):
        def broken(*args):
            (self.target/'source').write_text('mutated before browser error')
            raise RuntimeError('Browser failed')
        with patch.object(replay,'browser_run',side_effect=broken):result=replay.run(self.config)
        self.assertEqual(result['status'],'failed')
        self.assertEqual(result['final_integrity'],'changed_or_unverifiable')
        self.assertIn('changed',result['integrity_reason'])
