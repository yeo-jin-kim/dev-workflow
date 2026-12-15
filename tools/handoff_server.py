"""Loopback review console. Browser notes cannot authorize merges or execute commands."""
import argparse
import hmac
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import subprocess
from urllib.parse import urlsplit
import delivery_handoff as h
from review_presentation import present, category


def item(folder, key):
    if not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Invalid item ID.')
    path=folder/(key+'.json');packet=h.verify(path);report=packet['report']
    state_path=h.private(Path(packet['report_path']).parent.parent/'state.json')
    delivery_state=h.read(state_path) if state_path.exists() else {}
    result={'target':delivery_state.get('target'),'baseline_head':delivery_state.get('baseline_head'),'id':key,'query':packet['review']['request']['query'],'reason':packet['review']['review']['reason'],
            'status':'awaiting_human_retest','before':packet['review']['response'],
            'after':packet['candidate']['response'],'report':report,'canRetest':True,'regressions':packet.get('regressions',[]),'binding':{'sourceSha':report['source_sha'],'snapshotSha':packet['candidate']['snapshot_sha256'],'graphContentSha':packet['candidate'].get('graph_content_sha256')}}
    if packet.get('historical_only'):
        result.update(status='historical_comparison_only',canRetest=False,proofIssue=packet.get('proof_issue'))
    for suffix,name in [('.retest.json','retest'),('.merge.json','merge'),('.case.json','case'),('.integration.json','integration')]:
        p=path.with_suffix(suffix)
        if p.exists():result[name]=h.read(p)
    if result.get('integration') and result['integration']['status'] != 'awaiting_human_retest':
        result['status']=result['integration']['status'];result['canRetest']=False
    elif result.get('merge'):result['status']=result['merge']['status']
    elif result.get('retest'):result['status']='awaiting_owner_merge_authorization' if result['retest']['decision']=='pass' else result['retest']['decision']
    return result


def queued_items(queue):
    result=[]
    if not queue.exists():return result
    for path in queue.glob('*.json'):
        if not re.fullmatch('[a-f0-9]{64}',path.stem):continue
        r=h.read(path);record=r.get('notes',{}).get('reviewRecord')
        if not record:continue
        status=r.get('status','unknown');reason=r.get('reason','')
        after=current=None
        if r.get('run'):
            run=h.private(r['run']);receipt=run/'receipt.json'
            if receipt.exists():
                outcome=h.read(receipt);status=outcome.get('phase',status)
                comparison=outcome.get('comparison',{})
                if comparison.get('observation'):after=h.read(h.private(comparison['observation'])).get('response')
                if (run/'current-review.json').exists():current=h.read(run/'current-review.json')['records'][0]['response']
                # State is owned by the existing bounded runner; never resume it here.
                progress=outcome
                if r.get('answer_policy') and r.get('status')=='running' and outcome.get('id'):
                    import review_intake as ri
                    journal=ri.locations(outcome['id'])[1]
                    if journal.exists():progress=h.read(h.private(journal))
                if progress.get('state_dir') and r.get('status')=='running':
                    state=h.private(progress['state_dir'])/'tasks/repair/state.json'
                    if state.exists():status=h.read(state).get('status',status)
        result.append({'id':path.stem,'query':record['request']['query'],'reason':reason,'status':status,
                       'before':record['response'],'after':after,'current':current,'canRetest':False})
    return result


