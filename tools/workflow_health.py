"""Local operational evidence and incident recurrence, not model accuracy metrics."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import workflow_jobs as jobs
from review_intake import strict_read as read, durable as save
from development_loop import lock


def record(key,incident,reference):
    if not isinstance(incident,str) or not 1<=len(incident.strip())<=200 or not isinstance(reference,str) or not reference.strip():raise ValueError('Incident identity and operator evidence reference required')
    state=jobs.status(key)
    if not state.get('canRetest'):raise ValueError('Current verified candidate required')
    report=jobs.private(state['report']);note=state.get('retest')
    if note and (note.get('guide_stale') or note.get('decision')!='pass' or any(note.get(f)!=state.get(f) for f in ['source_sha','candidate_digest'])):raise ValueError('Negative or stale owner outcome cannot become a passing regression')
    value={'work_item':key,'incident':incident.strip(),'source_sha':state['source_sha'],'candidate_digest':state['candidate_digest'],'report':str(report),'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest(),'reference':reference.strip(),'owner_accepted':bool(note),'merge_authorized':False}
    identity=jobs.sha(value);folder=jobs.private(jobs.ROOT/'.local/quality-registry');folder.mkdir(parents=True,exist_ok=True)
    with lock(folder/'registry.lock'):
        path=folder/(identity+'.json')
        if not path.exists():save(path,dict(value,id=identity,at=time.time()),exclusive=True)
    return read(path)


def summary():
    rows=[];delivered=undelivered=owner_events=0
    for directory in sorted((jobs.ROOT/'.local/work-items').glob('*')):
        if not directory.is_dir() or len(directory.name)!=64:continue
        try:
            s=jobs.status(directory.name);row={k:s.get(k) for k in ['id','summary','status','source_sha','canRetest','deadline','retest','candidate_digest']}
            row['current']=bool(s.get('canRetest'));rows.append(row)
        except (ValueError,OSError,KeyError,TypeError) as error:
            rows.append({'id':directory.name,'status':'evidence_unavailable','current':False,'reason':str(error)})
        try:
            raw=read(directory/'state.json');jobs.check_allocation(raw)
            report=jobs.private(raw['report']) if raw.get('report') else None
            captured=bool(report and report.is_file() and raw.get('proof',{}).get(str(report))==hashlib.sha256(report.read_bytes()).hexdigest())
            if captured:
                captured=bool(raw.get('proof')) and all(not Path(name).is_symlink() and Path(name).is_file() and hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected for name,expected in raw['proof'].items())
            if captured:
                import delivery_handoff
                captured=delivery_handoff.ready(read(report))
            delivered+=int(captured)
            if not captured and raw.get('status') in {'decision_required','budget_exhausted','interrupted','needs_context'}:undelivered+=1
            for note in (directory/'notes').glob('*.json'):
                if read(note).get('decision') in {'pass','hold','changes_requested'}:owner_events+=1
        except (ValueError,OSError,KeyError,TypeError):pass
    counts={};verified=accepted=interventions=0
    for row in rows:
        counts[row['status']]=counts.get(row['status'],0)+1
        verified+=int(row['current']);note=row.get('retest') or {}
        accepted+=int(row['current'] and not note.get('guide_stale') and note.get('decision')=='pass' and all(note.get(f)==row.get(f) for f in ['source_sha','candidate_digest']))
        interventions+=int(bool(note))
    records=[];invalid=0
    for path in (jobs.ROOT/'.local/quality-registry').glob('*.json'):
        try:
            v=read(path)
            if jobs.sha({k:x for k,x in v.items() if k not in {'id','at'}})!=v['id']:raise ValueError('Registry record changed')
            if not isinstance(v.get('incident'),str) or not isinstance(v.get('work_item'),str) or type(v.get('owner_accepted')) is not bool:raise ValueError('Invalid registry shape')
            report=jobs.private(v['report'])
            if not report.is_file() or hashlib.sha256(report.read_bytes()).hexdigest()!=v['report_sha256']:raise ValueError('Registered report changed')
            records.append(v)
        except (ValueError,OSError,KeyError,TypeError):invalid+=1
    incidents={}
    for r in records:incidents.setdefault(r['incident'],set()).add(r['work_item'])
    services=[]
    for path in (jobs.ROOT/'.local/residents').glob('*/service.json'):
        try:
            value=read(path);status=value.get('status','unknown')
            if value.get('deadline') and value['deadline']<=time.time():status='expired'
            elif status=='running':status='process_not_verified'
            services.append({'id':path.parent.name,'status':status,'deadline':value.get('deadline')})
        except (ValueError,OSError,KeyError,TypeError):services.append({'id':path.parent.name,'status':'evidence_unavailable'})
    replay_failures=0;invalid_replays=0
    for path in (jobs.ROOT/'.local/quality-replays').glob('*.json'):
        try:
            value=read(path);evidence=jobs.private(value['evidence'])
            if jobs.sha({k:v for k,v in value.items() if k not in {'id','at'}})!=value['id'] or hashlib.sha256(evidence.read_bytes()).hexdigest()!=value['sha256']:raise ValueError('Replay evidence changed')
            if type(value['passed']) is not bool:raise ValueError('Invalid replay outcome')
            replay_failures+=int(not value['passed'])
        except (ValueError,OSError,KeyError,TypeError):invalid_replays+=1
    terminal=delivered+undelivered
    return {'recorded_deliveries':delivered,'recorded_terminal_without_delivery':undelivered,'recorded_delivery_rate':delivered/terminal if terminal else None,'owner_decision_events':owner_events,'failed_replay_observations':replay_failures,'invalid_replay_records':invalid_replays,'services':services,'work_items':rows,'counts':counts,'current_verified':verified,'current_owner_accepted':accepted,'items_with_owner_notes':interventions,'registered_observations':len(records),'invalid_registry_records':invalid,'recurrences':[{'incident':k,'distinct_jobs':len(v)} for k,v in incidents.items() if len(v)>1], 'limits':'Counts of recorded workflow outcomes, not semantic accuracy or proof that unobserved failures are absent. Historical/stale candidates are not current failures or current successes. Recorded delivery rate includes preserved terminal attempts and is not model accuracy. / 과거·오래된 후보는 현재 성공·실패로 세지 않습니다. 기록된 전달 비율은 종료 시도 기준이며 모델 정확도가 아닙니다.'}


def observe(incident,passed,evidence,reference):
    """Preserve an actual comparator receipt. A failed replay alerts; never self-dispatches."""
    if type(passed) is not bool or not incident.strip() or not reference.strip():raise ValueError('Actual replay outcome and reference required')
    evidence=jobs.private(evidence)
    if evidence.is_symlink() or not evidence.is_file():raise ValueError('Private replay evidence required')
    value={'incident':incident,'passed':passed,'evidence':str(evidence),'sha256':hashlib.sha256(evidence.read_bytes()).hexdigest(),'reference':reference,'merge_authorized':False,'execution_authorized':False}
    identity=jobs.sha(value);folder=jobs.private(jobs.ROOT/'.local/quality-replays');folder.mkdir(parents=True,exist_ok=True)
    path=folder/(identity+'.json')
    if not path.exists():save(path,dict(value,id=identity,at=time.time()),exclusive=True)
    if not passed:
        from resident_runner import notify
        notify(identity,'decision_required',str(path))
    return read(path)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['status','record','observe']);p.add_argument('--id');p.add_argument('--incident');p.add_argument('--reference');p.add_argument('--evidence');p.add_argument('--outcome',choices=['pass','fail']);a=p.parse_args()
    print(json.dumps(summary() if a.action=='status' else record(a.id,a.incident,a.reference) if a.action=='record' else observe(a.incident,a.outcome=='pass',a.evidence,a.reference),ensure_ascii=False,indent=2))
