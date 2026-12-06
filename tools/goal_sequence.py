"""Explicit owner-approved goal sequence over durable work items; never invent goals."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import time

import workflow_jobs as jobs
from development_loop import lock
from delivery_evidence import git, manifest
from review_intake import control_file, durable as save, strict_read as read
from resident_runner import notify

ROOT=Path(__file__).resolve().parents[1]


def model(path):
    path=control_file(str(path),'projects');cfg=read(path)
    if cfg.get('schema_version')!=1 or cfg.get('enabled') is not True or not re.fullmatch('[A-Za-z0-9_-]{1,80}',cfg.get('id','')):
        raise ValueError('Enabled explicit goal sequence required')
    tasks=cfg.get('tasks');seconds=cfg.get('total_seconds');cycles=cfg.get('max_reserved_cycles')
    if not isinstance(tasks,list) or not 1<=len(tasks)<=20 or type(seconds) is not int or not 1<=seconds<=3600 or type(cycles) is not int or not 1<=cycles<=100:
        raise ValueError('Bounded sequence limits required')
    inputs={str(path):jobs.sha(cfg)};names=set();incidents=set();reserved_seconds=reserved_cycles=0;resolved=[]
    for task in tasks:
        name=task.get('id','')
        if not re.fullmatch('[A-Za-z0-9_-]{1,80}',name) or name in names or task.get('advance_on','human_pass') not in {'human_pass','verified_delivery'}:
            raise ValueError('Unique task IDs and explicit advancement gates required')
        names.add(name);policy,route,target,authority=jobs.configuration(task['policy'],task['request']['route'])
        request=task['request']
        if set(request)!={'incidentId','route','summary','payload'} or not re.fullmatch('[A-Za-z0-9_-]{1,100}',request['incidentId']) or not isinstance(request['payload'],dict) or not isinstance(request['summary'],str) or not 1<=len(request['summary'].strip())<=8000:
            raise ValueError('Fixed bounded incident request required')
        allowed=route.get('allowed_incident_ids')
        if allowed is not None and request['incidentId'] not in allowed:raise ValueError('Incident outside approved route')
        identity=jobs.sha({'policy':str(policy),'incident':request['incidentId']})
        if identity in incidents or jobs.allocation_path(identity).exists():raise ValueError('Sequence requires unique fresh incidents; no adoption of earlier work')
        incidents.add(identity);inputs.update(authority['files'])
        reserved_seconds+=route['total_seconds'];reserved_cycles+=route['max_cycles']
        resolved.append(dict(task,policy=str(policy),target=str(target),job_id=identity,route_limits=route))
    if reserved_seconds>seconds or reserved_cycles>cycles:raise ValueError('Task reservations exceed approved sequence limits')
    return path,cfg,resolved,inputs


def baseline(target):
    root=Path(target)
    if git(root,'status','--porcelain'):raise ValueError('Clean target baseline required')
    return {'head':git(root,'rev-parse','HEAD'),'branch':git(root,'branch','--show-current'),'digest':manifest(root)['digest']}


def folder(key):
    if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Invalid sequence ID')
    return jobs.private(ROOT/'.local/goal-sequences'/key)


def approve(path,reference):
    if not isinstance(reference,str) or not reference.strip():raise ValueError('Actual owner approval reference required')
    path,cfg,tasks,inputs=model(path);key=jobs.sha({'path':str(path),'id':cfg['id']});out=folder(key)
    journal=ROOT/'.local/goal-sequence-journal'/(key+'.json');journal.parent.mkdir(parents=True,exist_ok=True)
    with lock(journal.parent/'allocation.lock'):
        if journal.exists() or (out/'approval.json').exists():raise ValueError('Sequence already allocated; no renewed budget')
        now=time.time();approval={'id':key,'configuration':str(path),'config_sha256':jobs.sha(cfg),'inputs':inputs,'controller':manifest(ROOT)['digest'],
                                 'tasks':tasks,'seconds':cfg['total_seconds'],'max_reserved_cycles':cfg['max_reserved_cycles'],
                                 'created_at':now,'created_monotonic':time.monotonic(),'deadline':now+cfg['total_seconds'],'reference':reference.strip(),
                                 'baselines':{t['id']:baseline(t['target']) for t in tasks},'merge_authorized':False}
        out.mkdir(parents=True,exist_ok=True,mode=0o700)
        save(journal,approval,exclusive=True);save(out/'approval.json',approval,exclusive=True)
        save(out/'state.json',{'id':key,'status':'queued','tasks':{},'at':now},exclusive=True)
    return approval


def load(key):
    out=folder(key);a=read(out/'approval.json');s=read(out/'state.json')
    if read(ROOT/'.local/goal-sequence-journal'/(key+'.json'))!=a:raise ValueError('Sequence allocation missing or changed')
    if manifest(ROOT)['digest']!=a['controller']:raise ValueError('Controller changed; explicit reconciliation required')
    if jobs.sha(read(a['configuration']))!=a['config_sha256']:raise ValueError('Approved task list changed')
    for path,digest in a['inputs'].items():
        # The sequence file uses canonical JSON; authority files use byte hashes.
        actual=jobs.sha(read(path)) if path==a['configuration'] else hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if actual!=digest:raise ValueError('Approved task authority changed')
    import bounded_clock
    bounded_clock.remaining(a['created_at'],a['created_monotonic'],a['deadline'],a['created_monotonic']+a['seconds'],ROOT/'.local/goal-sequence-journal'/(key+'.clock.json'))
    return out,a,s


def stop(out,s,status,reason):
    s.update(status=status,reason=reason,at=time.time());save(out/'state.json',s)
    notify(s['id'],status,str(out));return s


def verified(task, result, completed=None):
    if result.get('status')!='awaiting_human_retest' or not result.get('canRetest'):
        raise ValueError('Task has no current verified candidate: '+task['id'])
    if completed and any(result.get(k)!=completed.get(k) for k in ['source_sha','candidate_digest','report']):
        raise ValueError('Completed candidate binding changed: '+task['id'])
    note=result.get('retest')
    if note is not None and not isinstance(note,dict):raise ValueError('Invalid human test record')
    if note is not None and (note.get('decision')!='pass' or any(note.get(k)!=result.get(k) for k in ['source_sha','candidate_digest'])):
        raise ValueError('Negative, invalid or stale human test: '+task['id'])
    needs_human=task.get('advance_on','human_pass')=='human_pass' or bool(completed and completed.get('had_human'))
    if needs_human and not note:
        if completed:raise ValueError('Completed task human test missing: '+task['id'])
        return False
    return True


def completed_task(out, task, entry):
    completion=read(out/(task['id']+'.completion.json'))
    if completion.get('entry')!=entry:raise ValueError('Completed task evidence changed')
    if hashlib.sha256(Path(entry['report']).read_bytes()).hexdigest()!=completion['report_sha256']:raise ValueError('Completed report changed')
    verified(task,jobs.status(entry['job_id']),entry)


def run(key):
    out=folder(key)
    with lock(out/'dispatch.lock'):
        try:
            out,a,s=load(key)
            if s['status'] in {'decision_required','interrupted','budget_exhausted'}:return s
            for task in a['tasks']:
                out,a,s=load(key);name=task['id'];entry=s['tasks'].get(name)
                if entry and entry['phase']=='completed':
                    completed_task(out,task,entry)
                    continue
                claim=out/(name+'.dispatch.json')
                if not entry:
                    expected=a['baselines'][name]
                    override=out/(name+'.baseline.json')
                    if override.exists():
                        grant=read(override)
                        if grant.get('task')!=name or grant.get('sequence')!=key or not grant.get('reference'):raise ValueError('Invalid explicit baseline approval')
                        expected=grant['baseline']
                    if baseline(task['target'])!=expected:return stop(out,s,'decision_required','Approved next baseline changed; explicit baseline authorization required: '+name)
                    if claim.exists():return stop(out,s,'interrupted','Ambiguous task allocation; do not replay: '+name)
                    save(claim,{'job_id':task['job_id'],'at':time.time()},exclusive=True)
                    result=jobs.submit(task['policy'],task['request'],deadline=a['deadline'])
                    entry={'phase':'allocated','job_id':result['id']};s['tasks'][name]=entry;save(out/'state.json',s)
                result=jobs.run(entry['job_id'])
                # Waiting/review/execution all consume the same original window.
                load(key)
                if not verified(task,result):
                    return stop(out,s,'awaiting_human_retest','Test the current candidate before continuing: '+name)
                entry.update(phase='completed',source_sha=result['source_sha'],candidate_digest=result['candidate_digest'],report=result.get('report'),had_human=bool(result.get('retest')),at=time.time())
                report=Path(entry['report'])
                save(out/(name+'.completion.json'),{'entry':entry,'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest()},exclusive=True)
                save(out/'state.json',s)
            return stop(out,s,'completed','All explicitly approved goals delivered; merge decisions remain separate')
        except (ValueError,OSError,KeyError,TypeError,TimeoutError) as error:
            s=read(out/'state.json')
            return stop(out,s,'budget_exhausted' if isinstance(error,TimeoutError) else 'decision_required',str(error))


def authorize_baseline(key,name,reference):
    if not isinstance(reference,str) or not reference.strip():raise ValueError('Actual owner baseline authorization required')
    out=folder(key)
    with lock(out/'dispatch.lock'):
        out,a,s=load(key);task=next((t for t in a['tasks'] if t['id']==name),None)
        if not task or name in s['tasks'] or (out/(name+'.dispatch.json')).exists():raise ValueError('Only an unallocated next task baseline can be authorized')
        index=a['tasks'].index(task)
        if any(s['tasks'].get(t['id'],{}).get('phase')!='completed' for t in a['tasks'][:index]):raise ValueError('Previous goals must finish before next baseline approval')
        for previous in a['tasks'][:index]:completed_task(out,previous,s['tasks'][previous['id']])
        receipt={'sequence':key,'task':name,'baseline':baseline(task['target']),'reference':reference.strip(),'at':time.time(),'deadline':a['deadline'],'merge_authorized':False}
        save(out/(name+'.baseline.json'),receipt,exclusive=True)
        s.update(status='queued',reason='Explicit next baseline authorization recorded');save(out/'state.json',s);return receipt


def reconcile(key,reference):
    if not isinstance(reference,str) or not reference.strip():raise ValueError('Actual owner reconciliation reference required')
    out=folder(key)
    with lock(out/'dispatch.lock'):
        out,a,s=load(key)
        if s['status']!='decision_required':raise ValueError('Only a resolved decision may be reconciled; no interrupted replay or budget renewal')
        active=False
        for task in a['tasks']:
            entry=s['tasks'].get(task['id'])
            if not entry:break
            if entry['phase']=='completed':completed_task(out,task,entry)
            else:
                result=jobs.status(entry['job_id'])
                if not verified(task,result):raise ValueError('Human test still required')
                active=True;break
        if not active:raise ValueError('No resolved active task; use explicit next baseline authorization')
        receipt={'sequence':key,'reference':reference.strip(),'at':time.time(),'state':jobs.sha(s),'deadline':a['deadline']}
        save(out/('reconcile-'+jobs.sha(receipt)+'.json'),receipt,exclusive=True)
        s.update(status='queued',reason='Explicit reconciliation; original allowance preserved');save(out/'state.json',s);return receipt


def cli():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['approve','run','status','authorize-baseline','reconcile']);p.add_argument('--plan');p.add_argument('--id');p.add_argument('--task');p.add_argument('--reference');a=p.parse_args()
    result=approve(a.plan,a.reference) if a.action=='approve' else run(a.id) if a.action=='run' else authorize_baseline(a.id,a.task,a.reference) if a.action=='authorize-baseline' else reconcile(a.id,a.reference) if a.action=='reconcile' else read(folder(a.id)/'state.json')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':cli()
