"""Fixed groups retain discovered coverage and propagate candidate test failures."""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
SCRIPT=Path(__file__).resolve().parents[1]/'contracts/dev-workflow/evaluations/console/run_checks.py'
class CandidateChecks(unittest.TestCase):
    def test_every_discovered_case_runs_once_and_failure_is_not_suppressed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'tests').mkdir();(root/'tools').mkdir()
            (root/'tests/test_candidate.py').write_text('import unittest\nclass Candidate(unittest.TestCase):\n def test_first(self):pass\n def test_second(self):pass\n def test_failure(self):self.fail("synthetic failure")\n')
            reports=[];failures=[]
            for group in range(3):
                result=subprocess.run([sys.executable,str(SCRIPT),str(root),str(group)],capture_output=True,text=True);reports.append(json.loads(result.stdout.splitlines()[0]));failures.append(result.returncode)
            self.assertEqual(sum(v['selected'] for v in reports),3);self.assertTrue(all(v['discovered']==3 for v in reports));self.assertEqual(sum(code!=0 for code in failures),1)
