"""One durable incident identity above existing bounded development engines.

Only operator-owned policies choose engines/contracts. Request text is data.
No scheduler, automatic approval, merge, budget renewal or target imports.
"""
import shared_dispatch as shared
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from development_loop import execute, lock
from delivery_evidence import manifest, git
from review_intake import strict_read as read, durable as save, canonical, control_file

ROOT = Path(__file__).resolve().parents[1]
ENGINES = {'delivery', 'quality_delivery', 'answer', 'node'}
ALLOCATION_FIELDS = ('id','policy','route','engine','request_sha256','authority','target','baseline_head',
                     'baseline_branch','baseline_digest','created_at','created_monotonic','deadline',
                     'deadline_monotonic','boot_reference','max_cycles')
FINAL = {'awaiting_human_retest', 'awaiting_owner_review', 'decision_required',
         'budget_exhausted', 'needs_context', 'no_repair_needed', 'interrupted','stopped'}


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
    if 'require_review_guide' in selected and type(selected['require_review_guide']) is not bool:raise ValueError('Boolean review guide policy required')
    files = [path];engine = selected['engine']
    if 'integration' in selected and engine != 'delivery':
        raise ValueError('Integration requires a separate delivery Work Item')
    if engine in {'delivery', 'quality_delivery'}:
        project_path = control_file(selected['project'], 'projects');project = read(project_path)
        if project.get('console_scope')!=selected.get('console_scope'):
            raise ValueError('Project and route must bind the same console scope')
        contract_path = control_file(project['contract'], 'contracts');contract = read(contract_path)
        if 'integration' in selected or 'integration_sha256' in project:
            import integration_item
            if 'integration' not in selected:
                raise ValueError('Integration project requires its approved route')
            integration_item.validate(selected, project, contract)
        from contract_limits import validate_contract_limits
        validate_contract_limits(contract, selected['total_seconds'], selected['max_cycles'])
        if project.get('schema_version') != 2 or project.get('parent_budget') or project['delivery']['mode'] != 'branch_report':
            raise ValueError('Fresh W1 branch/report project required')
        target = (ROOT / project['root']).resolve();files += [project_path, contract_path]
        files += [Path(p).resolve(strict=True) for p in project.get('protected_files', [])]
        if project.get('human_review_guide'):
            import human_review
            guide=control_file(project['human_review_guide'],'projects');human_review.validate(read(guide));files.append(guide)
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


def allocation_path(key):
    location(key)  # Validate identity before constructing the separate journal path.
    return private(ROOT/'.local/work-item-journal'/(key+'.json'))


def allocation_identity(state):
    identity={k:state[k] for k in ALLOCATION_FIELDS}
    if 'recovery_version' in state:identity['recovery_version']=state['recovery_version']
    if 'shared_dispatch' in state:identity['shared_dispatch']=state['shared_dispatch']
    if state.get('cancellation') is not None:identity['cancellation']=state['cancellation']
    return identity

def check_allocation(state):
    path=allocation_path(state['id'])
    if not path.exists():raise ValueError('Allocation journal missing; explicit operator reconciliation required, no adoption')
    record=read(path)
    if record.get('schema_version')!=1 or record.get('identity')!=allocation_identity(state):
        raise ValueError('Original allocation identity/deadline changed; no renewal')
    return path


def require_resident_process(scope):
    claim=scope['value']['claim']
    receipt=read(scope['folder']/(claim+'.process.json'))
    if (receipt.get('pid'),receipt.get('claim'),receipt.get('operation'))!=(os.getpid(),claim,'run'):
        raise ValueError('Only the admitted console process may dispatch this work item')


