"""Operator-granted review-only recovery. Original work items are never rewritten."""
import shared_dispatch as shared
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time

import workflow_jobs as jobs
from development_loop import effective_contract, lock
from delivery_evidence import Budget, Halt, Recorder, git, manifest, environment_identity
from delivery_loop import Delivery
from delivery_publish import Publisher


def hashes(folder):
    result = {}
    for path in sorted(folder.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlink recovery evidence refused')
        if path.is_file():
            result[str(path.resolve())] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def folder_for(key):
    jobs.location(key)  # Same strict ID grammar, separate evidence namespace.
    return jobs.private(jobs.ROOT / '.local/review-resumes' / key)


def verification_environment(watchdog):
    # Supervised process-group identity is launch bookkeeping, but historical
    # receipts included it. Reconstruct that one original value; keep all other
    # environment/dependency fields bound without exposing their values.
    from delivery_evidence import _LAUNCH_ENV
    values = {k:v for k,v in os.environ.items() if k not in _LAUNCH_ENV}
    if watchdog.get('pgid'):
        values['DEV_WORKFLOW_GROUP_BOUNDARY'] = str(watchdog['pgid'])
    result = environment_identity()
    result['inherited_sha256'] = hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()
    return result


def require_parent(state, route):
    # A separate review-only outcome cannot seal an interrupted managed dispatch.
    if 'recovery_version' in state:
        raise ValueError('Managed delivery requires original completion evidence')
    if 'integration' in route or state['engine'] != 'delivery' or state['status'] not in {'decision_required', 'interrupted', 'budget_exhausted'}:
        raise ValueError('Only interrupted generic delivery review can resume')


def parent_inputs(key):
    folder, state, _, route, target = jobs.load(key, allow_controller_change=True)
    require_parent(state, route)
    watchdog = jobs.read(folder / 'watchdog.json')
    if watchdog.get('status') != 'finished' or watchdog.get('returncode') is None:
        raise ValueError('Original worker termination unverified')
    pgid = watchdog.get('pgid')
    if type(pgid) is not int or pgid <= 1:
        raise ValueError('Valid recorded process-group identity required for termination verification')
    if pgid:
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            pass
        else:
            raise ValueError('Original worker group may still exist')
    source = folder / 'delivery'
    old = jobs.read(source / 'state.json')
    if old.get('status') != 'reviewing' or old.get('last_review') or old.get('decision_requests') or not old.get('attempts'):
        raise ValueError('No unfinished review; genuine verdicts/decisions cannot be bypassed')
    attempt = jobs.private(old['attempts'][-1]['folder'])
    if attempt.parent != source or any((attempt / name).exists() for name in ['review.json', 'review-format.json']):
        raise ValueError('Existing review verdict cannot be replaced')
    digest = manifest(target)['digest']
    head = git(target, 'rev-parse', 'HEAD')
    if git(target, 'status', '--porcelain') or head != old.get('published_sha'):
        raise ValueError('Clean unchanged published candidate required')
    project_path = jobs.control_file(route['project'], 'projects')
    cfg = jobs.read(project_path)
    if git(target, 'branch', '--show-current') != cfg['delivery']['head']:
        raise ValueError('Candidate branch changed')
    if old.get('controls', {}).get('protected') != {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [project_path, jobs.control_file(cfg['contract'], 'contracts'),
             *[Path(p).resolve() for p in cfg.get('protected_files', [])]]}:
        raise ValueError('Original protected authority changed')
    contract = effective_contract(jobs.read(jobs.control_file(cfg['contract'], 'contracts')))
    if jobs.read(attempt / 'review.input.json').get('digest') != digest:
        raise ValueError('Interrupted review candidate changed')
    checks = sorted(attempt.glob('check-*-execution.json'))
    if {p.name for p in checks} != {'check-%d-execution.json'%i for i in range(len(contract['checks']))}:
        raise ValueError('All original checks required')
    for p in checks:
        i=int(p.name.split('-')[1])
        check = jobs.read(p)
        if (check.get('exit_code') != 0 or check.get('input_digest') != digest
                or i>=len(contract['checks']) or check.get('cwd') != str(target)
                or check.get('argv') != __import__('delivery_loop').expanded(contract['checks'][i],target,attempt)):
            raise ValueError('Original passing checks do not match candidate/contract')
    import validation
    kind = validation.adapter(cfg).name
    filename = 'validation.json' if kind == validation.IOS else 'browser-result.json'
    validation.verify(cfg, attempt, digest, {kind:jobs.read(attempt / filename)}, old)
    if cfg.get('environment_commands') or old.get('environment_binding',{}).get('dependency_probes'):
        raise ValueError('Dependency probes require fresh validation; review-only recovery unavailable')
    if old.get('environment_binding', {}).get('inherited') != verification_environment(watchdog):
        raise ValueError('Verification environment changed; original tests cannot be reused')
    ci = old.get('last_ci', {})
    if ci.get('status') != 'success' or ci.get('head') != head or ci.get('base') != old.get('base_sha'):
        raise ValueError('Original exact-head CI required')
    return folder, old, attempt, target, project_path, cfg, contract, head, digest


def allocate(grant_path):
    grant_path = jobs.control_file(grant_path, 'projects')
    grant = jobs.read(grant_path)
    required = {'schema_version', 'enabled', 'kind', 'grant_id', 'work_item', 'candidate_sha',
                'candidate_digest', 'seconds', 'repair_cycles', 'authorization_reference'}
    if (set(grant) != required or grant['schema_version'] != 1 or grant['enabled'] is not True
            or grant['kind'] != 'review_only' or type(grant['repair_cycles']) is not int or grant['repair_cycles'] != 0
            or not isinstance(grant['grant_id'],str)
            or not re.fullmatch('[A-Za-z0-9_-]{1,100}', grant['grant_id'])
            or type(grant['seconds']) is not int or not 120 <= grant['seconds'] <= 3600
            or not isinstance(grant['authorization_reference'], str) or not grant['authorization_reference'].strip()):
        raise ValueError('Explicit bounded operator review-only grant required')
    key = jobs.sha({'parent': grant['work_item'], 'grant_id': grant['grant_id']})
    folder = folder_for(key)
    journal = jobs.private(jobs.ROOT / '.local/review-resume-journal' / (key + '.json'))
    journal.parent.mkdir(parents=True, exist_ok=True)
    with lock(journal.parent / 'allocation.lock'):
        if journal.exists():
            if not (folder / 'state.json').is_file():
                raise ValueError('Recovery state missing; no fresh review allowance')
            if jobs.read(journal)['grant_hash'] != jobs.sha(grant):
                raise ValueError('Existing review grant changed; no renewal')
            return status(key)
        if folder.exists():raise ValueError('Unjournaled recovery state; no allowance adoption')
        parent, old, attempt, target, project_path, cfg, contract, head, digest = parent_inputs(grant['work_item'])
        if grant['candidate_sha'] != head or grant['candidate_digest'] != digest:
            raise ValueError('Grant must name the exact unchanged candidate')
        pointer = parent / 'review-resume.json'
        if pointer.exists():
            previous = status(jobs.read(pointer)['id'])
            prior_review=folder_for(previous['id'])/'delivery/attempt-001'
            if any((prior_review/name).exists() for name in ['review.json','review-format.json']):
                raise ValueError('Existing recovery verdict/decision cannot be replaced')
            if previous['status'] in {'queued', 'running', 'awaiting_human_retest', 'changes_requested', 'decision_required'}:
                raise ValueError('Existing recovery/decision must be preserved; no duplicate active review')
        original = hashes(parent / 'delivery')
        original[str(parent / 'state.json')] = hashlib.sha256((parent / 'state.json').read_bytes()).hexdigest()
        original[str(parent / 'watchdog.json')] = hashlib.sha256((parent / 'watchdog.json').read_bytes()).hexdigest()
        now, mono = time.time(), time.monotonic()
        state = {'schema_version': 1, 'id': key, 'parent': grant['work_item'], 'grant_path': str(grant_path),
                 'grant_hash': jobs.sha(grant), 'controller': manifest(jobs.ROOT)['digest'], 'original_proof': original,
                 'target': str(target), 'source_sha': head, 'candidate_digest': digest, 'status': 'queued',
                 'created_at': now, 'deadline': now + grant['seconds'], 'deadline_monotonic': mono + grant['seconds'],
                 'original_budget': old['budget'], 'repair_cycles': 0, 'merge_authorized': False,
                 'project': str(project_path), 'original_attempt': str(attempt)}
        identity = {k: v for k, v in state.items() if k != 'status'}
        jobs.save(journal, {'identity': identity, 'grant_hash': jobs.sha(grant)}, exclusive=True)
        folder.mkdir(parents=True, exist_ok=False)
        jobs.save(folder / 'state.json', state, exclusive=True)
        jobs.save(parent / 'review-resume.json', {'id': key})
        return state


def load(key):
    folder = folder_for(key); state = jobs.read(folder / 'state.json')
    journal = jobs.read(jobs.private(jobs.ROOT / '.local/review-resume-journal' / (key + '.json')))
    if any(state.get(k) != v for k, v in journal['identity'].items()):
        raise ValueError('Recovery identity/deadline changed')
    if jobs.sha(jobs.read(state['grant_path'])) != state['grant_hash']:
        raise ValueError('Review grant changed')
    if manifest(jobs.ROOT)['digest'] != state['controller']:
        raise ValueError('Recovery controller changed; explicit new review required')
    for name, expected in state['original_proof'].items():
        path = Path(name)
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Original proof changed')
    original_delivery=jobs.location(state['parent'])/'delivery'
    pinned_delivery={k:v for k,v in state['original_proof'].items() if Path(k).is_relative_to(original_delivery)}
    if hashes(original_delivery)!=pinned_delivery:raise ValueError('Original evidence set changed')
    target = Path(state['target'])
    if (git(target, 'status', '--porcelain') or git(target, 'rev-parse', 'HEAD') != state['source_sha']
            or manifest(target)['digest'] != state['candidate_digest']
            or git(target,'branch','--show-current') != jobs.read(state['project'])['delivery']['head']):
        raise ValueError('Recovery candidate changed')
    return folder, state


def status(key):
    folder, state = load(key)
    if state['status'] not in {'queued','running'}:
        outcome=jobs.private(jobs.ROOT/'.local/review-resume-journal'/(key+'.outcome.json'))
        if not outcome.exists() or jobs.read(outcome).get('state_sha256')!=jobs.sha(state):
            raise ValueError('Recovery outcome changed or unsealed; no retest authority')
    for name, expected in {**state.get('execution_proof',{}),**state.get('partial_proof',{}),**state.get('proof',{})}.items():
        path = Path(name)
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Recovered proof changed')
    if state['status']=='awaiting_human_retest':
        completion=jobs.private(jobs.ROOT/'.local/review-resume-journal'/(key+'.supervisor.json'))
        if not completion.exists():
            return {**state,'status':'interrupted','reason':'Parent supervisor confirmation missing; no retest or replay / 상위 감독 확인 없음·재검토/재실행 불가'}
        receipt=jobs.read(completion)
        expected_files={str(folder/'watchdog.json'),*[str(jobs.ROOT/'.local/review-resume-journal'/(key+suffix)) for suffix in ['.worker.json','.dispatch.json','.outcome.json']]}
        if (receipt.get('id')!=key or set(receipt.get('proof',{}))!=expected_files
                or receipt.get('status')!='completed' or receipt.get('execution_returncode')!=0):
            raise ValueError('Recovery supervisor did not confirm clean termination')
        for name,expected in receipt['proof'].items():
            p=Path(name)
            if p.is_symlink() or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
                raise ValueError('Recovery supervisor proof changed')
        import delivery_handoff as h
        report=jobs.read(state['report'])
        if not h.ready(report):raise ValueError('No independently verified recovery report')
        h.validate_report(Path(state['report']),report)
    return state


def remaining(state):
    wall, mono = time.time(), time.monotonic()
    start_mono = state['deadline_monotonic'] - (state['deadline'] - state['created_at'])
    if wall < state['created_at'] or mono < start_mono:
        raise ValueError('Recovery clock moved backwards; no allowance renewal')
    return min(state['deadline'] - wall, state['deadline_monotonic'] - mono)


def checkpoint(folder, state, value, **extra):
    state.update(status=value, **extra)
    if value not in {'queued','running'}:
        if value!='awaiting_human_retest' and (folder/'delivery').exists():
            state['partial_proof']=hashes(folder/'delivery')
        outcome=jobs.private(jobs.ROOT/'.local/review-resume-journal'/(state['id']+'.outcome.json'))
        jobs.save(outcome,{'state_sha256':jobs.sha(state)},exclusive=True)
    jobs.save(folder / 'state.json', state)


def claim_worker(folder, state):
    key=state['id'];journal=jobs.ROOT/'.local/review-resume-journal'
    dispatch=jobs.private(journal/(key+'.dispatch.json'))
    if not dispatch.exists() or jobs.read(dispatch).get('id')!=key:
        raise ValueError('Approved dispatch tombstone required for internal execution')
    watchdog=folder/'watchdog.json'
    end=time.monotonic()+2
    while not watchdog.exists() and time.monotonic()<end:
        if remaining(state)<=0:raise ValueError('Review grant exhausted before supervision')
        time.sleep(.01)
    record=jobs.read(watchdog)
    expected={'pid':os.getpid(),'pgid':os.getpgrp(),'watchdog':os.getppid()}
    if (os.getpid()!=os.getpgrp() or record.get('status')!='running'
            or any(record.get(k)!=v for k,v in expected.items())):
        raise ValueError('Matching live supervisor/worker identity required')
    claim=jobs.private(journal/(key+'.worker.json'))
    jobs.save(claim,{'id':key,**expected,'dispatch_sha256':hashlib.sha256(dispatch.read_bytes()).hexdigest()},exclusive=True)
    state['execution_proof']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [dispatch,claim]}
    jobs.save(folder/'state.json',state)


