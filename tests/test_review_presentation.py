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

class ReviewMaterials(unittest.TestCase):
    def test_exact_commits_not_dirty_working_copy_and_untrusted_text(self):
        import tempfile, subprocess
        from review_presentation import materials
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            def git(*args):
                return subprocess.check_output(['git','-C',folder,*args],stderr=subprocess.DEVNULL,text=True).strip()
            git('init');git('config','user.email','test@example.invalid');git('config','user.name','Test')
            (root/'guide.md').write_text('Before\n');git('add','.');git('commit','-m','base');base=git('rev-parse','HEAD')
            (root/'guide.md').write_text('<script>do not execute</script>\n');git('commit','-am','candidate');head=git('rev-parse','HEAD')
            (root/'guide.md').write_text('UNREVIEWED DIRTY SECRET\n')
            result=materials({'target':folder,'report':{'target_sha':base,'source_sha':head}})
            self.assertTrue(result['available']);self.assertEqual(result['kind'],'documentation')
            self.assertIn('-Before',result['patch']);self.assertIn('+<script>',result['patch']);self.assertNotIn('DIRTY SECRET',result['patch'])
            self.assertFalse(materials({'target':folder,'report':{'target_sha':'--help','source_sha':head}})['available'])
            (root/'guide.md').write_text('<script>do not execute</script>\n')
            (root/'code.py').write_text('x=1\n');git('add','.');git('commit','-m','runtime')
            self.assertEqual(materials({'target':folder,'report':{'target_sha':base,'source_sha':git('rev-parse','HEAD')}})['kind'],'implementation')
            scoped=materials({'target':folder,'baseline_head':head,'report':{'target_sha':base,'source_sha':git('rev-parse','HEAD')}})
            self.assertEqual(scoped['files'],['code.py'])
            self.assertEqual(scoped['baseRevision'],head)

    def test_navigation_never_grants_acceptance(self):
        from review_presentation import category
        self.assertEqual(category({'status':'decision_required'}),'records')
        item={'canRetest':True,'report':{'source_sha':'a','reviewed_digest':'b'},'retest':{'decision':'pass','source_sha':'a','candidate_digest':'old'}}
        self.assertEqual(category(item),'review')
        item['retest']['candidate_digest']='b';self.assertEqual(category(item),'reviewed')
        item['canRetest']=False;self.assertEqual(category(item),'records')

    def test_existing_answer_handoff_notes_remain_visible_as_reviewed(self):
        from review_presentation import category
        item={'canRetest':True,'report':{'source_sha':'a','reviewed_digest':'b'},'retest':{'decision':'pass','source_sha':'a'}}
        self.assertEqual(category(item),'reviewed')
        item['retest']['source_sha']='old';self.assertEqual(category(item),'review')

    def test_active_phases_and_missing_notes_never_become_reviewed(self):
        from review_presentation import category
        self.assertEqual(category({'canRetest':True,'report':{},'retest':{'decision':'pass'}}),'review')
        self.assertEqual(category({'kind':'work_item','canRetest':True,'report':{'source_sha':'a','reviewed_digest':'b'},'retest':{'decision':'pass','source_sha':'a'}}),'review')
        for phase in ['preflight','implementing','checking','browser_verifying','reviewing','candidate_ci','publishing','remote_checking','reporting']:
            self.assertEqual(category({'status':phase}),'running')

    def test_preview_cap_is_explicit(self):
        import tempfile, subprocess
        from review_presentation import materials
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            def git(*args):return subprocess.check_output(['git','-C',folder,*args],stderr=subprocess.DEVNULL,text=True).strip()
            git('init');git('config','user.email','test@example.invalid');git('config','user.name','Test')
            (root/'guide.md').write_text('Before\n');git('add','.');git('commit','-m','base');base=git('rev-parse','HEAD')
            (root/'guide.md').write_text('x'*200000);git('commit','-am','large')
            result=materials({'target':folder,'report':{'target_sha':base,'source_sha':git('rev-parse','HEAD')}})
            self.assertTrue(result['truncated']);self.assertLessEqual(len(result['patch'].encode()),80000)