def submit(policy, request, *, deadline=None):
    if not isinstance(request,dict) or set(request) != {'incidentId','route','summary','payload'}:raise ValueError('Incident, route, summary and payload only')
    if not isinstance(request['incidentId'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,100}', request['incidentId']):raise ValueError('Stable incident ID required')
    if not isinstance(request['summary'],str) or not 1 <= len(request['summary'].strip()) <= 8000 or not isinstance(request['payload'],dict):raise ValueError('Bounded summary and object payload required')
    path,route,target,authority = configuration(policy, request['route'])
    import work_cancellation as cancel
    scope=cancel.scope()
    if 'console_scope' in route:
        if not scope or route['console_scope']!={'path':str(scope['path']),'hash':scope['hash']}:
            raise ValueError('Original console approval scope required')
        cancel.check()
        if 'resident_approval' in scope['value']:
            require_resident_process(scope)
            from console_resident import verify_allocation
            verify_allocation(scope,sha({'policy':str(path),'incident':request['incidentId']}))
    allowed=route.get('allowed_incident_ids')
    if allowed is not None:
        if not isinstance(allowed,list) or not allowed or any(not isinstance(v,str) or not re.fullmatch('[A-Za-z0-9_-]{1,100}',v) for v in allowed):raise ValueError('Explicit incident allowlist required')
        if request['incidentId'] not in allowed:raise ValueError('Incident is not approved by this fixed grant')
    key = sha({'policy':str(path),'incident':request['incidentId']});folder = location(key)
    dispatch_pin=shared.intake(key,request,target,route['max_cycles'],route=route,authority=authority)
    folder.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    allocation=allocation_path(key);allocation.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with lock(allocation.parent/'intake.lock'):
        if allocation.exists():
            if not (folder/'state.json').is_file():raise ValueError('Allocated work-item state missing; no new allowance')
            state = read(folder/'state.json')
            check_allocation(state)
            if state['request_sha256'] != sha(request) or state['authority'] != authority:raise ValueError('Existing incident changed; no duplicate or new allowance')
            return status(key)
        if folder.exists():raise ValueError('Unjournaled/partial state exists; operator reconciliation required')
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
        if scope:
            goal=scope['value']['goal_id'];expected_policy=(ROOT/'projects/.local'/('console-'+goal+'-policy.json')).resolve()
            if scope['value']['operation']!='run' or path!=expected_policy or request['incidentId']!='console-'+goal:raise ValueError('Cancellation scope does not own this allocation')
            if 'console_scope' in route:
                cancel.check()
                wall,monotonic=scope['value']['console_deadlines']
                state['deadline']=min(state['deadline'],wall)
                state['deadline_monotonic']=min(state['deadline_monotonic'],monotonic)
                if state['deadline']<=time.time() or state['deadline_monotonic']<=time.monotonic():
                    raise TimeoutError('Original console approval expired')
            state['cancellation']={'path':str(scope['path']),'hash':scope['hash']}
        if dispatch_pin:
            state['shared_dispatch']=dispatch_pin
            if state['engine'] in ('delivery', 'quality_delivery'):
                state['recovery_version']=1
        save(allocation,{'schema_version':1,'identity':allocation_identity(state),'provenance':{'kind':'original_allocation'}},exclusive=True)
        folder.mkdir(mode=0o700)
        if 'recovery_version' in state:
            import shared_recovery
            shared_recovery.archive(folder,state)
        save(folder/'request.json',request,exclusive=True);save(folder/'state.json',state,exclusive=True)
        return state


def load(key, *, allow_controller_change=False):
    folder=location(key);state=read(folder/'state.json');request=read(folder/'request.json')
    if state['id']!=key or sha(request)!=state['request_sha256']:raise ValueError('Original request evidence changed')
    check_allocation(state)
    _,route,target,authority=configuration(state['policy'],state['route'])
    changed=authority['controller']!=state['authority']['controller']
    if authority['files']!=state['authority']['files'] or (changed and not allow_controller_change) or str(target)!=state['target']:raise ValueError('Approved authority changed; evidence requires revalidation')
    return folder,state,request,route,target


def checkpoint(folder,state,status,**values):
    state.update(status=status,**values);state['history'].append({'status':status,'at':time.time()});save(folder/'state.json',state)


def remaining(state):
    import bounded_clock
    watermark=private(ROOT/'.local/work-item-clocks'/(state['id']+'.json')) if state.get('id') else None
    return bounded_clock.remaining(state['created_at'],state['created_monotonic'],state['deadline'],state['deadline_monotonic'],watermark)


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
    folder,state,request,route,target=load(key,allow_controller_change=True)
    for name,expected in state.get('proof',{}).items():
        p=Path(name)
        if p.is_symlink():raise ValueError('Symlink proof refused')
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('Candidate evidence changed; no retest authorization')
    if state['status'] in {'awaiting_human_retest','awaiting_owner_review'} and manifest(target)['digest']!=state.get('candidate_digest'):
        raise ValueError('Candidate source changed; revalidation required')
    if state['status']=='awaiting_human_retest' and (not state.get('source_sha') or git(target,'rev-parse','HEAD')!=state['source_sha']):raise ValueError('Candidate commit changed; revalidation required')
    current=manifest(ROOT)['digest']
    changed=current!=state['authority']['controller']
    certificate=folder/'controller-revalidation.json'
    attestation=read(certificate) if certificate.exists() else {}
    validated=(attestation.get('binding')==revalidation_binding(folder,state,current))
    result=dict(state);result['summary']=request['summary'];result['controllerRevalidationRequired']=changed and not validated
    result['canRetest']=state['status']=='awaiting_human_retest' and (not changed or validated)
    if changed and not validated:
        warning=('Controller changed; explicit read-only proof revalidation required. No worker or budget restart. / 실행기 변경·근거 재확인 필요·작업/한도 재시작 없음'
                 if state['status']=='awaiting_human_retest' else 'Controller changed; preserved incomplete history cannot restart from notes. / 실행기 변경·미완료 이력 보존·메모로 재시작 불가')
        result['reason']=((state.get('reason') or '')+' '+warning).strip()
    if validated:result['controller_revalidation']=attestation
    note=folder/'retest.json'
    if note.exists():
        result['retest']=read(note)
        if result['retest'].get('review_guide_digest') and state.get('report'):
            import human_review
            guide=human_review.resolve(key,read(private(state['report'])))
            if guide.get('digest')!=result['retest']['review_guide_digest'] or guide['status']!='current':result['retest']=dict(result['retest'],guide_stale=True)
    # Live engine phase is informational, never acceptance or dispatch authority.
    engine=folder/'delivery/state.json'
    if state['status'] in {'running','quality_improving','delivering'} and engine.exists():result['engine_phase']=read(engine).get('status')
    recovery_pointer=folder/'review-resume.json'
    if recovery_pointer.exists():
        import review_resume
        review_resume.require_parent(state, route)
        pointer = read(private(recovery_pointer))
        recovered = review_resume.status(pointer['id'])
        if (recovered['id'] != pointer['id'] or recovered['parent'] != key
                or recovered['target'] != state['target']
                or recovered['project'] != str(control_file(route['project'], 'projects'))):
            raise ValueError('Foreign recovery pointer')
        result['original_status']=state['status'];result['review_recovery']=recovered
        result['status']=recovered['status'] if recovered['status'] not in {'queued','running'} else 'review_resuming'
        result['canRetest']=recovered['status']=='awaiting_human_retest'
        result['reason']=recovered.get('reason','Review-only recovery; original history preserved / 검토만 재개·기존 이력 보존')
        if result['canRetest']:
            result.update(report=recovered['report'],source_sha=recovered['source_sha'],
                          candidate_digest=recovered['candidate_digest'],controllerRevalidationRequired=False)
    if 'integration' in route:
        from integration_item import lineage, check_decisions
        expected = lineage(route['integration'], result.get('source_sha'))
        if result['canRetest']:
            report = read(private(result['report']))
            if (state.get('integration') != expected or report['identity'].get('integration') != expected
                    or report['source_sha'] != result['source_sha'] or str(private(result['report'])) not in state['proof']):
                raise ValueError('Combined delivery lineage changed')
            try:
                check_decisions(route['integration'])
            except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError):
                result.update(canRetest=False, reason='Integration source or decision stale / 통합 원본 또는 결정 재확인 필요')
        result['integration'] = lineage(route['integration'], state.get('integration', {}).get('combined'))
    if 'recovery_version' in state:
        import shared_recovery
        recovery = shared_recovery.inspect(folder, state)
        result['reconciliation'] = recovery
        if state['status'] == 'awaiting_human_retest' and recovery['phase'] != 'receipt_verified':
            result.update(canRetest=False, reason='Managed receipt unverified / 관리 실행 영수증 확인 필요')
    return result


