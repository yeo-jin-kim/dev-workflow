"""Durable bounded node-candidate dispatch; domain operations stay in the target."""
import shared_dispatch as shared
import argparse
import hashlib
import hmac
import json
import os
import sys
import re
import secrets
import threading
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from development_loop import execute, lock, save
from delivery_evidence import manifest

ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class NodeRepairs:
    def __init__(self,policy):
        self.policy=Path(policy).resolve();self.cfg=read(self.policy)
        if not self.policy.is_relative_to(ROOT/'projects') or self.cfg.get('enabled') is not True or not self.cfg.get('authorization_reference'):raise ValueError('Enabled trusted owner policy required')
        self.target=Path(self.cfg['target']).resolve()
        if self.target==ROOT or ROOT in self.target.parents or self.target in ROOT.parents:raise ValueError('Disjoint target required')
        self.seconds=self.cfg['total_seconds']
        if type(self.seconds) is not int or not 1<=self.seconds<=3600:raise ValueError('Bounded deadline required')
        self.command=self.cfg['command']
        if not isinstance(self.command,list) or not self.command or not all(isinstance(v,str) for v in self.command) or self.command.count('{request}')!=1 or self.command.count('{output}')!=1:raise ValueError('Fixed argv with request/output required')
        self.contract=(ROOT/self.cfg['contract']).resolve()
        if not self.contract.is_relative_to(ROOT/'contracts') or read(self.contract).get('production_apply_authorized') is not False:raise ValueError('Copy-only trusted contract required')
        maximum=read(self.contract).get('limits',{}).get('total_seconds_max',3600)
        if type(maximum) is not int or not 1<=maximum<=3600 or self.seconds>maximum:raise ValueError('Policy exceeds contract deadline')
        code=Path(__file__).resolve()
        self.authority={str(p):sha(p) for p in (self.policy,self.contract,code,code.with_name('development_loop.py'),code.with_name('delivery_evidence.py'),code.with_name('node_job.py'))}
        self.source=manifest(self.target)['digest']
        self.queue=ROOT/'.local/node-repairs';self.queue.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.token=secrets.token_urlsafe(32);self.wake=threading.Event();self.stop=threading.Event()
    def guard(self):
        if any(sha(p)!=v for p,v in self.authority.items()) or manifest(self.target)['digest']!=self.source:raise ValueError('Authority or target changed; restart service, preserved requests do not renew')
    def path(self,key):
        if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Invalid receipt ID')
        return self.queue/(key+'.json')
    def get(self,key):
        r=read(self.path(key))
        if r['policy']!=str(self.policy):raise ValueError('Different policy owns this request')
        return r
    def accept(self,body):
        if not isinstance(body,dict) or set(body)!={'requestId'}:raise ValueError('Only saved receipt identity accepted')
        key=body['requestId'];path=self.path(key)
        with lock(self.queue/'intake.lock'):
            if path.exists():return self.get(key),True
            self.guard();now=time.time();mono=time.monotonic()
            r={'id':key,'policy':str(self.policy),'authority':self.authority,'source':self.source,'status':'queued','created_at':now,'deadline':now+self.seconds,'created_monotonic':mono,'deadline_monotonic':mono+self.seconds,'boot_reference':now-mono,'production_apply_authorized':False}
            save(path,r);path.chmod(0o600);self.wake.set();return r,False
    @shared.route('node', lambda self,key: [str(self.policy),key])
    def process(self,key):
        shared.check(target=self.target)
        path=self.path(key)
        with lock(self.queue/(key+'.lock')):
            r=self.get(key)
            if r['status']!='queued':return r
            try:
                self.guard()
                if r['authority']!=self.authority or r['source']!=self.source:raise ValueError('Original request authority changed; no automatic renewal')
                now=time.time();mono=time.monotonic()
                if now<r['created_at'] or mono<r['created_monotonic'] or abs((now-mono)-r['boot_reference'])>1:raise ValueError('Clock changed or system restarted; no allowance renewal')
                remaining=min(r['deadline']-now,r['deadline_monotonic']-mono)
                if remaining<=0:raise ValueError('Original deadline expired; no automatic renewal')
                out=self.queue/key;out.mkdir(mode=0o700)
                r.update(status='running',started_at=time.time());save(path,r)
                argv=[v.replace('{request}',key).replace('{output}',str(out/'candidate.json')) for v in self.command]
                code=self.dispatch(argv,out,mono+remaining)
                self.guard()
                result=read(out/'candidate.json')
                if code or result.get('requestId')!=key or result.get('productionApplyAuthorized') is not False or result.get('status') not in {'awaiting_owner_review','decision_required'}:raise ValueError('Worker failed or returned an invalid candidate')
                r.update(status=result['status'],result=result)
            except Exception as error:r.update(status='decision_required',reason=str(error))
            r['ended_at']=time.time();save(path,r);return r
    def dispatch(self,argv,out,deadline_monotonic):
        shared.check(target=self.target)
        save(out/'command.json',argv)
        command=[sys.executable,str(Path(__file__).with_name('node_job.py')),'--command',str(out/'command.json'),'--job',str(out/'job.json'),'--parent',str(os.getpid()),'--deadline-monotonic',str(deadline_monotonic),'--cwd',str(self.target)]
        remaining=deadline_monotonic-time.monotonic()
        if remaining<=0:raise ValueError('Original deadline exhausted before dispatch')
        return execute(command,self.target,out/'worker.log',remaining+5)
    def recover(self):
        for path in self.queue.glob('*.json'):
            r=read(path)
            if r.get('policy')==str(self.policy) and r.get('status')=='running':
                job=self.queue/r['id']/'job.json';until=time.monotonic()+6
                while (self.queue/r['id']/'command.json').exists() and (not job.exists() or read(job).get('status')=='running') and time.monotonic()<until:time.sleep(.05)
                if job.exists():
                    state=read(job)
                    if state.get('status')!='finished':raise ValueError('Worker termination unverified; stop orphan before service restart')
                    try:
                        if state.get('pgid') is not None:os.killpg(state['pgid'],0)
                        else:raise ProcessLookupError()
                    except ProcessLookupError:pass
                    else:raise ValueError('Worker group may still be alive; service restart blocked')
                elif (self.queue/r['id']/'command.json').exists():raise ValueError('Watchdog result missing; worker termination unverified')
                r.update(status='decision_required',reason='Interrupted worker stopped or never dispatched; preserved artifacts, no automatic restart');save(path,r)
    def worker(self):
        while not self.stop.is_set():
            for path in self.queue.glob('*.json'):
                try:
                    r=read(path)
                    if r.get('policy')==str(self.policy) and r.get('status')=='queued':self.process(r['id'])
                except (ValueError,OSError,KeyError):pass
            self.wake.wait(1);self.wake.clear()

