"""One mandatory validator per approved delivery. Never substitute a weaker adapter."""
import shared_dispatch as shared
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

from browser_artifacts import hashes
from delivery_evidence import Halt, manifest
from development_loop import save

IOS = 'ios_simulator'
POLICY = Path(__file__).resolve().parents[1]/'contracts/walking-story/ios-validation.json'

def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing or redirected verification input: ' + path.name)
    return json.loads(path.read_text())


def sha(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Unsafe verification file: ' + path.name)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def adapter(project):
    if 'validation' not in project:
        if not project.get('browser'):
            raise ValueError('A mandatory project validation adapter is required')
        return Chrome(project['browser'])
    if 'browser' in project:
        raise ValueError('Ambiguous validation policy')
    plan = project['validation']
    if not isinstance(plan, dict) or plan.get('adapter') != IOS:
        raise ValueError('Unsupported validation adapter')
    if plan.get('device_required') is not False:
        raise ValueError('Physical device verification requires separate evidence and approval')
    spec = read(POLICY)
    if plan != spec['policy'] or project['delivery']['repository'] != spec['repository']:
        raise ValueError('Unapproved mobile repository or validation inputs')
    if spec['gate'] not in project['delivery']['required_gates']:
        raise ValueError('Missing mobile push CI gate')
    return Simulator(plan)


class Chrome:
    name = 'browser'

    def __init__(self, cfg):
        self.cfg = cfg

    def preflight(self, delivery):
        delivery.browser_preflight()

    def execute(self, delivery, before):
        shared.check()
        return delivery.browser_verify(before)

    def verify(self, folder, digest, reported, state):
        from approved_queue import verify_browser
        verify_browser(folder, self.cfg, digest, reported)
        return [p for p in folder.glob('browser*') if p.is_file()]


def count_tests(log):
    def count(key):
        values = re.findall(r'^# ' + key + r' (\d+)$', log, re.M)
        if len(values) != 1:
            raise ValueError('Missing or ambiguous TAP totals')
        return int(values[0])
    total = count('tests')
    if not total or count('pass') != total or any(count(k) for k in ('fail','cancelled','skipped','todo')):
        raise ValueError('Incomplete unit tests')
    return total


def test_nodes(value):
    if isinstance(value, dict):
        if value.get('nodeType') == 'Test Case':
            yield value
        for child in value.values():
            yield from test_nodes(child)
    elif isinstance(value,list):
        for child in value:
            yield from test_nodes(child)


def mobile_result(folder, digest, plan, target, original):
    raw = folder / 'mobile'
    files = hashes(raw)
    for stage in ('install','typecheck','unit','lint','generate','pods','harness','boot','build','ui'):
        if stage + '.log' not in files:
            raise ValueError('Missing native stage: ' + stage)
    if not any(name.startswith('smoke.xcresult/Data/') for name in files) or 'smoke.xcresult/Info.plist' not in files:
        raise ValueError('Missing native result bundle')
    execution = read(folder/'mobile-execution.json')
    argv = [sys.executable, '-I', str(target/'ci/ios_check.py'), 'verify', str(original/'mobile')]
    snapshot = read(folder/'mobile.input.json')
    if (execution.get('exit_code') != 0 or execution.get('input_digest') != digest
            or execution.get('argv') != argv or execution.get('cwd') != str(target)
            or execution.get('log') != str(original/'mobile.log') or snapshot.get('digest') != digest
            or hashlib.sha256(json.dumps(snapshot['files'],sort_keys=True).encode()).hexdigest() != digest):
        raise ValueError('Mobile command or source identity changed')
    if any(snapshot['files'].get(name,{}).get('sha256') != expected for name,expected in plan['inputs'].items()):
        raise ValueError('Unapproved mobile harness')
    spec = read(POLICY)
    tools = read(raw/'tools.json')
    sim = read(raw/'simulator.json')
    if (tools.get('node') != spec['node'] or not tools.get('xcode','').startswith(spec['xcode']+'\n')
            or not tools.get('runtime','').startswith('com.apple.CoreSimulator.SimRuntime.iOS-26-')
            or tools.get('device') != spec['device']
            or not all(tools.get(k) for k in ('device','pod','npm','xcodeproj'))
            or not re.fullmatch('StorySmoke-[a-f0-9]{32}',sim.get('name',''))):
        raise ValueError('Missing Simulator or toolchain identity')
    uuid.UUID(sim['udid'])
    bundle = read(raw/'bundle.json')
    extra = spec.get('required_bundle_files')
    if not isinstance(extra, list) or not extra or not all(isinstance(k, str) and k for k in extra):
        raise ValueError('Missing required bundle files in validation contract')
    required = [spec['app'], 'main.jsbundle', *extra]
    if not isinstance(bundle, dict) or not all(
            isinstance(bundle.get(k), str) and re.fullmatch('[0-9a-f]{64}', bundle[k])
            for k in required):
        raise ValueError('Incomplete app bundle')
    summary = read(raw/'summary.log')
    tests = list(test_nodes(read(raw/'tests.log')))
    if (summary.get('result') != 'Passed' or summary.get('passedTests') != 1 or summary.get('totalTestCount') != 1
            or summary.get('failedTests') != 0 or len(tests) != 1 or tests[0].get('result') != 'Passed'
            or tests[0].get('name','').removesuffix('()') != spec['test']
            or not any(item.get('device',{}).get('deviceId','').lower() == sim['udid'].lower()
                       for item in summary.get('devicesAndConfigurations',[]))):
        raise ValueError('Missing matching successful persistence test')
    for name in ['mobile-execution.json','mobile.input.json','mobile.log']:
        files['../'+name] = sha(folder/name)
    return {'schema_version':1, 'adapter':IOS, 'status':'PASS', 'target_digest':digest,
            'attempt':str(original), 'tools':tools, 'simulator':sim,
            'unit_tests':count_tests((raw/'unit.log').read_text()), 'ui_test':tests[0]['name'],
            'artifacts_sha256':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
            'bundle_sha256':files['bundle.json']}


class Simulator:
    name = IOS

    def __init__(self, plan):
        self.plan = plan

    def protect(self, target, project):
        protected = set(project.get('protected_files',[]))
        for name, expected in self.plan['inputs'].items():
            path = target/name
            if str(path) not in protected or path.resolve() != path or sha(path) != expected:
                raise ValueError('Missing or changed protected mobile input: ' + name)

    def preflight(self, delivery):
        self.protect(delivery.root, delivery.project)
        shared.check(target=delivery.root,resource='simulator')
        cmd = [sys.executable, '-I', str(delivery.root/'ci/ios_check.py'), 'probe']
        if delivery.recorder.command(cmd,'ios-probe',cap=90,reserve=120):
            raise Halt('capability_blocked','Required iOS Simulator or build tools unavailable')

        delivery.mobile_tools = read(delivery.recorder.folder/'ios-probe.log')

    def execute(self, delivery, before):
        shared.check(target=delivery.root,resource='simulator')
        delivery.checkpoint('simulator_verifying')
        self.protect(delivery.root, delivery.project)
        folder = delivery.recorder.folder
        cmd = [sys.executable, '-I', str(delivery.root/'ci/ios_check.py'), 'verify', str(folder/'mobile')]
        if (folder/'mobile').exists() or (folder/'validation.json').exists():
            raise ValueError('Fresh mobile attempt required')
        code = delivery.recorder.command(cmd,'mobile',cap=2400,reserve=120)
        if manifest(delivery.root) != before:
            raise Halt('changes_requested','Mobile source changed during validation')
        if code:
            return delivery.failure_feedback('simulator_failed','Inspect mobile stage logs and xcresult')
        result = mobile_result(folder,before['digest'],self.plan,delivery.root,folder)
        if result['tools'] != delivery.mobile_tools:
            raise Halt('capability_blocked','Mobile toolchain changed after preflight')
        result.update(project=delivery.project['id'], run_id=delivery.state['run_id'])
        save(folder/'validation.json', result)
        delivery.state['mobile_proof'] = result
        delivery.persist()
        return {}

    def verify(self, folder, digest, reported, state):
        recovery = state.get('review_recovery')
        source = state.get('mobile_origin') if recovery else None
        original = Path(source['attempt']) if source else folder
        result = mobile_result(folder, digest, self.plan, Path(state['target']), original)
        result.update(project=state['mobile_project'], run_id=source['run_id'] if source else state['run_id'])
        if result != read(folder/'validation.json') or result != reported or result != state.get('mobile_proof'):
            raise ValueError('Mobile proof differs from sealed verification')
        return [folder/p for p in ('validation.json','mobile-execution.json','mobile.input.json','mobile.log')] + [
            p for p in (folder/'mobile').rglob('*') if p.is_file()]


def verify(project, folder, digest, record, state):
    selected = adapter(project)
    if selected.name == IOS:
        if project['id'] != state.get('mobile_project'):
            raise ValueError('Wrong mobile project')
        selected.protect(Path(state['target']), project)
    return selected.verify(folder, digest, record.get(selected.name), state)


def validate_before_publication(delivery, digest):
    if 'validation' in delivery.project:
        if not delivery.state.get('attempts'):
            raise ValueError('No mobile attempt')
        folder = Path(delivery.state['attempts'][-1]['folder'])
        verify(delivery.project, folder, digest, {IOS:delivery.state.get('mobile_proof')}, delivery.state)
