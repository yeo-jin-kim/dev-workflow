"""Fixed internal stage for workflow_jobs; never accepts commands from requests."""
import shared_dispatch as shared
import argparse
import os
import hashlib
from pathlib import Path
import time

import workflow_jobs as jobs
from delivery_evidence import Halt, git, manifest
from development_loop import lock, digest


def target_lock(target):
    p=jobs.ROOT/'.local/locks';p.mkdir(exist_ok=True,parents=True)
    return lock(p/hashlib.sha256(str(target).encode()).hexdigest())


def validated_delivery(folder,state,delivery):
    import delivery_handoff as h
    if delivery.state['status']!='ready_for_merge_approval':
        jobs.checkpoint(folder,state,delivery.state['status'] if delivery.state['status'] in jobs.FINAL else 'decision_required',engine_state=str(delivery.state_file),reason=delivery.state.get('handoff',{}).get('reason',delivery.state['status']))
        return
    report_path=Path(delivery.state['report']);report=jobs.read(report_path)
    if not h.ready(report):raise ValueError('No independently reviewed exact-head CI delivery')
    proof=h.validate_report(report_path,report)
    raw=[p for p in delivery.dir.rglob('*') if p.is_file() or p.is_symlink()]
    jobs.evidence(folder,state,[report_path,*proof,*raw])
    jobs.checkpoint(folder,state,'awaiting_human_retest',engine_state=str(delivery.state_file),report=str(report_path),
                    source_sha=report['source_sha'],source_branch=report['source_branch'],target_sha=report['target_sha'],
                    review_instructions='Inspect the contract, diff and actual validation in the candidate report. Record pass, changes_requested or hold; this does not authorize merge. / 계약·변경·실제 검증을 확인하고 통과·수정 요청·보류를 기록하세요. 병합 승인은 별도입니다.')

    if 'recovery_version' not in state:
        attach_review_material(state,delivery.project)


def attach_review_material(state,project):
    if project.get('human_review_guide'):
        import human_review
        human_review.attach(state['id'],project['human_review_guide'],'Approved project human review template, bound to the verified delivery')
    if project.get('quality_incident'):
        import workflow_health
        workflow_health.record(state['id'],project['quality_incident'],'Verified delivery observation from approved project; owner retest remains separate')


def deliver(folder,state,route,target,quality=False):
    from delivery_loop import Delivery
    # Allocate W1 while clean, before quality edits. Reuse this exact state only.
    with target_lock(target):
        d=Delivery(jobs.control_file(route['project'],'projects'),folder/'delivery',max(1,int(jobs.remaining(state))),state['max_cycles'])
        d.state['budget']['deadline']=min(d.state['budget']['deadline'],state['deadline'])
        d.persist()
        if 'integration' in route:
            import integration_item
            from dependency_rules import leases
            plan = route['integration']
            with leases(jobs.ROOT, plan['resources']):
                d.preflight()
                integration_item.run(d,folder,state,plan)
                validated_delivery(folder,state,d)
            return
        d.preflight()
        if not quality:
            jobs.checkpoint(folder,state,'delivering',engine_state=str(d.state_file))
            d.run();validated_delivery(folder,state,d);return
    if quality:
        import quality_improvement as q
        if git(target,'rev-parse','HEAD')!=state['baseline_head'] or manifest(target)['digest']!=state['baseline_digest']:raise ValueError('Quality baseline moved after delivery preflight')
        protocol=q.Protocol(jobs.control_file(route['quality_policy'],'projects'))
        allocation=protocol.folder/'workflow-job.json'
        if protocol.file.exists() or allocation.exists():raise ValueError('Quality episode already allocated; do not replay or renew it')
        jobs.save(allocation,{'work_item':state['id'],'deadline':state['deadline']},exclusive=True)
        jobs.checkpoint(folder,state,'quality_improving',quality_state=str(protocol.file),engine_state=str(d.state_file))
        outcome=protocol.run(deadline=state['deadline'],expected_head=state['baseline_head'])
        if outcome['status']!='awaiting_human_retest':
            jobs.evidence(folder,state,[protocol.file,*[Path(v['directory'])/'step.json' for v in outcome['history']]])
            jobs.checkpoint(folder,state,outcome['status'],reason=outcome.get('reason',outcome['status']));return
        with target_lock(target):
            protocol.state=jobs.read(protocol.file);protocol.check()
            if digest(target)!=outcome['candidate_digest'] or git(target,'rev-parse','HEAD')!=state['baseline_head']:raise ValueError('Quality candidate drifted')
            d.state['budget']['cycles']=outcome['cycles'];d.persist()
            jobs.evidence(folder,state,[protocol.file,*[Path(h['directory'])/p for h in outcome['history'] for p in h['files']]])
            d.recorder_at(folder/'delivery/quality-handoff')
            d.state['attempts'].append({'cycle':outcome['cycles'],'folder':str(d.recorder.folder),'origin':'verified-quality-candidate'});d.persist()
            jobs.checkpoint(folder,state,'delivering',engine_state=str(d.state_file))
            feedback=d.checks_and_browser()
            if not feedback:feedback=d.publish_unaccepted_candidate()
            if not feedback:feedback=d.review()
            if not feedback:feedback=d.publish_and_check()
            if feedback:
                # A changed W1 candidate would invalidate the frozen quality proof.
                # Preserve the gate failure, never switch to an unevaluated worker.
                d.state['feedback']=feedback;d.checkpoint('decision_required')
                jobs.checkpoint(folder,state,'decision_required',reason='Verified quality candidate failed delivery gates; no ungraded W1 repair',engine_state=str(d.state_file));return
    validated_delivery(folder,state,d)


