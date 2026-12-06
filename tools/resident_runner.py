"""Bounded resident dispatch for explicitly approved existing work items only."""
import argparse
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


def configuration(path):
    path = control_file(str(path), 'projects');cfg = read(path)
    if (cfg.get('schema_version') != 1 or cfg.get('enabled') is not True
            or not isinstance(cfg.get('authorization_reference'), str) or not cfg['authorization_reference'].strip()
            or not re.fullmatch('[A-Za-z0-9_-]{1,80}', cfg.get('id', ''))):
        raise ValueError('Enabled operator-owned resident grant required')
    keys=cfg.get('work_items')
    if not isinstance(keys,list) or not keys or len(keys)>20 or len(keys)!=len(set(keys)):
        raise ValueError('Explicit list of at most 20 existing work items required')
    for key in keys:jobs.location(key)
    seconds=cfg.get('total_seconds');poll=cfg.get('poll_seconds',3)
    if type(seconds) is not int or not 1<=seconds<=3600 or type(poll) is not int or not 1<=poll<=60:
        raise ValueError('Resident requires a bounded lifetime and polling interval')
    return path,cfg


class Resident:
    def __init__(self, path):
        self.path,self.cfg=configuration(path)
        self.folder=ROOT/'.local/residents'/self.cfg['id'];self.folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.binding={'configuration':jobs.sha(self.cfg),'controller':manifest(ROOT)['digest'],'path':str(self.path)}
        self.journal=ROOT/'.local/resident-journal'/(self.cfg['id']+'.json');self.journal.parent.mkdir(parents=True,exist_ok=True)
        with lock(self.journal.parent/'allocation.lock'):
            if self.journal.exists():
                record=read(self.journal)
                if not (self.folder/'allocation.json').exists() or read(self.folder/'allocation.json') != record:raise ValueError('Resident allocation evidence missing or changed')
                if record['binding']!=self.binding:raise ValueError('Resident grant/controller changed; no renewal')
            else:
                if (self.folder/'allocation.json').exists():raise ValueError('Resident journal missing; no renewed allowance')
                # All jobs already own their immutable individual allowances.
                for key in self.cfg['work_items']:jobs.load(key)
                now=time.time();record={'binding':self.binding,'created_at':now,'created_monotonic':time.monotonic(),'deadline':now+self.cfg['total_seconds']}
                save(self.journal,record,exclusive=True)
                save(self.folder/'allocation.json',record,exclusive=True)
        self.record=record

    def guard(self):
        if jobs.sha(read(self.path))!=self.binding['configuration'] or manifest(ROOT)['digest']!=self.binding['controller']:
            raise ValueError('Resident authority changed; execution stopped')
        now,mono=time.time(),time.monotonic();r=self.record
        if now<r['created_at'] or mono<r['created_monotonic'] or now-mono-(r['created_at']-r['created_monotonic']) < -1:
            raise ValueError('Resident clock moved backward; no renewal')
        return min(r['deadline']-now,self.cfg['total_seconds']-(mono-r['created_monotonic']))>0 and not (self.folder/'stop').exists()

    def tick(self):
        with lock(self.folder/'runner.lock'):
            if not self.guard():return False
            for key in self.cfg['work_items']:
                if not self.guard():return False
                claim=self.folder/(key+'.dispatch.json')
                try:
                    state=jobs.status(key)
                    if state['status']=='queued' and not claim.exists():
                        # Do not start a job whose existing allowance exceeds the resident lifetime.
                        if state['deadline']>self.record['deadline']:raise ValueError('Job deadline exceeds resident lifetime; no launch')
                        save(claim,{'work_item':key,'at':time.time(),'resident':self.cfg['id']},exclusive=True)
                        state=jobs.run(key)
                    elif claim.exists() and state['status'] not in jobs.FINAL:
                        # A surviving or ambiguous worker is never replayed after restart.
                        notify(key,'interrupted',str(jobs.location(key)))
                        continue
                    notify(key,state['status'],str(jobs.location(key)))
                except (ValueError,OSError,KeyError,TypeError) as error:
                    notify(key,'decision_required',str(claim))
                    save(self.folder/'attention.json',{'work_item':key,'reason':str(error),'at':time.time()})
            return True

    def run(self, once=False):
        try:
            while self.tick():
                if once:return
                time.sleep(self.cfg.get('poll_seconds',3))
        finally:
            save(self.folder/'service.json',{'status':'stopped','at':time.time(),'deadline':self.record['deadline'],'merge_authorized':False})


def cli():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['run','stop','status']);p.add_argument('--config',required=True);p.add_argument('--once',action='store_true');a=p.parse_args()
    if a.action=='run':Resident(a.config).run(a.once);return
    _,cfg=configuration(a.config);folder=ROOT/'.local/residents'/cfg['id']
    if a.action=='stop':
        folder.mkdir(parents=True,exist_ok=True);save(folder/'stop',{'at':time.time()});return
    print(json.dumps(read(folder/'service.json') if (folder/'service.json').exists() else {'status':'not_recorded'},indent=2))

if __name__=='__main__':cli()
