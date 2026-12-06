import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from review_presentation import present

class Presentation(unittest.TestCase):
    def test_missing_is_never_passed(self):
        item=present({})
        self.assertTrue(all(g['status']=='missing' for g in item['gateSummary']))
        self.assertIsNone(item['reviewBinding'])
    def test_latest_checks_and_exact_revision(self):
        item=present({'report':{'source_sha':'candidate','target_sha':'base','report_id':'report','verification':[{'checks':[{'exit_code':0,'argv':['check']},{'exit_code':1}],'browser':{'status':'PASS'}}],'review':{'verdict':'fail'},'ci':{'status':'success'}}})
        self.assertEqual([g['status'] for g in item['gateSummary']],['passed','failed','passed','failed','passed'])
        self.assertEqual(item['reviewBinding']['source_sha'],'candidate')