@shared.route('worker', lambda key: key)
def execute(key):
    _,state,_,_,_=jobs.load(key)
    binding=state.get('cancellation')
    if not binding:return _execute(key)
    import work_cancellation as cancel
    with cancel.bound(binding['path'],binding['hash']):
        cancel.check();return _execute(key)

def _execute(key):
    folder,state,request,route,target=jobs.load(key)
    shared.work_item(state)
    if route['engine'] != 'node' and os.getpid()==os.getpgrp():os.environ['DEV_WORKFLOW_GROUP_BOUNDARY']=str(os.getpgrp())
    if state['status']!='dispatched':raise ValueError('Only the durable single dispatch may invoke this stage')
    jobs.remaining(state);jobs.checkpoint(folder,state,'running')
    try:
        if route['engine'] in {'delivery','quality_delivery'}:
            deliver(folder,state,route,target,route['engine']=='quality_delivery')
        elif route['engine']=='answer':
            import answer_dispatch
            answer_dispatch.dispatch(request['payload'],route['answer_policy'],folder/'answer',deadline=state['deadline'])
            receipt=jobs.read(folder/'answer/receipt.json');proof=[folder/'answer/receipt.json']
            if receipt['phase']=='awaiting_human_retest':
                import delivery_handoff as h
                packet=h.verify(Path(receipt['handoff_packet']))
                if packet.get('historical_only'):raise ValueError('Historical comparison is not a new candidate')
                proof += [Path(receipt['handoff_packet']),*map(Path,packet['artifacts'])]
                jobs.evidence(folder,state,proof)
                jobs.checkpoint(folder,state,'awaiting_human_retest',handoff_id=receipt['handoff_id'],source_sha=packet['report']['source_sha'],source_branch=packet['report']['source_branch'],report=packet['report_path'],engine_state=str(folder/'answer/receipt.json'))
            else:jobs.checkpoint(folder,state,receipt['phase'] if receipt['phase'] in jobs.FINAL else 'decision_required',reason=receipt.get('reason',receipt['phase']))
        else:
            from node_repair_service import NodeRepairs
            node=NodeRepairs(jobs.control_file(route['node_policy'],'projects'))
            receipt,duplicate=node.accept(request['payload'])
            if duplicate:
                if receipt['status'] in {'queued','running'}:raise ValueError('Existing independent node dispatch needs reconciliation')
            else:
                # Subtract queue/setup time; never increase the existing node deadline.
                receipt['deadline']=min(receipt['deadline'],state['deadline']);receipt['deadline_monotonic']=min(receipt['deadline_monotonic'],state['deadline_monotonic'])
                jobs.save(node.path(receipt['id']),receipt);receipt=node.process(receipt['id'])
            jobs.evidence(folder,state,[node.path(receipt['id'])])
            jobs.checkpoint(folder,state,receipt['status'],node_request=receipt['id'],reason=receipt.get('reason','Candidate only; no code delivery or graph apply / 후보만 생성·코드 게시·그래프 적용 없음'))
    except (Exception,KeyboardInterrupt) as error:
        jobs.checkpoint(folder,state,'budget_exhausted' if isinstance(error,TimeoutError) or isinstance(error,Halt) and error.status=='budget_exhausted' else 'decision_required',reason=str(error))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--id',required=True);execute(p.parse_args().id)
