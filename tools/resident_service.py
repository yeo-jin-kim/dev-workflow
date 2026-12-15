"""Restart wrapper for an existing bounded resident grant, with durable operator stop."""
import shared_dispatch as shared
import argparse
import fcntl
import os
from pathlib import Path
import plistlib
import signal
import subprocess
import sys
import time
from development_loop import lock
from review_intake import durable as save, strict_read as read
import resident_runner as resident
import workflow_jobs as jobs


def paths(config):
    path,cfg=resident.configuration(config)
    folder=jobs.private(jobs.ROOT/'.local/residents'/cfg['id']);folder.mkdir(parents=True,exist_ok=True)
    return path,cfg,folder


def activate(config,reference):
    if not isinstance(reference,str) or not reference.strip():raise ValueError('Actual service activation reference required')
    value=resident.Resident(config,activating=True)
    # Existing stop and expiration are never cleared by activation or process restart.
    if not value.guard():raise ValueError('Resident is stopped or expired; no renewed grant')
    receipt={'configuration':str(value.path),'reference':reference,'deadline':value.record['deadline'],'at':time.time(),'execution_authorized':'original resident grant only','merge_authorized':False}
    path=value.folder/'activation.json'
    if 'console_goal' in value.cfg:
        if path.exists():
            value.require_activation()
            return value
        from console_resident import runtime
        receipt['runtime']=runtime()
        receipt['allocation']=jobs.sha(value.record)
        save(path,receipt,exclusive=True)
    else:save(path,receipt)
    return value


def supervise(config):
    path,cfg,folder=paths(config)
    if not (folder/'activation.json').exists():raise ValueError('Activate the approved resident before supervising it')
    with lock(folder/'supervisor.lock'):
        value=resident.Resident(path)
        value.require_activation()
        if 'console_goal' in cfg and (folder/'console.dispatch.json').exists():return
        if not value.guard():
            save(folder/'supervisor.json',{'status':'stopped_or_expired','at':time.time(),'deadline':value.record['deadline']});return
        shared.preview('service',str(path),nested=('resident',str(path)))
        lease=os.open(folder/'service.lock',os.O_CREAT|os.O_RDWR,0o600)
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(lease)
            save(folder/'supervisor.json',{'status':'resident_already_running','at':time.time(),'deadline':value.record['deadline']})
            return  # A surviving child owns the lease; do not spawn or kill it.
        argv=[sys.executable,str(jobs.ROOT/'tools/resident_runner.py'),'run','--config',str(path),'--lease-fd',str(lease)]
        child=None;stopping=False;intentional_stop=False
        def stop(signum,frame):
            nonlocal stopping
            stopping=True
            if child and child.poll() is None:os.killpg(child.pid,signal.SIGTERM)
        old={s:signal.signal(s,stop) for s in [signal.SIGINT,signal.SIGTERM]}
        try:
            with (folder/'service-output.log').open('ab') as log:
                @shared.route('service',lambda: str(path),guard=value.admission_guard)
                def launch():
                    shared.expected('resident',str(path))
                    return shared.spawn(argv,cwd=jobs.ROOT,stdout=log,stderr=log,start_new_session=True,pass_fds=(lease,))
                child=launch()
                os.close(lease);lease=None
                save(folder/'supervisor.json',{'status':'running','pid':os.getpid(),'child_pid':child.pid,'at':time.time(),'deadline':value.record['deadline']})
                while child.poll() is None:
                    if stopping or not value.guard():
                        intentional_stop=True
                        os.killpg(child.pid,signal.SIGTERM)
                        try:child.wait(timeout=10)
                        except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
                        break
                    time.sleep(1)
                code=child.returncode
                save(folder/'supervisor.json',{'status':'stopped' if stopping or intentional_stop or code==0 else 'interrupted','exit_code':code,'at':time.time(),'deadline':value.record['deadline']})
                if code and not stopping and not intentional_stop:resident.notify(cfg['id'],'interrupted',str(folder/'supervisor.json'))
        except (ValueError,OSError,KeyError,TypeError,TimeoutError) as error:
            save(folder/'supervisor.json',{'status':'decision_required','reason':str(error),'at':time.time(),'deadline':value.record['deadline']})
            resident.notify(cfg['id'],'decision_required',str(folder/'supervisor.json'))
            raise
        finally:
            if lease is not None:os.close(lease)
            if child and child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
            for s,handler in old.items():signal.signal(s,handler)


def resume(config,reference):
    if not isinstance(reference,str) or not reference.strip():raise ValueError('Actual operator resume reference required')
    path,cfg,folder=paths(config)
    with lock(folder/'supervisor.lock'):
        value=resident.Resident(path)
        value.require_activation()
        if 'console_goal' in cfg and (folder/'console.dispatch.json').exists():
            raise ValueError('Console dispatch already claimed; no replay')
        import bounded_clock
        r=value.record
        bounded_clock.remaining(r['created_at'],r['created_monotonic'],r['deadline'],r['created_monotonic']+cfg['total_seconds'],value.journal.with_suffix('.clock.json'))
        marker=folder/'stop'
        if not marker.exists():raise ValueError('No stopped resident to resume')
        history=folder/'resumes';history.mkdir(exist_ok=True)
        save(history/(str(time.time_ns())+'.json'),{'stop':read(marker),'reference':reference,'deadline':r['deadline'],'at':time.time()},exclusive=True)
        marker.unlink()
    return {'status':'resumable','deadline':r['deadline'],'budget_renewed':False}


def launch_agent(config,destination):
    """Generate a macOS user-agent file. Installation/loading is an explicit CLI step."""
    path,cfg,folder=paths(config)
    value=resident.Resident(path)
    if not (folder/'activation.json').exists() or not value.guard():raise ValueError('Live explicitly activated grant required')
    value.require_activation()
    destination=Path(destination).expanduser()
    allowed=Path.home()/'Library/LaunchAgents'/('dev.workflow.'+cfg['id']+'.plist')
    if destination!=allowed:raise ValueError('Exact per-user LaunchAgents destination required')
    destination.parent.mkdir(parents=True,exist_ok=True)
    payload={'Label':'dev.workflow.'+cfg['id'],'ProgramArguments':[sys.executable,str(jobs.ROOT/'tools/resident_service.py'),'supervise','--config',str(path)],'WorkingDirectory':str(jobs.ROOT),'EnvironmentVariables':{'PATH':os.environ.get('PATH',os.defpath)},'RunAtLoad':True,'StartInterval':60,'StandardOutPath':str(folder/'launchd.log'),'StandardErrorPath':str(folder/'launchd.log')}
    if destination.exists() and destination.read_bytes()!=plistlib.dumps(payload):raise ValueError('Existing launch agent differs; preserve it')
    destination.write_bytes(plistlib.dumps(payload));destination.chmod(0o600)
    return str(destination)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['activate','supervise','stop','resume','launch-agent']);p.add_argument('--config',required=True);p.add_argument('--reference');p.add_argument('--destination');a=p.parse_args()
    if a.action=='activate':activate(a.config,a.reference)
    elif a.action=='supervise':supervise(a.config)
    elif a.action=='resume':print(resume(a.config,a.reference))
    elif a.action=='launch-agent':print(launch_agent(a.config,a.destination))
    else:
        _,_,folder=paths(a.config);resident.stop(folder,a.reference or 'Operator stop')