@shared.route('review-worker', lambda key: key)
def execute(key):
    from workflow_job_stage import target_lock
    _, state = load(key)
    with target_lock(Path(state['target'])):
        _execute(key)


def _execute(key):
    folder, state = load(key)
    shared.check(target=state['target'])
    if state['status'] != 'running':
        raise ValueError('Only one supervised review dispatch is allowed')
    claim_worker(folder,state)
    parent_inputs(state['parent'])
    old = jobs.read(jobs.location(state['parent']) / 'delivery/state.json')
    cfg = jobs.read(state['project']); target = Path(state['target'])
    contract = effective_contract(jobs.read(jobs.control_file(cfg['contract'], 'contracts')))
    child = folder / 'delivery'; child.mkdir()
    attempt = child / 'attempt-001'; attempt.mkdir()
    # Copy immutable prior verification only; interrupted model output is never reused.
    for path in Path(state['original_attempt']).iterdir():
        if path.name.startswith('review') or path.name.startswith('ci-') or path.name.startswith('remote-'):
            continue
        if path.is_dir():shutil.copytree(path, attempt / path.name)
        else:shutil.copy2(path, attempt / path.name)
    d = Delivery.__new__(Delivery)
    d.project_path = Path(state['project']); d.project = cfg; d.root = target
    d.contract_path = jobs.control_file(cfg['contract'], 'contracts'); d.contract = contract; d.codex = 'codex'
    d.dir = child; d.state_file = child / 'state.json'; d.state = copy.deepcopy(old)
    for name in ['last_review', 'last_review_path', 'accepted_digest', 'report', 'handoff']:
        d.state.pop(name, None)
    d.state.update(run_id='review-only-' + key, state_dir=str(child), status='reviewing',
                   attempts=[{'cycle': old['budget']['cycles'], 'folder': str(attempt), 'origin': 'copied-original-verification'}],
                   budget={'started_at': state['created_at'], 'deadline': state['deadline'],
                           'seconds': state['deadline'] - state['created_at'],
                           'cycles': old['budget']['cycles'], 'max_cycles': old['budget']['cycles']},
                   review_recovery={'parent': state['parent'], 'original_budget': state['original_budget'], 'repair_cycles': 0})
    if 'validation' in cfg:
        d.state['mobile_origin'] = {'attempt':state['original_attempt'], 'run_id':old['run_id']}
    d.persist()
    def guard():
        load(key)
        if remaining(state) <= 0:
            raise Halt('budget_exhausted', 'Review-only grant exhausted')
    d.guard = guard; d.budget = Budget(d.state, d.persist, 1, 1)
    d.recorder = Recorder(target, d.state, d.persist, d.budget, attempt, guard)
    d.publisher = Publisher(d.recorder, cfg['delivery'], contract, d.state, d.persist)
    try:
        # Deliberately no run(), implement(), checks_and_browser() or publish().
        feedback = d.review()
        if feedback:
            checkpoint(folder, state, 'changes_requested', review_feedback=feedback); return
        ci = d.publisher.ci(state['source_sha'], cap=min(300, d.budget.remaining(reserve=10)))
        if ci['status'] != 'success':
            checkpoint(folder, state, 'decision_required', reason='Current exact-head CI did not pass'); return
        if (d.publisher.remote_head(cfg['delivery']['head']) != state['source_sha']
                or d.publisher.remote_head(cfg['delivery']['base']) != old['base_sha']):
            raise ValueError('Remote candidate/base moved')
        guard(); d.state['last_ci'] = ci; d.persist()
        report = d.publisher.report('ready_for_merge_approval', 'Review-only recovery; original verification retained; no repair or publication.', ci)
        d.checkpoint('ready_for_merge_approval')
        import delivery_handoff as h
        proof = h.validate_report(Path(d.state['report']), report)
        guard()
        all_proof = hashes(child)
        all_proof.update({str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in proof})
        checkpoint(folder, state, 'awaiting_human_retest', report=d.state['report'], proof=all_proof)
    except (Exception, KeyboardInterrupt) as error:
        checkpoint(folder, state, 'budget_exhausted' if isinstance(error, Halt) and error.status == 'budget_exhausted' else 'decision_required', reason=str(error))