def make_server(service,port):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(5)
        def send(self,code,value):
            raw=json.dumps(value,ensure_ascii=False).encode();self.send_response(code)
            for k,v in {'Content-Type':'application/json','Content-Length':str(len(raw)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}.items():self.send_header(k,v)
            self.end_headers();self.wfile.write(raw)
        def handle_api(self,post=False):
            try:
                origin='http://127.0.0.1:'+str(self.server.server_port)
                if self.headers.get('Host')!=origin.removeprefix('http://') or self.headers.get('Sec-Fetch-Site')=='cross-site' or self.headers.get('Origin') not in ((origin,) if post else (None,origin)):raise PermissionError('Same origin required')
                if self.path=='/api/session' and not post:return self.send(200,{'token':service.token,'nodeRepairEnabled':True})
                if not hmac.compare_digest(self.headers.get('X-Review-Token',''),service.token):raise PermissionError('Session token required')
                if post:
                    if self.path!='/api/requests' or self.headers.get('Content-Type')!='application/json' or self.headers.get('Transfer-Encoding'):raise ValueError('Bounded JSON required')
                    size=int(self.headers.get('Content-Length','0'))
                    if not 0<size<=256:raise ValueError('Bounded request ID only')
                    r,duplicate=service.accept(json.loads(self.rfile.read(size)));return self.send(200 if duplicate else 202,r)
                if not self.path.startswith('/api/requests/'):raise ValueError('Unknown endpoint')
                return self.send(200,service.get(self.path.removeprefix('/api/requests/')))
            except PermissionError as e:self.send(403,{'error':str(e)})
            except (OSError,ValueError,KeyError,TypeError) as e:self.send(409,{'error':str(e)})
        def do_POST(self):self.handle_api(True)
        def do_GET(self):self.handle_api()
        def log_message(self,*args):pass
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--policy',required=True);p.add_argument('--port',type=int,default=8786);a=p.parse_args()
    service=NodeRepairs(a.policy)
    with lock(service.queue/'service.lock'):
        service.recover();server=make_server(service,a.port);threading.Thread(target=service.worker,daemon=True).start()
        print('Node repair service: http://127.0.0.1:'+str(server.server_port),flush=True)
        try:server.serve_forever()
        finally:service.stop.set();service.wake.set();server.server_close()
if __name__=='__main__':main()
