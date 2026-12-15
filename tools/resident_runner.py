"""Bounded dispatch of existing approved work or one opt-in console launch."""
import shared_dispatch as shared
import argparse
import fcntl
import os
import hashlib
import json
from pathlib import Path
import re
import sys
import time

import workflow_jobs as jobs
from development_loop import lock
from review_intake import control_file, durable as save, strict_read as read
from delivery_evidence import manifest

ROOT = Path(__file__).resolve().parents[1]


def notify(identity, status, reference):
    """Local outbox only; no email, private request text or status heartbeat spam."""
    if status not in {'awaiting_human_retest', 'awaiting_owner_review', 'decision_required', 'budget_exhausted', 'interrupted', 'needs_context', 'no_repair_needed', 'completed'}:
        return
    event = {'identity': identity, 'status': status, 'reference': reference, 'merge_authorized': False}
    key = jobs.sha(event)
    folder = ROOT / '.local/notifications';folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    with lock(folder / 'outbox.lock'):
        path = folder / (key + '.json')
        if not path.exists():save(path, dict(event, id=key, at=time.time()), exclusive=True)


def evidence_status(key):
    """Verify preserved delivery artifacts only; never certify the current checkout."""
    _,state,_,_,_=jobs.load(key,allow_controller_change=True)
    if state['status']!='awaiting_human_retest' or not state.get('proof') or not state.get('report'):
        raise ValueError('Completed delivery artifacts required for evidence-only monitoring')
    for name,expected in state['proof'].items():
        path=Path(name)
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('Preserved delivery evidence changed')
    report_path=jobs.private(state['report']);report=read(report_path)
    import delivery_handoff
    if (str(report_path) not in state['proof'] or not delivery_handoff.ready(report)
            or report.get('source_sha')!=state.get('source_sha') or report.get('reviewed_digest')!=state.get('candidate_digest')):
        raise ValueError('Preserved report binding differs')
    return {'id':key,'status':'historical_verified_delivery','source_sha':state['source_sha'],
            'canRetest':False,'current':False,'execution_authorized':False,'merge_authorized':False}


def configuration(path):
    path = control_file(str(path), 'projects');cfg = read(path)
    if (cfg.get('schema_version') != 1 or cfg.get('enabled') is not True
            or not isinstance(cfg.get('authorization_reference'), str) or not cfg['authorization_reference'].strip()
            or not re.fullmatch('[A-Za-z0-9_-]{1,80}', cfg.get('id', ''))):
        raise ValueError('Enabled operator-owned resident grant required')
    if 'desktop_notifications' in cfg and type(cfg['desktop_notifications']) is not bool:raise ValueError('Explicit boolean desktop notification option required')
    if 'evidence_only' in cfg and type(cfg['evidence_only']) is not bool:raise ValueError('Explicit boolean evidence-only option required')
    keys=cfg.get('work_items',[]);sequences=cfg.get('sequences',[])
    if cfg.get('evidence_only') and sequences:raise ValueError('Evidence-only monitoring cannot run goal sequences')
    if 'console_goal' in cfg:
        from console_resident import validate_spec
        validate_spec(cfg['console_goal'])
        if keys!=[] or sequences!=[] or cfg.get('evidence_only'):
            raise ValueError('A console resident must be exclusive')
    elif not isinstance(keys,list) or not isinstance(sequences,list) or not (keys or sequences) or len(keys)+len(sequences)>20 or len(keys)!=len(set(keys)) or len(sequences)!=len(set(sequences)):
        raise ValueError('Explicit list of at most 20 existing work items required')
    for key in [*keys,*sequences]:jobs.location(key)
    seconds=cfg.get('total_seconds');poll=cfg.get('poll_seconds',3)
    if type(seconds) is not int or not 1<=seconds<=3600 or type(poll) is not int or not 1<=poll<=60:
        raise ValueError('Resident requires a bounded lifetime and polling interval')
    return path,cfg


def stop(folder, reference):
    folder.mkdir(parents=True,exist_ok=True)
    # Order an acknowledged service stop against a single console launch.
    with (folder/'admission.lock').open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        if not (folder/'stop').exists():
            save(folder/'stop',{'at':time.time(),'reference':reference},exclusive=True)