def seal_supervisor(folder, state, code):
    """Called only by the dispatching parent after execute returns, never the worker."""
    key=state['id'];journal=jobs.ROOT/'.local/review-resume-journal'
    files=[folder/'watchdog.json',journal/(key+'.worker.json'),journal/(key+'.dispatch.json'),journal/(key+'.outcome.json')]
    proof={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file() and not p.is_symlink()}
    completed=False
    if len(proof)==len(files):
        watchdog=jobs.read(files[0]);claim=jobs.read(files[1])
        completed=(code==0 and watchdog.get('status')=='finished' and watchdog.get('reason')=='completed'
                   and watchdog.get('returncode')==0 and all(watchdog.get(k)==claim.get(k) for k in ['pid','pgid','watchdog']))
    jobs.save(jobs.private(journal/(key+'.supervisor.json')),
              {'id':key,'status':'completed' if completed else 'failed','execution_returncode':code,'proof':proof},exclusive=True)


@shared.route('recovery', lambda key: key)
def run(key):
    folder = folder_for(key)
    with lock(folder / 'dispatch.lock'):
        folder, state = load(key)
        if state['status'] != 'queued':
            if state['status'] == 'running':
                watchdog = folder/'watchdog.json'
                if watchdog.exists() and jobs.read(watchdog).get('status') == 'running':
                    raise ValueError('Review worker termination unverified; no replay')
                checkpoint(folder,state,'interrupted',reason='Incomplete review dispatch preserved; no replay')
            return status(key)
        dispatch=jobs.private(jobs.ROOT/'.local/review-resume-journal'/(key+'.dispatch.json'))
        if dispatch.exists() or dispatch.with_name(key+'.worker.json').exists():raise ValueError('Review already dispatched; no replay from edited state')
        shared.check(target=state['target'])
        left = remaining(state)
        if left <= 0:
            checkpoint(folder, state, 'budget_exhausted'); return status(key)
        left=shared.timeout(left)
        jobs.save(dispatch,{'id':key,'at':time.time()},exclusive=True)
        checkpoint(folder, state, 'running')
        command = [sys.executable, str(jobs.ROOT / 'tools/review_resume.py'), '--execute', key]
        jobs.save(folder / 'command.json', command, exclusive=True)
        argv = [sys.executable, str(jobs.ROOT / 'tools/node_job.py'), '--command', str(folder / 'command.json'),
                '--job', str(folder / 'watchdog.json'), '--parent', str(os.getpid()), '--cwd', str(jobs.ROOT),
                '--deadline-monotonic', str(state['deadline_monotonic']), '--deadline-wall', str(state['deadline'])]
        code=None
        try:
            code=jobs.execute(argv, jobs.ROOT, folder / 'runner.log', left + 5)
        finally:
            state = jobs.read(folder / 'state.json')
            if state['status'] == 'running':
                checkpoint(folder, state, 'interrupted', reason='Review worker stopped without final proof; no replay')
            seal_supervisor(folder,state,code)
        return status(key)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--execute':raise SystemExit('Internal supervised review worker only')
    if os.getpid()!=os.getpgrp():raise SystemExit('Supervised process-group leader required')
    os.environ['DEV_WORKFLOW_GROUP_BOUNDARY'] = str(os.getpgrp())
    execute(sys.argv[2])
