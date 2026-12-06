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
            self.assertEqual(a.verify(root,cfg,a.hashes(d)),before)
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