def revalidation_binding(folder,state,current):
    return {'controller':current,'original_authority':sha(state['authority']),
            'state_sha256':hashlib.sha256((folder/'state.json').read_bytes()).hexdigest(),
            'allocation_sha256':hashlib.sha256(check_allocation(state).read_bytes()).hexdigest(),
            'proof_sha256':sha(state.get('proof',{})),'source_sha':state.get('source_sha'),
            'request_sha256':state['request_sha256'],'candidate_digest':state.get('candidate_digest')}


def revalidate(key,reference):
    """Operator-only read-only candidate recertification. No engine/allowance changes."""
    if not isinstance(reference,str) or not 1<=len(reference.strip())<=8000:raise ValueError('Actual operator verification reference required')
    folder=location(key)
    with lock(folder/'note.lock'):
        folder,state,_,route,target=load(key,allow_controller_change=True)
        if 'integration' in route:
            import integration_item
            integration_item.check_decisions(route['integration'])
        if state['status']!='awaiting_human_retest' or not state.get('report'):raise ValueError('Only completed code-delivery proof can be revalidated; no execution recovery')
        current=manifest(ROOT)['digest'];observed=status(key)  # Rechecks every pinned artifact, content and commit.
        import delivery_handoff as h
        report_path=private(state['report']);report=read(report_path)
        if not h.ready(report) or report.get('source_sha')!=state['source_sha'] or report.get('reviewed_digest')!=state['candidate_digest']:
            raise ValueError('Candidate report binding differs')
        required=[report_path,*h.validate_report(report_path,report)]
        if state.get('handoff_id'):
            packet_path=private(ROOT/'.local/handoffs'/(state['handoff_id']+'.json'));packet=h.verify(packet_path)
            if packet.get('historical_only'):raise ValueError('Historical comparison cannot become a current candidate')
            required += [packet_path,*map(Path,packet['artifacts'])]
        if any(str(p.resolve()) not in state['proof'] for p in required):raise ValueError('Required raw proof is not in the original recorded file set')
        binding=revalidation_binding(folder,state,current)
        if observed.get('controller_revalidation',{}).get('binding')==binding:return observed['controller_revalidation']
        if manifest(ROOT)['digest']!=current or manifest(target)['digest']!=state['candidate_digest'] or git(target,'rev-parse','HEAD')!=state['source_sha']:
            raise ValueError('Inputs moved during proof revalidation')
        # Repeat raw-proof validation after the review window before writing a receipt.
        status(key)
        if revalidation_binding(folder,state,current)!=binding:raise ValueError('Original state/proof changed during revalidation')
        receipt={'schema_version':1,'work_item':key,'binding':binding,'reference':reference.strip(),
                 'at':time.time(),'execution_authorized':False,'merge_authorized':False,
                 'meaning':'Existing captured proof rechecked; no live model/data replay or semantic approval'}
        history=folder/'revalidations';history.mkdir(exist_ok=True)
        save(history/(sha(receipt)+'.json'),receipt,exclusive=True);save(folder/'controller-revalidation.json',receipt)
        return receipt


