"""Synthetic receipts. These tests do not launch a simulator."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import validation as v
from delivery_evidence import Budget, Recorder, manifest
from review_presentation import present


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.project = v.read(ROOT/'projects/walking-story-delivery.example.json')
        self.assertFalse(self.project['enabled'])
        self.spec = v.read(v.POLICY)
        self.assertEqual(v.adapter(self.project).name, v.IOS)

    def test_selection(self):
        self.assertEqual(v.adapter({'browser':{'executable':'chrome'}}).name,'browser')
        for invalid in [{}, {'browser':{}}, dict(self.project,browser={}),
                        dict(self.project,delivery=dict(self.project['delivery'],required_gates=[])),
                        dict(self.project,delivery=dict(self.project['delivery'],repository='other/app'))]:
            with self.assertRaises(ValueError):
                v.adapter(invalid)
        for change in [dict(adapter='none'),dict(device_required=True),dict(inputs={})]:
            with self.assertRaises(ValueError):
                v.adapter(dict(self.project,validation=dict(self.project['validation'],**change)))

    def setup_delivery(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        root = base/'app'
        subprocess.run(['git','init','-q',str(root)],check=True)
        self.folder = base/'attempt'
        self.raw = self.folder/'mobile'
        self.project['protected_files'] = []
        for name in self.spec['policy']['inputs']:
            path = root/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(name)
            self.project['protected_files'].append(str(path))
            self.spec['policy']['inputs'][name] = v.sha(path)
        self.project['validation'] = copy.deepcopy(self.spec['policy'])
        policy = base/'policy.json'
        policy.write_text(json.dumps(self.spec))
        replacement = patch.object(v,'POLICY',policy)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.state = dict(run_id='run',target=str(root),mobile_project=self.project['id'],
                          attempts=[dict(folder=str(self.folder))])
        noop = lambda *args: None
        budget = Budget(self.state,noop,600,1)
        self.d = SimpleNamespace(root=root,project=self.project,state=self.state,persist=noop,
            checkpoint=noop,recorder=Recorder(root,self.state,noop,budget,self.folder,noop))
        self.before = manifest(root)
        self.adapter = v.adapter(self.project)

    def fake(self,argv,cwd,log,*args):
        tools = dict(node=self.spec['node'],xcode=self.spec['xcode']+'\nBuild version fixture',
                     runtime='com.apple.CoreSimulator.SimRuntime.iOS-26-2',
                     device=self.spec['device'],pod='1',npm='1',xcodeproj='1')
        log.write_text(json.dumps(tools))
        if argv[-1]=='probe':
            return 0
        raw = self.raw
        (raw/'smoke.xcresult/Data').mkdir(parents=True)
        for name in ['smoke.xcresult/Info.plist','smoke.xcresult/Data/a']:
            (raw/name).write_text('fixture')
        for stage in 'install typecheck lint generate pods harness boot build ui'.split():
            (raw/(stage+'.log')).write_text(stage)
        (raw/'unit.log').write_text('# tests 2\n# pass 2\n# fail 0\n# cancelled 0\n# skipped 0\n# todo 0\n')
        udid = str(uuid.uuid4())
        for name,obj in {
            'tools.json':tools,'simulator.json':dict(name='StorySmoke-'+uuid.uuid4().hex,udid=udid),
            'bundle.json':{'WalkingStory':'0'*64,'main.jsbundle':'1'*64,
                'PlugIns/WalkingStoryShare.appex/WalkingStoryShare':'2'*64,
                'PlugIns/WalkingStoryShare.appex/Info.plist':'3'*64},
            'summary.log':dict(result='Passed',passedTests=1,totalTestCount=1,failedTests=0,
                devicesAndConfigurations=[dict(device=dict(deviceId=udid))]),
            'tests.log':dict(nodeType='Test Case',name='testStorySurvivesRelaunch()',result='Passed')
        }.items():
            (raw/name).write_text(json.dumps(obj))
        return 0

    def seal(self):
        self.setup_delivery()
        with patch('delivery_evidence.execute',self.fake):
            self.adapter.preflight(self.d)
            self.assertEqual(self.adapter.execute(self.d,self.before),{})
        self.digest = self.before['digest']
        v.validate_before_publication(self.d,self.digest)

    def test_preflight(self):
        self.setup_delivery()
        with patch('delivery_evidence.execute',return_value=1):
            with self.assertRaises(v.Halt):
                self.adapter.preflight(self.d)
        self.project['protected_files'].pop()
        with self.assertRaises(ValueError):
            self.adapter.preflight(self.d)

    def test_protected_inputs_block_drift_before_any_probe(self):
        expected = {
            '.github/workflows/mobile.yml', 'ci/StorySmoke.swift', 'ci/add_ui_target.rb',
            'ci/ios_check.py', 'mobile/package-lock.json', 'mobile/package.json',
            'mobile/scripts/patch-expo-jsi.cjs', 'mobile/app.json',
            'mobile/plugins/withWalkingShare.cjs',
            'mobile/modules/walking-share/package.json',
            'mobile/modules/walking-share/expo-module.config.json',
            'mobile/modules/walking-share/extension/ShareViewController.swift',
            'mobile/modules/walking-share/ios/PostcardMovie.swift',
            'mobile/modules/walking-share/ios/ShareInbox.swift',
            'mobile/modules/walking-share/ios/WalkingShare.podspec',
            'mobile/modules/walking-share/ios/WalkingShareModule.swift',
            'mobile/modules/walking-share/android/build.gradle',
            'mobile/modules/walking-share/android/src/main/AndroidManifest.xml',
            'mobile/modules/walking-share/android/src/main/java/expo/modules/walkingshare/WalkingShareModule.kt',
        }
        self.assertEqual(set(self.spec['policy']['inputs']), expected)
        self.setup_delivery()
        with patch.object(self.d.recorder, 'command') as command:
            self.adapter.protect(self.d.root, self.project)
            for name in sorted(expected):
                with self.subTest(name=name):
                    path = self.d.root / name
                    original = path.read_bytes()
                    path.write_bytes(original + b' ')
                    with self.assertRaisesRegex(ValueError, 'changed protected mobile input'):
                        self.adapter.preflight(self.d)
                    path.write_bytes(original)
            command.assert_not_called()

    def test_embedded_share_extension_is_mandatory(self):
        self.seal()
        path = self.raw/'bundle.json'
        original = v.read(path)
        for name in ('PlugIns/WalkingStoryShare.appex/WalkingStoryShare',
                     'PlugIns/WalkingStoryShare.appex/Info.plist'):
            for value in (None, 'invalid', 123):
                with self.subTest(name=name, value=value):
                    bundle = original.copy()
                    if value is None:
                        del bundle[name]
                    else:
                        bundle[name] = value
                    path.write_text(json.dumps(bundle))
                    with self.assertRaisesRegex(ValueError, 'Incomplete app bundle'):
                        v.validate_before_publication(self.d, self.digest)

    def test_tamper(self):
        self.seal()
        for name in ['build.log','unit.log','tests.log','summary.log','smoke.xcresult/Data/a','tools.json']:
            path = self.raw/name
            old = path.read_bytes()
            path.write_text('{}')
            with self.assertRaises(ValueError):
                v.validate_before_publication(self.d,self.digest)
            path.write_bytes(old)
        (self.raw/'alias').symlink_to(self.raw/'unit.log')
        with self.assertRaises(ValueError):
            v.validate_before_publication(self.d,self.digest)

    def test_binding_and_review_copy(self):
        self.seal()
        row = {v.IOS:self.state['mobile_proof']}
        item = present(dict(report=dict(verification=[row])))
        self.assertTrue(any('Simulator' in g['name'] and g['status']=='passed' for g in item['gateSummary']))
        child = self.folder.parent/'child'
        shutil.copytree(self.folder,child)
        state = dict(self.state,run_id='child')
        with self.assertRaises(ValueError):
            v.verify(self.project,child,self.digest,row,state)
        state.update(review_recovery={'parent':'fixture'},mobile_origin=dict(attempt=str(self.folder),run_id='run'))
        self.assertIn(child/'validation.json',v.verify(self.project,child,self.digest,row,state))
        with self.assertRaises(ValueError):
            v.verify(self.project,child,'bad',row,state)
        with self.assertRaises(ValueError):
            v.verify(self.project,child,self.digest,{},state)

    def test_no_partial_pass(self):
        for value in ['','# tests 0\n# pass 0','# tests 2\n# pass 1','# tests 1\n# tests 1']:
            with self.assertRaises(ValueError):
                v.count_tests(value)

    def test_synthetic_delivery_through_branch_report(self):
        import test_delivery_loop
        import delivery_evidence
        fixture = test_delivery_loop.DeliveryTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        cfg = v.read(fixture.project)
        cfg.pop('browser')
        cfg['protected_files'] = []
        self.spec.update(repository=cfg['delivery']['repository'],gate=cfg['delivery']['required_gates'][0])
        for name in self.spec['policy']['inputs']:
            path = fixture.repo/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(name)
            cfg['protected_files'].append(str(path))
            self.spec['policy']['inputs'][name] = v.sha(path)
        fixture.cmd('git','add','.')
        fixture.cmd('git','commit','-qm','Synthetic harness')
        cfg['validation'] = self.spec['policy']
        fixture.project.write_text(json.dumps(cfg))
        policy = fixture.control/'contracts/mobile.json'
        policy.write_text(json.dumps(self.spec))
        execute = delivery_evidence.execute
        def run(argv,cwd,log,*args,**kwargs):
            if log.name in ('ios-probe.log','mobile.log'):
                self.raw = log.parent/'mobile'
                return self.fake(argv,cwd,log)
            return execute(argv,cwd,log,*args,**kwargs)
        with patch.object(v,'POLICY',policy),patch.object(delivery_evidence,'execute',run):
            delivery = fixture.delivery()
            state = delivery.run()
            self.assertEqual(state['status'],'ready_for_merge_approval',state.get('handoff'))
            report = v.read(Path(state['report']))
            self.assertEqual(report['identity']['mobile_proof'],report['verification'][-1][v.IOS])
            self.assertEqual(state['mobile_proof']['target_digest'],report['reviewed_digest'])
            fixture.browser_mock.assert_not_called()
