"""Approved verification replay with mutation detection; trusted commands are not sandboxed."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from review_intake import control_file, strict_read as read, durable as save
from delivery_evidence import Recorder, Budget, manifest, fingerprint, browser_run
from workflow_health import observe
import workflow_jobs as jobs


def _run(config,context):
    config=control_file(str(config),'projects');cfg=read(config)
    context['incident']=cfg.get('incident');context['reference']=cfg.get('authorization_reference')
    if cfg.get('schema_version')!=1 or cfg.get('enabled') is not True or not cfg.get('authorization_reference') or not cfg.get('incident'):raise ValueError('Approved replay scope required')
    seconds=cfg.get('total_seconds')
    if type(seconds) is not int or not 30<=seconds<=900:raise ValueError('Replay limit must be30–900 seconds')
    project_path=control_file(cfg['project'],'projects');project=read(project_path);target=Path(project['root']).resolve()
    if target==jobs.ROOT or jobs.ROOT in target.parents or target in jobs.ROOT.parents:raise ValueError('Separate target required')
    files=[config,project_path,*map(Path,project.get('protected_files',[]))]
    authority=fingerprint(files)
    if len(authority)!=len(set(str(p.resolve()) for p in files)):raise ValueError('Missing replay authority input')
    original=manifest(target);controller=manifest(jobs.ROOT)['digest'];key=jobs.sha({'config':authority,'at':time.time_ns()});folder=jobs.private(jobs.ROOT/'.local/regression-runs'/key);folder.mkdir(parents=True)
    state={}
    def persist():save(folder/'state.json',state)
    budget=Budget(state,persist,seconds,1)
    def guard():
        if fingerprint(files)!=authority or manifest(target)!=original or manifest(jobs.ROOT)['digest']!=controller:raise ValueError('Replay source/authority changed')
    recorder=Recorder(target,state,persist,budget,folder,guard)
    result={'limits':'Trusted configured checks run on the host; mutations are detected afterward, not prevented. No internal repair, publish or merge stage.','status':'failed','source_digest':original['digest'],'controller_digest':controller,'authority':authority,'merge_authorized':False,'execution_authorized':False}
    try:
        context['verification_started']=True
        browser=project['browser'];directory=folder/'browser';directory.mkdir()
        expand=lambda argv:[v.replace('{target}',str(target)).replace('{evidence}',str(folder)) for v in argv]
        if recorder.command(expand(browser['prepare']),'prepare',cap=90):raise ValueError('Replay preparation failed')
        observed=browser_run(recorder,browser['executable'],directory)
        save(directory/browser.get('result_file','browser-result.json'),observed)
        import browser_artifacts
        inputs=browser_artifacts.prepare(directory,browser)
        if observed.get('status')!='PASS' or recorder.command(expand(browser['validate']),'validate',cap=90):raise ValueError('Replay comparator failed')
        browser_artifacts.seal(folder,browser,inputs);guard();result['status']='passed'
    except (Exception,KeyboardInterrupt) as error:result['reason']=str(error)
    finally:
        try:
            guard();result['final_integrity']='unchanged'
        except (Exception,KeyboardInterrupt) as error:
            result['status']='failed';result['final_integrity']='changed_or_unverifiable';result['integrity_reason']=str(error)
    save(folder/'result.json',result)
    observe(cfg['incident'],result['status']=='passed',folder/'result.json',cfg['authorization_reference'])
    return dict(result,evidence=str(folder/'result.json'))

def run(config):
    context={'verification_started':False}
    try:return _run(config,context)
    except (Exception,KeyboardInterrupt) as error:
        # Even invalid configuration/setup is an auditable failed attempt, not a new grant.
        result={'status':'preflight_failed','configuration':str(config),'reason':str(error),'verification_started':context['verification_started'],'merge_authorized':False}
        key=jobs.sha(result);folder=jobs.private(jobs.ROOT/'.local/regression-preflight');folder.mkdir(parents=True,exist_ok=True)
        path=folder/(key+'.json')
        if not path.exists():save(path,dict(result,at=time.time()),exclusive=True)
        incident=context.get('incident');reference=context.get('reference')
        if not isinstance(incident,str) or not incident.strip():incident='replay-preflight:'+jobs.sha(str(config))
        if not isinstance(reference,str) or not reference.strip():reference='Attempted replay configuration: '+str(config)
        observe(incident,False,path,reference)
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True);a=p.parse_args();print(json.dumps(run(a.config),indent=2))