def retest(key,decision,reason,expected_binding=None):
    if decision not in {'pass','changes_requested','hold'} or not isinstance(reason,str) or not 1<=len(reason.strip())<=8000:raise ValueError('Explicit test decision and reason required')
    folder=location(key)
    with lock(folder/'note.lock'):
        state=status(key)
        if not state['canRetest']:raise ValueError('No verified current candidate to retest')
        if expected_binding is not None:
            from review_presentation import binding
            if expected_binding != binding(read(private(state['report']))):raise ValueError('Reviewed revision changed; reload before saving')
        guide_digest=None
        if decision=='pass':
            _,_,_,route,_=load(key,allow_controller_change=True)
            if 'integration' in route:
                import integration_item
                integration_item.verify_current(state,route['integration'],read(control_file(route['project'],'projects')))
            if route.get('require_review_guide'):
                import human_review
                guide=human_review.resolve(key,read(private(state['report'])))
                if guide['status']!='current':raise ValueError('Current task-specific human guide required before pass')
                guide_digest=guide['digest']
        note={'work_item':key,'decision':decision,'reason':reason.strip(),'candidate_digest':state['candidate_digest'],
              'review_guide_digest':guide_digest,'source_sha':state.get('source_sha'),'controller_digest':manifest(ROOT)['digest'],'at':time.time(),'merge_authorized':False}
        history=folder/'notes';history.mkdir(exist_ok=True);save(history/(str(time.time_ns())+'.json'),note,exclusive=True);save(folder/'retest.json',note)
        return note