def make_server(folder,port=0,queue=None,goals_profile=None,goals_registry=None):
    folder=h.private(folder);folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    queue=h.private(queue or h.ROOT/'.local/quality-requests');token=secrets.token_urlsafe(32)
    from development_console import registered_projects
    from project_registration import owns_work_item
    projects,default_project=registered_projects(goals_profile,goals_registry)
    # A project key can never select the aggregate, even for the default project.
    project_keys = {name: secrets.token_urlsafe(32) for name in projects} if goals_registry else {}
    if projects:
        goals=projects[default_project]
        identity = str(goals.path)
        if goals_registry:
            # Never promote a saved single-profile key to operator over other projects.
            identity = json.dumps([default_project, sorted((k, str(v.path), str(v.target))
                                                            for k, v in projects.items())])
        access_file=goals.root/('access-'+hashlib.sha256(identity.encode()).hexdigest()+'.json')
        if not access_file.exists():
            from review_intake import durable
            durable(access_file,{'key':secrets.token_urlsafe(32)},exclusive=True)
        goal_key=h.read(access_file)['key']
    else:goals=None;goal_key=None
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(5)
        def send(self,code,data,mime='application/json'):
            body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
            self.send_response(code)
            for k,v in {'Content-Type':mime,'Content-Length':str(len(body)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}.items():self.send_header(k,v)
            self.end_headers();self.wfile.write(body)
        def guard(self,post=False):
            origin='http://127.0.0.1:'+str(self.server.server_port)
            if self.headers.get('Host')!=urlsplit(origin).netloc or self.headers.get('Sec-Fetch-Site')=='cross-site':raise PermissionError('Invalid host or cross-site request.')
            supplied=self.headers.get('Origin')
            if (supplied and supplied!=origin) or (post and supplied!=origin):raise PermissionError('Same-origin request required.')
            route = urlsplit(self.path).path
            self.review_scope = None
            self.registry_scope = None
            if not post and (not route.startswith('/api/') or route == '/api/session'):
                return
            for header in ('X-Review-Token', 'X-Goal-Key', 'X-Goal-Project'):
                if len(self.headers.get_all(header, [])) > 1:
                    raise PermissionError('Ambiguous access headers')
            def matches(header, expected):
                raw = self.headers.get(header, '')
                return bool(expected and raw.isascii() and hmac.compare_digest(raw, expected))
            if not matches('X-Review-Token', token):
                raise PermissionError('Session expired; refresh the page.')
            project = self.headers.get('X-Goal-Project')
            goal_route = (route in {'/api/goal-project', '/api/goal-projects', '/api/goals'}
                          or route.startswith('/api/goals/'))
            if project_keys or project is not None or (goals and goal_route):
                if not matches('X-Goal-Key', goal_key):
                    if not matches('X-Goal-Key', project_keys.get(project)):
                        raise PermissionError('Private operator or matching project access required')
                    self.registry_scope = project
            if project is not None and not goal_route:
                _, self.review_scope = self.selected_project()
                if route != '/api/items' and not route.startswith('/api/items/'):
                    raise PermissionError('Project scope only supports work item review')
        def selected_project(self):
            key=self.headers.get('X-Goal-Project',default_project)
            if key not in projects:raise ValueError('Unknown registered project / 등록된 개발 대상을 선택하세요')
            return key,projects[key]
        def do_GET(self):
            try:
                self.guard();route=urlsplit(self.path).path
                if route=='/':self.send(200,Path(__file__).with_name('handoff_console.html').read_bytes(),'text/html; charset=utf-8');return
                if route=='/develop':self.send(200,Path(__file__).with_name('development_console.html').read_bytes(),'text/html; charset=utf-8');return
                if route=='/api/goal-projects':
                    visible = projects if self.registry_scope is None else {self.registry_scope: projects[self.registry_scope]}
                    self.send(200,{'default':self.registry_scope or default_project,'projects':[{'id':key,'name':app.cfg.get('name',key),'description':app.cfg.get('description','')} for key,app in visible.items()]});return
                if route=='/api/goal-project':
                    if not projects:self.send(200,{'enabled':False,'name':'','max_seconds':0,'max_cycles':0});return
                    key,app=self.selected_project()
                    if not app.cfg['enabled']:
                        self.send(200,{'enabled':False,'id':key,'name':app.cfg['name'],
                                       'description':app.cfg['description'],'max_seconds':0,'max_cycles':0,
                                       'blockers':app.policy['activation_blockers']})
                        return
                    self.send(200,{'enabled':True,'id':key,'name':app.cfg.get('name',key),'description':app.cfg.get('description',''),'max_seconds':app.cfg['max_seconds'],'max_cycles':app.cfg['max_cycles']});return
                if route=='/api/goals' or route.startswith('/api/goals/'):
                    if not goals:raise ValueError('Goal console project is not configured / 프로젝트 설정이 필요합니다')
                    key,app=self.selected_project()
                    if not app.cfg['enabled'] and route!='/api/goals':
                        raise PermissionError('Registration only')
                    self.send(200,app.listing() if route=='/api/goals' else dict(app.view(route.removeprefix('/api/goals/')),project_id=key));return
                if route=='/api/session':self.send(200,{'token':token});return
                if route=='/api/operations':
                    import workflow_health
                    self.send(200,workflow_health.summary());return
                if route=='/api/notifications':
                    notifications=h.ROOT/'.local/notifications'
                    self.send(200,sorted([h.read(p) for p in notifications.glob('*.json') if re.fullmatch('[a-f0-9]{64}',p.stem)],key=lambda v:v['at'],reverse=True)[:100]);return
                packets=[]
                for p in (() if self.review_scope else folder.glob('*.json')):
                    if not re.fullmatch('[a-f0-9]{64}',p.stem):continue
                    try:packets.append(item(folder,p.stem))
                    except (ValueError,OSError,KeyError) as error:packets.append({'id':p.stem,'query':'Evidence needs revalidation / 검증 자료 재확인 필요','reason':str(error),'status':'decision_required','canRetest':False})
                entries=[] if self.review_scope else packets+[v for v in queued_items(queue) if v['id'] not in {p['id'] for p in packets}]
                import workflow_jobs as jobs
                work=jobs.ROOT/'.local/work-items'
                if work.exists():
                    for directory in work.iterdir():
                        if not directory.is_dir() or not re.fullmatch('[a-f0-9]{64}',directory.name):continue
                        if self.review_scope and not owns_work_item(self.review_scope,directory.name):
                            continue
                        try:
                            value=jobs.status(directory.name)
                            value.update(kind='work_item',query=value['summary'])
                            if value.get('report'):value['report']=jobs.read(jobs.private(value['report']))
                            entries.append(value)
                        except (ValueError,OSError,KeyError) as error:
                            entries.append({'id':directory.name,'query':'Work item requires revalidation / 작업 재검증 필요','kind':'work_item','status':'decision_required','reason':str(error),'canRetest':False})

                if route=='/api/items':self.send(200,[dict({k:v[k] for k in ('id','query','status')}, reviewCategory=category(v)) for v in entries]);return
                if route.startswith('/api/items/'):
                    value=next((v for v in entries if v['id']==route.removeprefix('/api/items/')),None)
                    if value is not None:
                        value=present(value)
                        if value.get('kind')=='work_item' and value.get('report'):
                            import human_review
                            value['humanReview']=human_review.resolve(value['id'],value['report'])
                            if not value.get('canRetest') and value['humanReview']['status']=='current':value['humanReview']['status']='historical'
                        self.send(200,value);return
                raise ValueError('Unknown endpoint.')
            except __import__('work_cancellation').Unverified as e:self.send(409,{'error':str(e)})
            except PermissionError as e:self.send(403,{'error':str(e)})
            except (ValueError,OSError,KeyError,StopIteration,subprocess.SubprocessError) as e:self.send(409,{'error':str(e)})
        def do_POST(self):
            try:
                self.guard(True);parts=self.path.split('/')
                if self.path=='/api/goals' or self.path.startswith('/api/goals/'):
                    if not goals:raise ValueError('Goal console project is not configured')
                    if self.headers.get('Content-Type')!='application/json' or self.headers.get('Transfer-Encoding'):raise ValueError('JSON required')
                    size=int(self.headers.get('Content-Length','0'))
                    if not 0<size<=131072:raise ValueError('Invalid request size')
                    data=json.loads(self.rfile.read(size))
                    key,app=self.selected_project()
                    if not app.cfg['enabled']:
                        raise PermissionError('Registration only')
                    if self.path=='/api/goals':value=app.create(data)
                    elif len(parts)==5 and parts[4]=='revise':value=app.queue(parts[3],'plan',data)
                    elif len(parts)==5 and parts[4]=='approve':value=app.approve(parts[3],data)
                    elif len(parts)==5 and parts[4]=='stop':value=app.request_stop(parts[3],data)
                    elif len(parts)==5 and parts[4]=='followup':value=app.followup(parts[3],data)
                    else:raise ValueError('Unsupported goal action')
                    self.send(200,dict(value,project_id=key));return
                if len(parts)!=5 or parts[1:3]!=['api','items'] or not re.fullmatch('[a-f0-9]{64}',parts[3]) or parts[4] not in {'retest','preserve'}:raise ValueError('Only retest notes and regression preservation supported; no merge endpoint.')
                if self.headers.get('Content-Type')!='application/json' or self.headers.get('Transfer-Encoding'):raise ValueError('JSON required.')
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=32768:raise ValueError('Invalid request size.')
                data=json.loads(self.rfile.read(size));path=folder/(parts[3]+'.json')
                if self.review_scope and (parts[4]!='retest' or not owns_work_item(self.review_scope,parts[3])):
                    raise PermissionError('Work item outside registered project')
                if parts[4]=='retest':
                    import workflow_jobs as jobs
                    if not isinstance(data.get('binding'),dict) or not data['binding'].get('source_sha'):raise ValueError('Exact displayed revision binding required; refresh')
                    value=jobs.retest(parts[3],data.get('decision'),data.get('reason'),data['binding']) if self.review_scope or (jobs.ROOT/'.local/work-items'/parts[3]).is_dir() else h.retest(path,data.get('decision'),data.get('reason'),data['binding'])
                else:
                    required,forbidden=data.get('required',[]),data.get('forbidden',[])
                    if not all(isinstance(v,list) and all(isinstance(x,str) for x in v) for v in (required,forbidden)):raise ValueError('Claim arrays required.')
                    value={'saved':str(h.preserve_case(path,required,forbidden))}
                self.send(200,value)
            except __import__('work_cancellation').Unverified as e:self.send(409,{'error':str(e)})
            except PermissionError as e:self.send(403,{'error':str(e)})
            except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:self.send(409,{'error':str(e)})
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler);server.goal_access_key=goal_key
    server.project_access_keys = dict(project_keys)
    return server


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--folder',default=str(h.ROOT/'.local/handoffs'));p.add_argument('--queue');p.add_argument('--port',type=int,default=8780);p.add_argument('--goals-profile');p.add_argument('--goals-registry');a=p.parse_args()
    server=make_server(a.folder,a.port,a.queue,a.goals_profile,a.goals_registry);print('Development review: http://127.0.0.1:'+str(server.server_port),flush=True)
    if server.goal_access_key:print('Private goal console: http://127.0.0.1:'+str(server.server_port)+'/develop#access='+server.goal_access_key,flush=True)
    try:server.serve_forever()
    finally:server.server_close()


if __name__=='__main__':main()
