"""One durable incident identity above existing bounded development engines.

Only operator-owned policies choose engines/contracts. Request text is data.
No scheduler, automatic approval, merge, budget renewal or target imports.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

from development_loop import execute, lock
from delivery_evidence import manifest, git
from review_intake import strict_read as read, durable as save, canonical, control_file

ROOT = Path(__file__).resolve().parents[1]
ENGINES = {'delivery', 'quality_delivery', 'answer', 'node'}
FINAL = {'awaiting_human_retest', 'awaiting_owner_review', 'decision_required',
         'budget_exhausted', 'needs_context', 'no_repair_needed', 'interrupted'}


def sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def private(path):
    path = Path(path)
    if path.is_symlink():raise ValueError('Symlink job evidence refused')
    path = path.resolve()
    if not path.is_relative_to(ROOT / '.local'):raise ValueError('Private controller evidence required')
    return path


def configuration(path, route):
    path = control_file(str(path), 'projects');cfg = read(path)
    if cfg.get('schema_version') != 1 or cfg.get('enabled') is not True or not cfg.get('authorization_reference'):
        raise ValueError('Enabled operator policy and actual owner authorization required')
    selected = cfg.get('routes', {}).get(route)
    if not isinstance(selected, dict) or selected.get('engine') not in ENGINES:
        raise ValueError('No approved route; contract/scope decision required')
    for key, cap in [('total_seconds', 3600), ('max_cycles', 5)]:
        if type(selected.get(key)) is not int or not 1 <= selected[key] <= cap:raise ValueError('Bounded route limits required')
    files = [path];engine = selected['engine']
    if engine in {'delivery', 'quality_delivery'}:
        project_path = control_file(selected['project'], 'projects');project = read(project_path)
        contract_path = control_file(project['contract'], 'contracts');contract = read(contract_path)
        from contract_limits import validate_contract_limits
        validate_contract_limits(contract, selected['total_seconds'], selected['max_cycles'])
        if project.get('schema_version') != 2 or project.get('parent_budget') or project['delivery']['mode'] != 'branch_report':
            raise ValueError('Fresh W1 branch/report project required')
        target = (ROOT / project['root']).resolve();files += [project_path, contract_path]
        files += [Path(p).resolve(strict=True) for p in project.get('protected_files', [])]
        if engine == 'quality_delivery':
            import quality_improvement as q
            qp = control_file(selected['quality_policy'], 'projects');qc,qt,_,protected = q.policy(qp)
            if qt != target or qc['branch'] != project['delivery']['head'] or set(qc['allowed_paths']) != set(contract['allowed_paths']):
                raise ValueError('Quality and delivery must bind identical target/branch/allowed paths')
            if qc['total_seconds'] != selected['total_seconds'] or qc['max_cycles'] != selected['max_cycles']:
                raise ValueError('Quality and delivery must share one allowance')
            files += [Path(p) for p in protected]
    elif engine == 'answer':
        import review_intake as ri
        _,project,_,trusted,_ = ri.policy_inputs(selected['answer_policy'])
        target = (ROOT / project['root']).resolve();files += trusted
        ac = read(trusted[0])
        if (ac['total_seconds'], ac['max_cycles']) != (selected['total_seconds'], selected['max_cycles']):
            raise ValueError('Answer route must preserve its approved allowance')
    else:
        from node_repair_service import NodeRepairs
        node = NodeRepairs(control_file(selected['node_policy'], 'projects'))
        target = node.target;files += [Path(p) for p in node.authority]
        if node.seconds > selected['total_seconds']:raise ValueError('Node route must fit the shared deadline')
    if target == ROOT or ROOT in target.parents or target in ROOT.parents:raise ValueError('Disjoint target required')
    authority = {'controller': manifest(ROOT)['digest'], 'files': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    return path, selected, target, authority


def location(key):
    if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Invalid work item ID')
    return private(ROOT / '.local/work-items' / key)


def submit(policy, request, *, deadline=None):
    if not isinstance(request,dict) or set(request) != {'incidentId','route','summary','payload'}:raise ValueError('Incident, route, summary and payload only')
    if not isinstance(request['incidentId'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,100}', request['incidentId']):raise ValueError('Stable incident ID required')
    if not isinstance(request['summary'],str) or not 1 <= len(request['summary'].strip()) <= 8000 or not isinstance(request['payload'],dict):raise ValueError('Bounded summary and object payload required')
    path,route,target,authority = configuration(policy, request['route'])
    key = sha({'policy':str(path),'incident':request['incidentId']});folder = location(key)
    folder.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with lock(folder.parent/'intake.lock'):
        if folder.exists():
            state = read(folder/'state.json')
            if state['request_sha256'] != sha(request) or state['authority'] != authority:raise ValueError('Existing incident changed; no duplicate or new allowance')
            return status(key)
        if git(target,'status','--porcelain'):raise ValueError('Clean reusable candidate checkout required')
        now,mono = time.time(),time.monotonic()
        allowance=min(route['total_seconds'],deadline-now) if deadline is not None else route['total_seconds']
        if allowance<=0:raise TimeoutError('Original intake deadline exhausted')
        state = {'schema_version':1,'id':key,'policy':str(path),'route':request['route'],'engine':route['engine'],
                 'request_sha256':sha(request),'authority':authority,'target':str(target),
                 'baseline_head':git(target,'rev-parse','HEAD'),'baseline_branch':git(target,'branch','--show-current'),
                 'baseline_digest':manifest(target)['digest'],'created_at':now,'created_monotonic':mono,
                 'deadline':now+allowance,'deadline_monotonic':mono+allowance,
                 'boot_reference':now-mono,'max_cycles':route['max_cycles'],'status':'queued','history':[],
                 'merge_authorized':False,'production_apply_authorized':False}
        folder.mkdir(mode=0o700);save(folder/'request.json',request,exclusive=True);save(folder/'state.json',state,exclusive=True)
        return state


def load(key):
    folder=location(key);state=read(folder/'state.json');request=read(folder/'request.json')
    if state['id']!=key or sha(request)!=state['request_sha256']:raise ValueError('Original request evidence changed')
    _,route,target,authority=configuration(state['policy'],state['route'])
    if authority!=state['authority'] or str(target)!=state['target']:raise ValueError('Approved authority changed; evidence requires revalidation')
    return folder,state,request,route,target


def checkpoint(folder,state,status,**values):
    state.update(status=status,**values);state['history'].append({'status':status,'at':time.time()});save(folder/'state.json',state)


def remaining(state):
    now,mono=time.time(),time.monotonic()
    if now<state['created_at'] or mono<state['created_monotonic'] or abs(now-mono-state['boot_reference'])>1:raise ValueError('Clock/system changed; allowance not renewed')
    left=min(state['deadline']-now,state['deadline_monotonic']-mono)
    if left<=0:raise TimeoutError('Cumulative work item deadline exhausted')
    return left


def evidence(folder,state,files):
    result=dict(state.get('proof',{}))
    for f in files:
        p=Path(f)
        if p.is_symlink():raise ValueError('Symlink proof refused')
        p=p.resolve()
        if not p.is_relative_to(ROOT) and str(p) not in state['authority']['files']:raise ValueError('Unapproved external proof')
        if not p.is_file():raise ValueError('Missing candidate proof')
        result[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
    state['proof']=result
    state['candidate_digest']=manifest(Path(state['target']))['digest']
    save(folder/'state.json',state)


def status(key):
    folder,state,request,route,target=load(key)
    for name,expected in state.get('proof',{}).items():
        p=Path(name)
        if p.is_symlink():raise ValueError('Symlink proof refused')
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('Candidate evidence changed; no retest authorization')
    if state['status'] in {'awaiting_human_retest','awaiting_owner_review'} and manifest(target)['digest']!=state.get('candidate_digest'):
        raise ValueError('Candidate source changed; revalidation required')
    if state['status']=='awaiting_human_retest' and (not state.get('source_sha') or git(target,'rev-parse','HEAD')!=state['source_sha']):raise ValueError('Candidate commit changed; revalidation required')
    result=dict(state);result['summary']=request['summary'];result['canRetest']=state['status']=='awaiting_human_retest'
    note=folder/'retest.json'
    if note.exists():result['retest']=read(note)
    # Live engine phase is informational, never acceptance or dispatch authority.
    engine=folder/'delivery/state.json'
    if state['status'] in {'running','quality_improving','delivering'} and engine.exists():result['engine_phase']=read(engine).get('status')
    return result


def retest(key,decision,reason):
    if decision not in {'pass','changes_requested','hold'} or not isinstance(reason,str) or not 1<=len(reason.strip())<=8000:raise ValueError('Explicit test decision and reason required')
    folder=location(key)
    with lock(folder/'note.lock'):
        state=status(key)
        if not state['canRetest']:raise ValueError('No verified current candidate to retest')
        note={'work_item':key,'decision':decision,'reason':reason.strip(),'candidate_digest':state['candidate_digest'],
              'source_sha':state.get('source_sha'),'at':time.time(),'merge_authorized':False}
        history=folder/'notes';history.mkdir(exist_ok=True);save(history/(str(time.time_ns())+'.json'),note,exclusive=True);save(folder/'retest.json',note)
        return note


def run(key):
    folder=location(key)
    with lock(folder/'dispatch.lock'):
        folder,state,request,route,target=load(key)
        if state['status']!='queued':
            if state['status'] not in FINAL:
                job=folder/'watchdog.json'
                if job.exists() and read(job).get('status')=='running':raise ValueError('Worker termination unverified; no replay')
                checkpoint(folder,state,'interrupted',reason='Interrupted dispatch preserved; operator reconciliation required, no replay')
            return status(key)
        try:
            left=remaining(state)
            if git(target,'rev-parse','HEAD')!=state['baseline_head'] or git(target,'branch','--show-current')!=state['baseline_branch'] or manifest(target)['digest']!=state['baseline_digest']:
                raise ValueError('Queued baseline moved; revalidation required')
            checkpoint(folder,state,'dispatched')
            command=[sys.executable,str(ROOT/'tools/workflow_job_stage.py'),'--id',key]
            save(folder/'command.json',command,exclusive=True)
            argv=[sys.executable,str(ROOT/'tools/node_job.py'),'--command',str(folder/'command.json'),
                  '--job',str(folder/'watchdog.json'),'--parent',str(os.getpid()),'--deadline-monotonic',str(time.monotonic()+left),'--cwd',str(ROOT)]
            code=execute(argv,ROOT,folder/'runner.log',left+5)
            folder,state,_,_,_=load(key)
            if code or state['status'] not in FINAL:checkpoint(folder,state,'budget_exhausted' if time.time()>=state['deadline'] else 'decision_required',reason='Engine failed/interrupted; inspect preserved runner/watchdog evidence')
        except (Exception,KeyboardInterrupt) as error:
            state=read(folder/'state.json');checkpoint(folder,state,'budget_exhausted' if isinstance(error,TimeoutError) or time.time()>=state['deadline'] else 'decision_required',reason=str(error))
        return status(key)


def cli():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('submit');a.add_argument('--policy',required=True);a.add_argument('--request',required=True)
    for name in ['run','status']:
        a=s.add_parser(name);a.add_argument('--id',required=True)
    a=s.add_parser('retest');a.add_argument('--id',required=True);a.add_argument('--decision',required=True);a.add_argument('--reason',required=True)
    a=p.parse_args()
    value=submit(a.policy,read(a.request)) if a.action=='submit' else retest(a.id,a.decision,a.reason) if a.action=='retest' else run(a.id) if a.action=='run' else status(a.id)
    print(json.dumps(value,ensure_ascii=False,indent=2))

if __name__=='__main__':cli()