def run(key):
    folder=location(key);recorded=read(folder/'state.json');check_allocation(recorded)
    if 'shared_dispatch' in recorded and not shared.managed():
        raise ValueError('Work item dispatch binding missing or changed')
    if shared.managed() and (recorded['status'] in FINAL or recorded['status']=='stopping'):
        return status(key)
    if 'recovery_version' in recorded:
        import shared_recovery
        folder,recorded,_,_,_=load(key)
        shared_recovery.original(folder,recorded)
        if recorded['status'] != 'queued' or (folder/'admitting.json').exists():
            raise ValueError('Managed dispatch interrupted, no replay')
        remaining(recorded)
    return _dispatch(key,recorded)


def _before_charge(seal, key, recorded):
    if recorded.get('shared_dispatch') != seal:
        raise ValueError('Original managed ticket required')
    if 'recovery_version' in recorded:
        # Exclusive before the charge. Even a lost acknowledgement cannot
        # turn this direct entry into another attempt.
        import shared_recovery
        folder = location(key)
        shared_recovery.deadline(recorded)
        if (read(folder/'state.json') != recorded or sha(read(folder/'request.json')) != recorded['request_sha256']):
            raise ValueError('Work Item changed before reservation')
        check_allocation(recorded)
        shared_recovery.original(folder,recorded)
        save(folder/'admitting.json', {'work':key,'seal':seal}, exclusive=True)
        shared_recovery.deadline(recorded)


@shared.route('work', lambda key,recorded: [key,recorded['request_sha256']], before_charge=_before_charge)
def _dispatch(key,recorded):
    folder=location(key)
    shared.work_item(recorded)
    binding=recorded.get('cancellation')
    if not binding:return _run(key)
    import work_cancellation as cancel
    inherited=os.environ.get(cancel.ENV)
    with cancel.bound(binding['path'],binding['hash']):
        scope=cancel.scope()
        if 'resident_approval' in scope['value']:
            if not inherited or json.loads(inherited)!=binding:
                raise ValueError('Only the admitted console process may dispatch this work item')
            require_resident_process(scope)
        try:return _run(key)
        except cancel.Cancelled:
            with lock(folder/'dispatch.lock'):
                current=read(folder/'state.json')
                if current['status'] not in FINAL and current['status']!='stopping':checkpoint(folder,current,'stopping',reason='Durable goal stop prevents dispatch')
            raise