class Resident:
    def __init__(self, path, *, activating=False):
        self.path,self.cfg=configuration(path)
        self.folder=ROOT/'.local/residents'/self.cfg['id'];self.folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.last_failure=None
        self.record=None
        try:
            self.binding={'configuration':jobs.sha(self.cfg),'controller':manifest(ROOT)['digest'],'path':str(self.path)}
            self.journal=ROOT/'.local/resident-journal'/(self.cfg['id']+'.json');self.journal.parent.mkdir(parents=True,exist_ok=True)
            with lock(self.journal.parent/'allocation.lock'):
                if self.journal.exists():
                    record=read(self.journal)
                    if not (self.folder/'allocation.json').exists() or read(self.folder/'allocation.json') != record:raise ValueError('Resident allocation evidence missing or changed')
                    if record['binding']!=self.binding:raise ValueError('Resident grant/controller changed; no renewal')
                else:
                    if (self.folder/'allocation.json').exists():raise ValueError('Resident journal missing; no renewed allowance')
                    if 'console_goal' in self.cfg:
                        if not activating or (self.folder/'activation.json').exists() or (self.folder/'stop').exists():
                            raise ValueError('Explicit initial activation required; no renewed grant')
                        from console_resident import runtime
                        runtime(probe=True)
                    # All jobs already own their immutable individual allowances.
                    for key in self.cfg.get('work_items',[]):
                        if self.cfg.get('evidence_only'):
                            evidence_status(key);continue
                        item,state,_,_,_=jobs.load(key,allow_controller_change=True)
                        if state['authority']['controller']!=self.binding['controller']:
                            observed=jobs.status(key);certificate=observed.get('controller_revalidation')
                            if (state['status']!='awaiting_human_retest' or observed.get('status')!='awaiting_human_retest'
                                    or not observed.get('canRetest') or not isinstance(certificate,dict)
                                    or certificate.get('schema_version')!=1
                                    or certificate.get('binding')!=jobs.revalidation_binding(item,state,self.binding['controller'])):
                                raise ValueError('Only current explicitly recertified completed proof may be monitored after controller changes')
                            # This exception is monitoring-only; queued/incomplete work stays blocked.
                    if self.cfg.get('sequences'):
                        import goal_sequence
                        for key in self.cfg['sequences']:goal_sequence.load(key)
                    now=time.time();record={'binding':self.binding,'created_at':now,'created_monotonic':time.monotonic(),'deadline':now+self.cfg['total_seconds']}
                    if 'console_goal' in self.cfg:
                        from console_resident import handoff
                        handoff(self,record)
                    save(self.journal,record,exclusive=True)
                    save(self.folder/'allocation.json',record,exclusive=True)
            self.record=record
        except (ValueError,OSError,KeyError,TypeError,TimeoutError) as error:
            self.failure(self.cfg['id'],error)
            save(self.folder/'service.json',{'status':self.last_failure['status'],'phase':'initialization','failure':self.last_failure,'at':time.time(),'deadline':None,'merge_authorized':False})
            raise

    def require_activation(self):
        if 'console_goal' not in self.cfg:return
        path=self.folder/'activation.json'
        if not path.is_file():raise ValueError('Explicit console service activation required')
        receipt=read(path)
        from console_resident import runtime
        if (receipt.get('runtime')!=runtime() or receipt.get('allocation')!=jobs.sha(self.record) or receipt.get('configuration')!=str(self.path)
                or receipt.get('deadline')!=self.record['deadline'] or not receipt.get('reference')
                or receipt.get('merge_authorized') is not False
                or read(self.journal)!=self.record or read(self.folder/'allocation.json')!=self.record):
            raise ValueError('Resident activation, runtime or grant changed')

    def guard(self):
        if jobs.sha(read(self.path))!=self.binding['configuration'] or manifest(ROOT)['digest']!=self.binding['controller']:
            raise ValueError('Resident authority changed; execution stopped')
        import bounded_clock
        r=self.record
        try:bounded_clock.remaining(r['created_at'],r['created_monotonic'],r['deadline'],r['created_monotonic']+self.cfg['total_seconds'],self.journal.with_suffix('.clock.json'))
        except TimeoutError:return False
        return not (self.folder/'stop').exists()

    def tick(self):
        with lock(self.folder/'runner.lock'):
            if not self.guard():return False
            if 'console_goal' in self.cfg:
                from console_resident import handoff
                with lock(self.folder/'admission.lock'):
                    self.require_activation()
                    if not self.guard() or (self.folder/'console.dispatch.json').exists():return False
                    handoff(self,self.record,admit=True)
                return False  # Detached console owns execution and postflight.
            for key in self.cfg.get('sequences',[]):
                if not self.guard():return False
                try:
                    import goal_sequence
                    _,approval,_=goal_sequence.load(key)
                    if approval['deadline']>self.record['deadline']:raise ValueError('Sequence deadline exceeds resident lifetime')
                    shared.expected('sequence',key)
                    outcome=goal_sequence.run(key)
                    if outcome['status'] in {'decision_required','budget_exhausted','interrupted'}:
                        error=(TimeoutError if outcome['status']=='budget_exhausted' else ValueError)(outcome.get('reason','Sequence stopped'))
                        self.failure(key,error,emit=False);return False
                except (ValueError,OSError,KeyError,TypeError,TimeoutError) as error:
                    self.failure(key,error);return False
            for key in self.cfg.get('work_items',[]):
                if not self.guard():return False
                claim=self.folder/(key+'.dispatch.json')
                try:
                    if self.cfg.get('evidence_only'):
                        evidence_status(key);continue
                    state=jobs.status(key)
                    if state['status']=='queued' and not claim.exists():
                        if state.get('cancellation'):raise ValueError('Console owns this work item')
                        # Do not start a job whose existing allowance exceeds the resident lifetime.
                        if state['deadline']>self.record['deadline']:raise ValueError('Job deadline exceeds resident lifetime; no launch')
                        shared.work_item(state)
                        save(claim,{'work_item':key,'at':time.time(),'resident':self.cfg['id']},exclusive=True)
                        state=jobs.run(key)
                    elif claim.exists() and state['status'] not in jobs.FINAL:
                        # A surviving or ambiguous worker is never replayed after restart.
                        notify(key,'interrupted',str(jobs.location(key)))
                        continue
                    notify(key,state['status'],str(jobs.location(key)))
                except (ValueError,OSError,KeyError,TypeError,TimeoutError) as error:
                    self.failure(key,error);return False
            return True

    def failure(self,key,error,emit=True):
        event={'identity':key,'reason':str(error),'status':'budget_exhausted' if isinstance(error,TimeoutError) else 'decision_required'}
        history=self.folder/'attention';history.mkdir(exist_ok=True)
        path=history/(jobs.sha(event)+'.json')
        if not path.exists():save(path,dict(event,at=time.time()),exclusive=True)
        self.last_failure=dict(event,evidence=str(path))
        save(self.folder/'attention.json',self.last_failure)
        if emit:notify(key,event['status'],str(path))

    def flush_notifications(self):
        if not self.cfg.get('desktop_notifications'):return
        try:
            identities=set(self.cfg.get('work_items',[]))|set(self.cfg.get('sequences',[]))|{self.cfg['id']}
            for key in self.cfg.get('sequences',[]):
                import goal_sequence
                value=read(goal_sequence.folder(key)/'approval.json')
                identities.update(t['job_id'] for t in value['tasks'])
            import desktop_notifications
            desktop_notifications.flush(identities,self.record['created_at'])
        except (ValueError,OSError,KeyError,TypeError) as error:
            save(self.folder/'notification-error.json',{'reason':str(error),'at':time.time()})

    def admission_guard(self):
        # Called under the shared journal lock. Never wait on a clock writer here.
        import bounded_clock
        r=self.record
        bounded_clock.remaining(r['created_at'],r['created_monotonic'],r['deadline'],
                                r['created_monotonic']+self.cfg['total_seconds'])
        if (self.folder/'stop').exists():
            raise ValueError('Resident stopped')
        if 'console_goal' in self.cfg:
            spec=self.cfg['console_goal']
            folder=ROOT/'.local/development-console'/spec['goal_id']
            if (folder/(spec['claim']+'.stop.json')).exists():
                raise ValueError('Console stopped')

    def run(self, once=False, lease_fd=None):
        shared.preview('resident',str(self.path))
        lease=self.folder/'service.lock'
        fd=os.open(lease,os.O_CREAT|os.O_RDWR,0o600) if lease_fd is None else lease_fd
        try:
            observed=os.fstat(fd);expected=lease.stat()
            if (observed.st_dev,observed.st_ino)!=(expected.st_dev,expected.st_ino):raise ValueError('Invalid inherited resident lease')
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise ValueError('Resident process already owns the lifetime lease')
            if shared.managed():
                self.require_activation()
                if not self.guard():return
            return self._run(once)
        finally:os.close(fd)

    @shared.route('resident', lambda self,once=False: str(self.path),
                  guard=lambda self,once=False: self.admission_guard())
    def _run(self, once=False):
        save(self.folder/'service.json',{'status':'running','at':time.time(),'deadline':self.record['deadline'],'merge_authorized':False})
        try:
            while self.tick():
                if shared.managed():return
                self.flush_notifications()
                if once:return
                time.sleep(self.cfg.get('poll_seconds',3))
        except (ValueError,OSError,KeyError,TypeError,TimeoutError) as error:
            self.failure(self.cfg['id'],error)
        finally:
            self.flush_notifications()
            save(self.folder/'service.json',{'status':self.last_failure['status'] if self.last_failure else 'stopped','failure':self.last_failure,'at':time.time(),'deadline':self.record['deadline'],'merge_authorized':False})


def cli():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['run','stop','status']);p.add_argument('--config',required=True);p.add_argument('--once',action='store_true');p.add_argument('--lease-fd',type=int);a=p.parse_args()
    if a.action=='run':Resident(a.config).run(a.once,a.lease_fd);return
    _,cfg=configuration(a.config);folder=ROOT/'.local/residents'/cfg['id']
    if a.action=='stop':
        stop(folder,'Operator stop');return
    print(json.dumps(read(folder/'service.json') if (folder/'service.json').exists() else {'status':'not_recorded'},indent=2))

if __name__=='__main__':cli()