def _run(key):
    folder=location(key)
    with lock(folder/'dispatch.lock'):
        recorded=read(folder/'state.json')
        if recorded.get('status') in FINAL or recorded.get('status')=='stopping':return status(key)
        folder,state,request,route,target=load(key)
        shared.work_item(state)
        if state['status']!='queued':
            if state['status'] not in FINAL:
                job=folder/'watchdog.json'
                if job.exists() and read(job).get('status')=='running':raise ValueError('Worker termination unverified; no replay')
                checkpoint(folder,state,'interrupted',reason='Interrupted dispatch preserved; operator reconciliation required, no replay')
            return status(key)
        try:
            import work_cancellation as cancel
            cancel.check()
            left=remaining(state)
            if git(target,'rev-parse','HEAD')!=state['baseline_head'] or git(target,'branch','--show-current')!=state['baseline_branch'] or manifest(target)['digest']!=state['baseline_digest']:
                raise ValueError('Queued baseline moved; revalidation required')
            left=shared.timeout(left)
            checkpoint(folder,state,'dispatched')
            command=[sys.executable,str(ROOT/'tools/workflow_job_stage.py'),'--id',key]
            save(folder/'command.json',command,exclusive=True)
            argv=[sys.executable,str(ROOT/'tools/node_job.py'),'--command',str(folder/'command.json'),
                  '--job',str(folder/'watchdog.json'),'--parent',str(os.getpid()),'--deadline-monotonic',str(time.monotonic()+left),'--deadline-wall',str(state['deadline']),'--cwd',str(ROOT)]
            code=execute(argv,ROOT,folder/'runner.log',left+5)
            cancel.check()
            folder,state,_,route,_=load(key)
            if code or state['status'] not in FINAL:checkpoint(folder,state,'budget_exhausted' if time.time()>=state['deadline'] else 'decision_required',reason='Engine failed/interrupted; inspect preserved runner/watchdog evidence')
            elif 'recovery_version' in state and state['status']=='awaiting_human_retest':
                import shared_recovery
                shared_recovery.finish(folder,state)
                from workflow_job_stage import attach_review_material
                attach_review_material(state,read(control_file(route['project'],'projects')))
        except __import__('work_cancellation').Cancelled:
            state=read(folder/'state.json');checkpoint(folder,state,'stopping',reason='Goal stop requested; termination confirmation pending');raise
        except (Exception,KeyboardInterrupt) as error:
            state=read(folder/'state.json');checkpoint(folder,state,'budget_exhausted' if isinstance(error,TimeoutError) or time.time()>=state['deadline'] else 'decision_required',reason=str(error))
        return status(key)


def finalize_stop(key,scope_hash,scope_path):
    """Read-only-terminated Console allocation only. No allowance or proof renewal."""
    import work_cancellation as cancel
    scope=cancel.scope(scope_path,scope_hash);proof=read(scope['folder']/(scope['value']['claim']+'.stop-complete.json'))
    expected=sha({'policy':str((ROOT/'projects/.local'/('console-'+scope['value']['goal_id']+'-policy.json')).resolve()),'incident':'console-'+scope['value']['goal_id']})
    if key!=expected or proof.get('kind')!='quiescent' or proof.get('scope_hash')!=scope_hash:raise ValueError('Verified goal termination proof required')
    cancel.verify(scope,proof['root_pid'])
    folder=location(key)
    with lock(folder/'dispatch.lock'):
        state=read(folder/'state.json');check_allocation(state)
        if sha(read(folder/'request.json'))!=state['request_sha256']:raise ValueError('Original request changed')
        if state.get('cancellation')!={'path':str(scope['path']),'hash':scope_hash}:raise ValueError('Allocation stop binding differs')
        if state.get('stop_scope') and state['stop_scope']!=scope_hash:raise ValueError('Different stop scope')
        if state['status']!='stopped':checkpoint(folder,state,'stopped',stop_scope=scope_hash,reason='Owner stopped the goal; existing evidence/publication preserved; new contract required')
        return {k:state.get(k) for k in ['status','source_sha','report','engine_state','deadline']}

def cli():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('submit');a.add_argument('--policy',required=True);a.add_argument('--request',required=True)
    for name in ['run','status']:
        a=s.add_parser(name);a.add_argument('--id',required=True)
    a=s.add_parser('revalidate');a.add_argument('--id',required=True);a.add_argument('--reference',required=True)
    a=s.add_parser('prepare-review');a.add_argument('--grant',required=True)
    a=s.add_parser('resume-review');a.add_argument('--recovery-id',required=True)
    a=s.add_parser('retest');a.add_argument('--id',required=True);a.add_argument('--decision',required=True);a.add_argument('--reason',required=True)
    a=p.parse_args()
    if a.action in {'prepare-review','resume-review'}:
        import review_resume
        value=review_resume.allocate(a.grant) if a.action=='prepare-review' else review_resume.run(a.recovery_id)
        print(json.dumps(value,ensure_ascii=False,indent=2));return
    value=submit(a.policy,read(a.request)) if a.action=='submit' else revalidate(a.id,a.reference) if a.action=='revalidate' else retest(a.id,a.decision,a.reason) if a.action=='retest' else run(a.id) if a.action=='run' else status(a.id)
    print(json.dumps(value,ensure_ascii=False,indent=2))

if __name__=='__main__':cli()
