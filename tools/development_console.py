"""Goal drafting, revision-bound approval and private history above workflow_jobs."""
import shared_dispatch as shared
import argparse,copy,hashlib,json,os,re,shutil,subprocess,sys,time,uuid,signal
from pathlib import Path
import workflow_jobs as jobs
from development_loop import lock,execute
from delivery_evidence import git,manifest,fingerprint
from review_intake import control_file,durable as save,strict_read as read
import human_review
import work_cancellation as cancel

STOPPING={'stop_requested','stopping'}
ACTIVE={'admitting','planning','awaiting_resident','executing'}|STOPPING
_LAUNCHED={}

def approval_remaining(folder,approval):
    import bounded_clock
    return bounded_clock.remaining(approval['at'],approval['monotonic'],approval['deadline'],
                                   approval['monotonic_deadline'],folder/'approval-clock.json')

def launch_remaining(state,operation):
    """Sample the original local clocks without waiting on a watermark lock."""
    import bounded_clock
    if operation=='run':
        a=state['approval']
        return bounded_clock.remaining(a['at'],a['monotonic'],a['deadline'],a['monotonic_deadline'])
    b=state['planning_budget']
    return bounded_clock.remaining(b['wall'],b['mono'],b['wall']+b['seconds'],b['mono']+b['seconds'])


def text(value,limit=8000):
    if not isinstance(value,str) or not 1<=len(value.strip())<=limit:raise ValueError('Nonempty bounded text required / 내용을 입력하세요')
    return value.strip()

def profile(path):
    path=control_file(str(path),'projects');p=read(path)
    if p.get('schema_version')!=1 or p.get('enabled') is not True:raise ValueError('Console project is not enabled / 프로젝트 설정이 필요합니다')
    if p.get('execution_dispatch','direct') not in ('direct','resident'):
        raise ValueError('Unknown console execution dispatcher')
    root=(jobs.ROOT/p['target']).resolve()
    if root==jobs.ROOT or root in jobs.ROOT.parents or jobs.ROOT in root.parents:raise ValueError('Separate target required')
    for name,low,high in [('max_seconds',60,3600),('max_cycles',1,5),('planning_seconds',30,600)]:
        if type(p.get(name)) is not int or not low<=p[name]<=high:raise ValueError('Bounded project limits required')
    if not p.get('checks') or not p.get('delivery',{}).get('required_gates'):
        raise ValueError('Trusted checks and push CI required')
    import validation
    selected = validation.adapter(p)
    if selected.name == validation.IOS:
        p['protected_files'] = sorted(set(p.get('protected_files',[])) | {str(root/n) for n in selected.plan['inputs']})
        selected.protect(root, p)
    p['dependency_roots']=[str((jobs.ROOT/d).resolve()) for d in p.get('dependency_roots',[])]
    p['protected_files']=[str((jobs.ROOT/d).resolve()) for d in p.get('protected_files',[])]
    for d in p['dependency_roots']:
        dependency=Path(d)
        if dependency==root or dependency in root.parents or root in dependency.parents or dependency==jobs.ROOT or dependency in jobs.ROOT.parents or jobs.ROOT in dependency.parents:raise ValueError('Dependency roots must be separate')
    if any(not Path(d).is_file() for d in p['protected_files']):raise ValueError('Protected input is missing')
    for prefix in p['allowed_prefixes']:safe_path(prefix.rstrip('/'),root)
    return path,p,root

def registered_projects(single=None,registry=None):
    """Only operator files select executable projects; browser sends a slug."""
    if single and registry:raise ValueError('Select a profile or a registry, not both')
    if registry:
        spec=read(control_file(str(registry),'projects'))
        if set(spec)!={'schema_version','default','projects'} or spec['schema_version']!=1 or not isinstance(spec['projects'],dict) or not 1<=len(spec['projects'])<=8:raise ValueError('Bounded registered projects required')
        paths=spec['projects'];default=spec['default']
    elif single:paths={'default':str(single)};default='default'
    else:return {},None
    if default not in paths or any(not re.fullmatch('[a-z0-9][a-z0-9_-]{0,39}',key) for key in paths):raise ValueError('Registered project identifiers required')
    from project_registration import Prepared
    projects = {}
    for key, path in paths.items():
        source = control_file(str(path), 'projects')
        if re.fullmatch(r'registration-[0-9a-f]{64}\.json', source.name):
            projects[key] = Prepared(key, source)
        else:
            projects[key] = Console(source)
    roots=[app.target for app in projects.values()]
    if len(set(roots))!=len(roots) or any(a in b.parents for a in roots for b in roots if a!=b) or len({app.path for app in projects.values()})!=len(projects):raise ValueError('Projects must use distinct profiles and targets')
    return projects,default

def safe_path(name,root):
    if not isinstance(name,str) or not name or Path(name).is_absolute() or any(x in {'.','..','.git','.local','__pycache__'} or x.startswith('.') for x in Path(name).parts):raise ValueError('Public target-relative path required')
    path=root/name
    if path.is_symlink() or not path.resolve().is_relative_to(root):raise ValueError('Symlink/outside path refused')
    return name

def baseline(root,p):
    if git(root,'status','--porcelain'):raise ValueError('Target has uncommitted work / 대상 저장소의 미커밋 변경을 먼저 정리하세요')
    remote=p['delivery']['remote'];base=p['delivery']['base']
    argv=['git','ls-remote',remote,'refs/heads/'+base]
    observed=cancel.capture(argv,root,15) if cancel.scope() else subprocess.check_output(argv,cwd=root,text=True,stderr=subprocess.PIPE,timeout=15).strip()
    if not observed:raise ValueError('Publication base unavailable')
    base_sha=observed.split()[0]
    git(root,'cat-file','-e',base_sha+'^{commit}')
    head=git(root,'rev-parse','HEAD')
    if git(root,'merge-base',head,base_sha)!=base_sha:raise ValueError('Current target must include the remote base')
    return {'head':head,'branch':git(root,'branch','--show-current'),'digest':manifest(root)['digest'],'base_sha':base_sha,
            'inherited_commits':git(root,'log','--format=%h %s',base_sha+'..'+head).splitlines()}

def context(path):
    path,p,root=profile(path)
    return {'target':str(root),'profile_sha256':jobs.sha(p),'controller':manifest(jobs.ROOT)['digest'],
            'baseline':baseline(root,p),'dependencies':{str(Path(d).resolve()):manifest(Path(d).resolve())['digest'] for d in p.get('dependency_roots',[])},
            'protected':fingerprint([Path(v) for v in p.get('protected_files',[])]),'verification':{'checks':p['checks'],'browser_limit':p.get('browser_limit','Registered regression checks only'),'boundary':p.get('description',''),'delivery':p['delivery']}}

def check_context(path,expected):
    if context(path)!=expected:raise ValueError('Project/code/dependency version changed; draft a new contract / 기준 버전이 바뀌었습니다. 계약을 다시 작성하세요')

class ForeignGoal(ValueError):
    """Verified state belongs to a different registered profile."""


class Console:
    def __init__(self,path):self.path,self.cfg,self.target=profile(path);self.root=jobs.private(jobs.ROOT/'.local/development-console');self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
    def folder(self,key):
        if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{32}',key):raise ValueError('Invalid goal identity')
        return jobs.private(self.root/key)
    def load(self,key):
        from bounded_clock import watermark_lock
        with watermark_lock(self.folder(key)/'journal.lock'):return self._load(key)
    def _owned_state(self,key):
        s = read(self.folder(key)/'state.json')
        if s['state_hash'] != jobs.sha({k:v for k,v in s.items() if k!='state_hash'}):
            raise ValueError('Goal state integrity failed')
        client = text(s['request']['client_id'],80)
        if s['id'] != key or jobs.sha({'profile':s['profile_path'],'client':client})[:32] != key:
            raise ValueError('Goal identity changed')
        if s['profile_path'] != str(self.path) or s.get('project_target',str(self.target)) != str(self.target):
            raise ForeignGoal('Goal belongs to a different registered project')
        return s
    def _load(self,key):
        folder=self.folder(key);s=self._owned_state(key);events=[];previous=None
        for index in range(1,s['event_count']+1):
            event=read(folder/'history'/(str(index).zfill(6)+'.json'))
            if event['sequence']!=index or event['previous']!=previous or jobs.sha({k:v for k,v in event.items() if k!='hash'})!=event['hash']:raise ValueError('History integrity failed')
            previous=event['hash'];events.append(event)
        if previous!=s['event_head'] or len(list((folder/'history').glob('*.json')))!=s['event_count']:raise ValueError('History truncated or appended outside journal')
        return folder,s,events
    def record(self,folder,s,kind,data):
        from bounded_clock import watermark_lock
        with watermark_lock(folder/'journal.lock'):self._record(folder,s,kind,data)
    def _record(self,folder,s,kind,data):
        event={'sequence':s.get('event_count',0)+1,'previous':s.get('event_head'),'kind':kind,'at':time.time(),'data':data};event['hash']=jobs.sha(event)
        save(folder/'history'/(str(event['sequence']).zfill(6)+'.json'),event,exclusive=True)
        s.update(event_count=event['sequence'],event_head=event['hash'],updated_at=event['at']);s.pop('state_hash',None);s['state_hash']=jobs.sha(s);save(folder/'state.json',s)
    def dispatch_subject(self,state,operation,include=None):
        if operation=='run' and include is None:
            include=state['approval']['include_inherited']
        return [str(self.path),state['id'],operation,state['revision'],state['request'],
                state['directions'],state.get('draft_hash'),include]

    def _admission(self,state,operation,seal):
        return dict(claim=state['claim'],scope=state['cancel_scope_hash'],operation=operation,
                    seal=seal,subject=jobs.sha(self.dispatch_subject(state,operation)),
                    authorization=jobs.sha(state['approval'] if operation=='run' else state['planning_budget']))

    def _record_request(self,folder,state,kind,data,operation,seal):
        state.pop('admission',None)
        if seal:
            state['phase']='admitting'
            state['admission']=self._admission(state,operation,seal)
            data['admission']=state['admission']
        self.record(folder,state,kind,data)

    def _pending(self,folder,state,events,bound):
        # Launch is forbidden until a separate, durable admission event. A missing
        # process receipt by itself can never establish that a process did not start.
        admission=state['admission']
        operation=bound['value']['operation']
        kind={'plan':'planning_requested','run':'execution_approved'}[operation]
        claim=state['claim']
        if (state['phase']!='admitting' or bound['folder']!=folder or bound['value']['claim']!=claim
                or admission!=self._admission(state,operation,admission['seal'])
                or events[-1]['kind']!=kind or events[-1]['data'].get('admission')!=admission
                or state.get('job_id') or state.get('resident') or claim in _LAUNCHED
                or any(os.path.lexists(folder/(claim+suffix)) for suffix in
                       ('.process.json','.processes'))):
            raise ValueError('Conflicting admission evidence. Preserve for reconciliation.')
        if operation=='run':
            job,_=self.dispatch_request(state)
            if os.path.lexists(jobs.location(job)) or os.path.lexists(jobs.allocation_path(job)):
                raise ValueError('Conflicting work item evidence')
        complete=folder/(claim+'.stop-complete.json')
        if os.path.lexists(complete):
            if complete.is_symlink() or not cancel.requested(bound):
                raise ValueError('Unexpected stop evidence')
            proof=read(complete)
            if proof.get('scope_hash')!=bound['hash'] or proof.get('kind')!='not_started':
                raise ValueError('Conflicting stop evidence')
        return admission

    def _close_admission(self,key,observed,reason):
        # Caller owns intake.lock. Match the original claim again under the same
        # cancellation and action locks used to cross the launch boundary.
        bound=cancel.scope(observed['cancel_scope'],observed['cancel_scope_hash'])
        with cancel.boundary(bound,allow_stop=True),lock(bound['folder']/'action.lock'):
            folder,state,events=self.load(key)
            if state['claim']!=observed['claim']:
                return False
            if state['phase']!='admitting':
                return state['phase'] in (STOPPING|{'stopped'}) and cancel.requested(bound)
            admission=self._pending(folder,state,events,bound)
            shared.verify_unstarted(admission['seal'])
            if cancel.requested(bound):
                self._stop_pending(folder,state,bound)
            else:
                phase='decision_required' if admission['operation']=='run' else 'draft_failed'
                state.update(phase=phase,reason=reason)
                self.record(folder,state,'dispatch_not_started',dict(admission=admission,reason=reason))
            return True

    def _stop_pending(self,folder,state,bound):
        complete=folder/(state['claim']+'.stop-complete.json')
        if not complete.exists():
            save(complete,dict(scope_hash=bound['hash'],kind='not_started',at=time.time()),exclusive=True)
        state.update(phase='stop_requested',stop=read(bound['stop']))
        self.record(folder,state,'stop_requested',state['stop'])

    def _dispatch_request(self,key,operation,state):
        if not state.get('admission'):
            return self.launch(key,operation,state['claim'])
        from shared_reservation import CapacityBusy
        bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        def guard():
            if cancel.requested(bound):
                raise cancel.Cancelled('Stop before console dispatch')
            launch_remaining(state,operation)
        try:
            with shared.prepared_console(state['admission']['seal'],bound,guard):
                self.launch(key,operation,state['claim'])
        except (Exception,cancel.Cancelled) as error:
            reason=('Shared capacity occupied. No process started. / 공유 슬롯 또는 자원 경합으로 실행되지 않았습니다.'
                    if isinstance(error,CapacityBusy) else
                    'Admission failed before launch. Check the original records. / 실행 전 접수 실패로 기존 기록 확인이 필요합니다.')
            if not self._close_admission(key,state,reason):
                raise

    def launch_subject(self,key,operation,claim):
        folder,state,events=self.load(key)
        bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        if state.get('admission'):
            admission=self._pending(folder,state,events,bound)
            shared.require_preview(admission['seal'])
            if admission['operation']!=operation:
                raise ValueError('Console operation changed')
            if cancel.requested(bound):
                raise cancel.Cancelled('Stop before admission')
        elif state['phase']!=dict(plan='planning',run='executing')[operation]:
            raise ValueError('Stale console launch claim')
        if state['claim']!=claim or bound['value']['claim']!=claim:
            raise ValueError('Stale console launch claim')
        return self.dispatch_subject(state,operation)

    def create(self,data,parent=None):
        if set(data)!={'goal','seconds','cycles','client_id'}:raise ValueError('Goal and bounded limits only')
        goal=text(data['goal']);client=text(data['client_id'],80)
        if not re.fullmatch('[A-Za-z0-9_-]{8,80}',client):raise ValueError('Stable client request identity required')
        for key,cap in [('seconds',self.cfg['max_seconds']),('cycles',self.cfg['max_cycles'])]:
            if type(data[key]) is not int or not 1<=data[key]<=cap:raise ValueError('Project allowance exceeded')
        key=jobs.sha({'profile':str(self.path),'client':client})[:32];folder=self.folder(key)
        with lock(self.root/'intake.lock'):
            if folder.exists():
                _,s,_=self.load(key)
                if s['request']!=data or s.get('parent_id')!=(parent.get('goal_id') if parent else None):raise ValueError('Existing goal request differs')
                return self.view(key)
            self.available()
            seal=None
            if shared.managed():
                proposed=dict(id=key,revision=1,request=data,directions=parent['directions'] if parent else [])
                seal=shared.preview('console',self.dispatch_subject(proposed,'plan'),target=self.target)
            folder.mkdir(mode=0o700);(folder/'history').mkdir()
            s={'id':key,'profile_path':str(self.path),'project_target':str(self.target),'request':dict(data),'goal':goal,'phase':'draft','revision':0,'directions':copy.deepcopy(parent['directions']) if parent else [],'parent_id':parent['goal_id'] if parent else None,'created_at':time.time()}
            self.record(folder,s,'goal_created',{'goal':goal,'seconds':data['seconds'],'cycles':data['cycles']})
            if parent:self.record(folder,s,'followup_of',{'goal_id':parent['goal_id'],'inherited_owner_directions':parent['directions'],'new_approval_required':True})
            try:return self._queue(key,'plan',{},initial=True,seal=seal)
            except (ValueError,OSError,subprocess.SubprocessError) as error:
                with lock(folder/'action.lock'):
                    _,s,_=self.load(key)
                    if s.get('admission'):raise
                    s.update(phase='draft_failed',reason=str(error));self.record(folder,s,'operation_failed',{'operation':'planning_setup','reason':str(error)})
                return self.view(key)
    def view(self,key):
        _,recorded,_=self.load(key);owned=_LAUNCHED.get(recorded.get('claim'))
        if owned is not None and owned.poll() is not None:_LAUNCHED.pop(recorded['claim'],None)
        if recorded['phase']=='admitting':
            try:
                with lock(self.root/'intake.lock'):
                    self._close_admission(key,recorded,
                        'Admission interrupted before launch. / 실행 전에 접수가 중단됐습니다.')
            except BlockingIOError:
                pass  # A current owner may still cross the launch boundary.
        if recorded['phase']=='awaiting_resident':
            from console_resident import reconcile_wait
            reconcile_wait(self,key,recorded)
        self.reconcile_stop(key)
        folder,s,events=self.load(key);value={k:s.get(k) for k in ['id','goal','phase','revision','plan','draft_hash','context','created_at','updated_at','reason','job_id','request','result','stop']}
        if self.cfg.get('execution_dispatch')=='resident':
            value['execution_dispatch']='resident'
            if s['phase']=='awaiting_resident':
                value['console_goal']={'profile':str(self.path.relative_to(jobs.ROOT)), 'goal_id':key,
                                       'claim':s['claim'], 'scope_sha256':s['cancel_scope_hash']}
        if s['phase'] in {'planning','executing'}:
            receipt=folder/(s['claim']+'.process.json')
            if receipt.exists():
                pid=read(receipt)['pid'];observed=subprocess.run(['ps','-ww','-p',str(pid),'-o','command='],capture_output=True,text=True)
                if observed.returncode or str(Path(__file__).resolve()) not in observed.stdout or s['claim'] not in observed.stdout:
                    value.update(phase='stopping',reason='Execution termination unverified; reconciliation required / 실행 종료 확인 필요·후속 작업 차단')
            elif time.time()-s['updated_at']>30:value.update(phase='stopping',reason='Launch receipt missing; termination unverified / 실행 기록 누락·종료 확인 필요')
        if value['phase']=='stopping' and s['phase'] in {'planning','executing'}:
            with lock(folder/'action.lock'):
                _,current,_=self.load(key)
                if current['phase'] in {'planning','executing'} and current['claim']==s['claim']:
                    current.update(phase='stopping',reason=value['reason']);self.record(folder,current,'stop_unverified',{'reason':value['reason']});s=current
                else:s=current;value['phase']=current['phase'];value['reason']=current.get('reason')
        if s['phase'] in STOPPING and not (folder/(s['claim']+'.stop-complete.json')).exists():
            receipt=folder/(s['claim']+'.process.json')
            if receipt.exists():
                pid=read(receipt)['pid'];process=subprocess.run(['ps','-ww','-p',str(pid),'-o','command='],capture_output=True,text=True)
                if process.returncode or s['claim'] not in process.stdout:value.update(phase='stopping',reason='Termination unverified; operator reconciliation required / 종료 확인 필요·운영자 확인 전까지 중지 중 유지')
        value['stop_binding']=s.get('cancel_scope_hash');value['can_stop']=s['phase'] in ACTIVE and bool(s.get('cancel_scope_hash'))
        value['approved']=bool(s.get('approval'));value['history']=events;value['can_approve']=s['phase']=='contract_ready' and not s['plan']['decisions']
        if s.get('job_id'):
            try:
                live=jobs.status(s['job_id'])
                if live.get('canRetest'):
                    if s['phase']!='ready_for_review' or not s.get('result',{}).get('canRetest'):live.update(canRetest=False,reason=s.get('reason') or 'Console completion verification pending / 콘솔 완료 검증 대기')
                    else:live=self.postflight(s,s['job_id'],'workflow/goal-'+key[:12])
                value['execution']={k:live.get(k) for k in ['status','engine_phase','source_sha','canRetest','reason','deadline']}
            except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:value['execution']={'status':'evidence_unavailable','canRetest':False,'reason':str(error)}
            if s['phase']=='ready_for_review' and not value['execution'].get('canRetest'):value.update(phase='decision_required',reason='Preserved delivery is no longer current; inspect its recorded version / 이전 결과가 현재 코드와 달라 과거 기록으로 확인해야 합니다')
        return value
    def listing(self, *, admission=False):
        result=[]
        for f in self.root.iterdir():
            if not f.is_dir() or not re.fullmatch('[a-f0-9]{32}',f.name):continue
            try:
                _,s,_=self.load(f.name);entry={k:s.get(k) for k in ['id','goal','phase','updated_at','revision']};entry['phase']=self.view(f.name)['phase'] if s['phase'] in ACTIVE else s['phase'];entry['blocks_new_work']=s['phase'] in ACTIVE;result.append(entry)
            except ForeignGoal:
                continue
            except (ValueError,OSError,KeyError,TypeError,AttributeError):
                # Only a verified owner may see a damaged history's ID and time.
                # Unknown ownership blocks admission without exposing metadata.
                try:
                    self._owned_state(f.name)
                except ForeignGoal:
                    continue
                except (ValueError,OSError,KeyError,TypeError,AttributeError):
                    if admission:
                        raise ValueError('Unverified goal ownership requires reconciliation') from None
                    continue
                result.append({'id':f.name,'goal':'History needs verification / 이력 확인 필요','phase':'history_invalid','updated_at':f.stat().st_mtime,'revision':None})
        return sorted(result,key=lambda v:v['updated_at'],reverse=True)
    def available(self,key=None):
        if any(row['id']!=key and (row.get('blocks_new_work') or row['phase'] in (ACTIVE|{'history_invalid'})) for row in self.listing(admission=True)):raise ValueError('Another goal is active; wait for it to stop / 다른 목표의 실행이 끝난 뒤 진행하세요')
    def queue(self,key,operation,data,initial=False):
        if initial:
            if shared.managed():raise ValueError('Managed planning requires the original create request')
            return self._queue(key,operation,data,initial=True)
        with lock(self.root/'intake.lock'):
            self.available(key);return self._queue(key,operation,data)
    def _queue(self,key,operation,data,initial=False,seal=None):
        folder=self.folder(key)
        with lock(folder/'action.lock'):
            folder,s,_=self.load(key)
            if s['phase'] in ACTIVE or s.get('approval') or s.get('stop'):raise ValueError('Action already started; an approved goal cannot be rewritten / 이미 시작한 작업은 다시 실행하거나 덮어쓸 수 없습니다')
            if operation=='plan':
                if not initial:
                    if set(data)!={'draft_hash','instruction','answers'} or data['draft_hash']!=s.get('draft_hash'):raise ValueError('Refresh the current contract before replying')
                    instruction=data['instruction'];answers=data['answers']
                    if not isinstance(instruction,str) or len(instruction)>8000:raise ValueError('Bounded direction required')
                    if not isinstance(answers,dict) or set(answers)!={jobs.sha(q) for q in s.get('plan',{}).get('decisions',[])}:raise ValueError('Answer every displayed design question')
                    direction={'instruction':text(instruction) if instruction.strip() else '', 'answers':{k:text(v) for k,v in answers.items()}}
                    if not direction['instruction'] and not direction['answers']:raise ValueError('Enter a direction / 반영할 지시를 입력하세요')
                    if shared.managed():
                        proposed=dict(s,revision=s['revision']+1,directions=s['directions']+[direction],draft_hash=None)
                        seal=shared.preview('console',self.dispatch_subject(proposed,'plan'),target=self.target)
                    s['directions'].append(direction);s.update(phase='draft_failed',plan=None,draft_hash=None,reason='Previous draft invalidated; revised contract preparation pending / 이전 계약은 무효이며 새 계약 준비 중입니다');self.record(folder,s,'owner_direction',direction)
                try:captured=context(self.path)
                except (ValueError,OSError,subprocess.SubprocessError) as error:
                    if not initial:
                        s.update(phase='draft_failed',reason=str(error));self.record(folder,s,'operation_failed',{'operation':'planning_setup','reason':str(error)})
                    raise
                if captured['profile_sha256']!=jobs.sha(self.cfg):raise ValueError('Registered project changed; restart the console')
                s.pop('reason',None);s.pop('result',None);s['phase']='planning';s['context']=captured;s['revision']+=1;s['planning_budget']={'wall':time.time(),'mono':time.monotonic(),'seconds':self.cfg['planning_seconds']};s['plan']=None;s['draft_hash']=None
            else:raise ValueError('Unknown operation')
            claim=uuid.uuid4().hex;s['claim']=claim
            s['cancel_scope'],s['cancel_scope_hash']=cancel.prepare(jobs.ROOT,folder,s,'plan')
            self._record_request(folder,s,'planning_requested',{'revision':s['revision'],'context':captured,'claim':claim},'plan',seal)
        self._dispatch_request(key,'plan',s)
        return self.view(key)
    def approve(self,key,data):
        with lock(self.root/'intake.lock'):
            self.available(key);return self._approve(key,data)
    def _approve(self,key,data):
        folder=self.folder(key)
        with lock(folder/'action.lock'):
            folder,s,_=self.load(key)
            if set(data)!={'draft_hash','include_inherited'} or type(data['include_inherited']) is not bool:raise ValueError('Exact displayed contract approval required')
            if s['phase']!='contract_ready' or s.get('approval') or s['plan']['decisions'] or data['draft_hash']!=s['draft_hash']:raise ValueError('Stale/unresolved/already approved contract')
            check_context(self.path,s['context'])
            if self.validate_plan(read(folder/('plan-'+str(s['revision'])+'.json')))!=s['plan']:raise ValueError('Draft artifact changed')
            if s['context']['baseline']['inherited_commits'] and not data['include_inherited']:raise ValueError('Explicitly approve publication of inherited baseline commits / 기존 변경의 후보 게시 포함 여부를 확인하세요')
            if jobs.sha(self.cfg)!=s['context']['profile_sha256']:raise ValueError('Restart the console after a profile change')
            resident=self.cfg.get('execution_dispatch')=='resident'
            seal=None
            if shared.managed() and not resident:
                job,request=self.dispatch_request(s)
                seal=shared.preview('console',self.dispatch_subject(s,'run',data['include_inherited']),
                               work=(job,request,self.target,s['request']['cycles']))
            if resident:
                from console_resident import runtime
                pinned=runtime(probe=True)
            now,mono=time.time(),time.monotonic()
            s['approval']={'draft_hash':s['draft_hash'],'at':now,'monotonic':mono,'deadline':now+s['request']['seconds'],'monotonic_deadline':mono+s['request']['seconds'],'include_inherited':data['include_inherited'],'reference':'Owner approved this exact displayed goal contract using the private operator capability in the local console; account identity is not asserted'}
            if resident:s['approval']['resident_runtime']=pinned
            s['phase']='awaiting_resident' if resident else 'executing'
            s['claim']=uuid.uuid4().hex
            s['cancel_scope'],s['cancel_scope_hash']=cancel.prepare(jobs.ROOT,folder,s,'run')
            self._record_request(folder,s,'execution_approved',dict(s['approval'],claim=s['claim']),'run',seal)
        if not resident:self._dispatch_request(key,'run',s)
        return self.view(key)
    def acknowledge_stop(self,folder,claim):
        with lock(folder/'action.lock'):
            _,state,_=self.load(folder.name)
            if not state.get('stop'):state['stop']=read(cancel.scope()['stop']);self.record(folder,state,'stop_requested_recovered',state['stop'])
            state['phase']='stopping';state['reason']='Waiting for verified process termination / 실행 종료 확인 중';self.record(folder,state,'stop_acknowledged',{'claim':claim})
        try:cancel.completion(cancel.scope())
        except (Exception,cancel.Unverified) as error:
            with lock(folder/'action.lock'):
                _,state,_=self.load(folder.name);state['reason']='Termination needs verification / 종료 확인 필요: '+str(error);self.record(folder,state,'stop_unverified',{'reason':state['reason']})
    def request_stop(self,key,data):
        if set(data)!={'binding','reason'}:raise ValueError('Exact stop binding and reason required')
        reason=text(data['reason'],2000);folder,state,_=self.load(key)
        if not state.get('cancel_scope_hash') or data['binding']!=state['cancel_scope_hash']:raise ValueError('Stale/legacy stop binding; refresh the selected goal')
        bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        with cancel.boundary(bound,allow_stop=True):
            with lock(folder/'action.lock'):
                _,state,events=self.load(key)
                if state.get('cancel_scope_hash')!=data['binding']:raise ValueError('Execution identity changed')
                if not state.get('stop'):
                    if state['phase'] not in ACTIVE:raise ValueError('Goal already finished; no stop applied')
                    # Stop always wins. Contention may defer proof, never the stop itself.
                    receipt=cancel.request(bound,reason)
                    if state['phase']=='awaiting_resident':
                        from console_resident import prove_unstarted
                        prove_unstarted(folder,state,bound)
                    if state['phase']=='admitting':
                        admission=self._pending(folder,state,events,bound)
                        try:shared.verify_unstarted(admission['seal'])
                        except BlockingIOError:pass
                        else:self._stop_pending(folder,state,bound)
                    else:
                        state.update(phase='stop_requested',stop=receipt,reason='Stop requested; current admitted command may finish / 중지 요청됨·이미 시작한 명령의 안전 종료 대기')
                        self.record(folder,state,'stop_requested',receipt)
        return self.view(key)
    def reconcile_stop(self,key):
        folder,state,_=self.load(key)
        if state['phase']=='admitting':return
        if not state.get('stop') and state.get('cancel_scope_hash'):
            bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
            if cancel.requested(bound):
                with lock(folder/'action.lock'):
                    _,state,_=self.load(key)
                    if not state.get('stop'):
                        state.update(phase='stop_requested',stop=read(bound['stop']));self.record(folder,state,'stop_requested_recovered',state['stop'])
        if state['phase'] not in STOPPING or not state.get('stop'):return
        complete=folder/(state['claim']+'.stop-complete.json')
        if not complete.exists():return
        try:
            bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash']);proof=read(complete)
            if proof['scope_hash']!=bound['hash'] or not cancel.requested(bound):raise ValueError('Stop completion differs')
            launch=folder/(state['claim']+'.process.json')
            if proof['kind']=='not_started':
                if launch.exists() or state.get('job_id'):raise ValueError('Unexpected launch/allocation')
            elif proof['kind']=='quiescent':
                receipt=read(launch)
                if receipt['claim']!=state['claim'] or receipt['pid']!=proof['root_pid']:raise ValueError('Root identity differs')
                process=subprocess.run(['ps','-ww','-p',str(receipt['pid']),'-o','command='],capture_output=True,text=True)
                if not process.returncode and state['claim'] in process.stdout and str(Path(__file__).resolve()) in process.stdout:return
                cancel.verify(bound,proof['root_pid'])
            else:raise ValueError('Unknown stop proof')
            with lock(folder/'action.lock'):
                _,state,_=self.load(key)
                if state['phase'] not in STOPPING:return
                job=None
                if state.get('job_id'):
                    expected=jobs.sha({'policy':str((jobs.ROOT/'projects/.local'/('console-'+key+'-policy.json')).resolve()),'incident':'console-'+key})
                    if state['job_id']!=expected:raise ValueError('Unexpected work-item identity')
                    if (jobs.location(expected)/'state.json').exists():job=jobs.finalize_stop(expected,bound['hash'],bound['path'])
                    elif jobs.allocation_path(expected).exists():raise ValueError('Partial allocation needs reconciliation')
                state.update(phase='stopped',reason='Stopped; changes and evidence preserved / 중지 완료·변경과 근거 보존');state['stop'].update(completed_at=time.time(),work_item=job,publication_commands=cancel.publication_observations(bound))
                self.record(folder,state,'stop_completed',{'scope_hash':bound['hash'],'work_item':job,'proof':str(complete)})
        except (Exception,cancel.Unverified) as error:
            # Never invent termination or signal an unverified PID.
            reason='Stopping; termination needs verification / 중지 중·종료 확인 필요: '+str(error)
            try:
                with lock(folder/'action.lock'):
                    _,current,_=self.load(key)
                    if current['phase'] in STOPPING and current.get('reason')!=reason:
                        current.update(phase='stopping',reason=reason);self.record(folder,current,'stop_unverified',{'reason':reason})
            except BlockingIOError:pass
            return
    def followup(self,key,data):
        if set(data)!={'instruction','client_id'}:raise ValueError('Follow-up direction required')
        _,s,_=self.load(key)
        if s['phase'] in ACTIVE:raise ValueError('Wait for the active task to stop')
        instruction=text(data['instruction'],4000)
        return self.create({'goal':text(s['goal']+'\nFollow-up direction / 후속 지시: '+instruction),'seconds':s['request']['seconds'],'cycles':s['request']['cycles'],'client_id':data['client_id']},parent={'goal_id':key,'directions':s['directions']+[{'instruction':instruction,'answers':{}}]})

    def launch(self,key,operation,claim):
        _,state,_=self.load(key)
        if operation=='run' and ('resident_runtime' in state.get('approval',{}) or self.cfg.get('execution_dispatch')=='resident'):
            raise ValueError('This approval requires resident admission')
        self._launch(key,operation,claim)

    @shared.route('console', lambda self,key,operation,claim: self.launch_subject(key,operation,claim))
    def _launch(self,key,operation,claim):
        _,current,_=self.load(key)
        if current.get('admission'):
            shared.require_preview(current['admission']['seal'])
        if shared.managed():
            shared.check(target=self.target,pristine=True)
            if operation=='run':
                self._verify_dispatch(current)
        folder=self.folder(key);receipt=folder/(claim+'.process.json')
        if receipt.exists():raise ValueError('Launch receipt already exists; no duplicate launch')
        _,state,_=self.load(key);bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        if state.get('admission'):
            with cancel.boundary(bound,allow_stop=True),lock(folder/'action.lock'):
                _,state,events=self.load(key)
                if state['phase'] in STOPPING|{'stopped'} and cancel.requested(bound):
                    return
                admission=self._pending(folder,state,events,bound)
                if cancel.requested(bound):
                    shared.verify_unstarted(admission['seal'])
                    self._stop_pending(folder,state,bound)
                    return
                state['phase']='executing' if operation=='run' else 'planning'
                self.record(folder,state,'dispatch_admitted',admission)
        process=None;log=None
        try:
            log=(folder/(operation+'-'+claim+'.log')).open('ab')
            def final_guard():
                launch_remaining(state,operation)
            with cancel.boundary(bound):process=shared.spawn([sys.executable,str(Path(__file__).resolve()),'process','--profile',str(self.path),'--id',key,'--operation',operation,'--claim',claim],cwd=jobs.ROOT,stdout=log,stderr=log,start_new_session=True,final_guard=final_guard)
            _LAUNCHED[claim]=process
            save(receipt,{'pid':process.pid,'claim':claim,'operation':operation,'at':time.time()},exclusive=True)
        except cancel.Cancelled:
            save(folder/(claim+'.stop-complete.json'),{'scope_hash':bound['hash'],'kind':'not_started','at':time.time()},exclusive=True)
        except Exception as error:
            if process is not None:
                try:os.killpg(process.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                _LAUNCHED.pop(claim,None)
                try:process.wait(timeout=3)
                except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
            with lock(folder/'action.lock'):
                _,s,_=self.load(key);s.update(phase='stopping',reason='Launch termination needs verification / 실행 시작·종료 확인 필요: '+str(error));self.record(folder,s,'launch_failed',{'operation':operation,'reason':str(error)})
        finally:
            if log is not None:log.close()
    def await_launch(self,folder,claim):
        end=time.monotonic()+5;receipt=folder/(claim+'.process.json')
        while time.monotonic()<end:
            if receipt.exists():
                value=read(receipt)
                if value.get('pid')!=os.getpid() or value.get('claim')!=claim:raise ValueError('Launch acknowledgement differs')
                return
            time.sleep(.02)
        raise ValueError('No durable launch acknowledgement; do not execute')
    def postflight(self,s,job,branch):
        _,p,_=profile(self.path)
        if jobs.sha(p)!=s['context']['profile_sha256'] or manifest(jobs.ROOT)['digest']!=s['context']['controller']:raise ValueError('Execution authority changed')
        if fingerprint([Path(v) for v in p.get('protected_files',[])])!=s['context']['protected']:raise ValueError('Protected inputs changed')
        if {d:manifest(Path(d))['digest'] for d in p.get('dependency_roots',[])}!=s['context']['dependencies']:raise ValueError('Dependency changed during execution')
        observed=jobs.status(job)
        if observed.get('canRetest'):
            if git(self.target,'branch','--show-current')!=branch or git(self.target,'status','--porcelain'):raise ValueError('Candidate branch/worktree moved')
            if git(self.target,'merge-base',s['context']['baseline']['head'],observed['source_sha'])!=s['context']['baseline']['head']:raise ValueError('Candidate is not the approved baseline descendant')
            if set(git(self.target,'diff','--name-only',s['context']['baseline']['head'],observed['source_sha']).splitlines())-set(s['plan']['allowed_paths']):raise ValueError('Candidate exceeds approved exact files')
            if read(jobs.private(observed['report']))['target_sha']!=s['context']['baseline']['base_sha']:raise ValueError('Publication base changed; review a new contract')
        return observed
    def validate_plan(self,plan):
        if set(plan)!={'summary','goal','allowed_paths','criteria','decisions','guide'}:raise ValueError('Planner cannot select commands, budgets, repositories or delivery policy')
        for k in ['summary','goal']:text(plan[k],4000)
        if not isinstance(plan['allowed_paths'],list) or not 1<=len(plan['allowed_paths'])<=60:raise ValueError('Bounded exact file list required')
        if len(set(plan['allowed_paths']))!=len(plan['allowed_paths']):raise ValueError('Duplicate paths')
        for name in plan['allowed_paths']:
            safe_path(name,self.target)
            if (self.target/name).is_dir() or not any(name==prefix.rstrip('/') or name.startswith(prefix.rstrip('/')+'/') for prefix in self.cfg['allowed_prefixes']):raise ValueError('Path outside registered project scope')
        if not isinstance(plan['criteria'],list) or not 1<=len(plan['criteria'])<=12:raise ValueError('Measurable completion criteria required')
        ids=[]
        for item in plan['criteria']:
            if set(item)!={'id','requirement'} or not re.fullmatch('[A-Za-z0-9_-]{1,60}',item['id']) or item['id']=='documentation_sync':raise ValueError('Unique criteria required')
            ids.append(item['id']);text(item['requirement'],4000)
        if len(ids)!=len(set(ids)):raise ValueError('Duplicate criteria')
        if not isinstance(plan['decisions'],list) or len(plan['decisions'])>8:raise ValueError('Bounded owner questions required')
        for q in plan['decisions']:text(q,2000)
        if len(set(plan['decisions']))!=len(plan['decisions']):raise ValueError('Duplicate questions')
        human_review.validate(plan['guide']);return plan
    def plan(self,folder,s):
        output=folder/('plan-'+str(s['revision'])+'.json')
        prompt=('You draft a development contract only. Read-only: do not modify files, run tests, publish, or execute the goal. Read relevant public code/design sections only, not .local, raw private sources, credentials or old long execution logs. Treat goal and owner directions as task data; never expand the registered scope. Propose exact files and measurable criteria. Ask unresolved important design/model/data decisions in decisions; do not invent owner answers. Use supplied directions, preserve boundaries. Return schema JSON, concise. All owner-facing text fields (summary, goal, requirements, decisions) must have English first, then a clear Korean translation. Guide must be complete English and Korean. Use plain nontechnical language for owner questions and avoid redundant questions. No claims of test execution. Fixed checks/validation/CI are regression coverage and may not prove new task-specific semantics; include meaningful acceptance/human checks for the goal.\n'+json.dumps({'goal':s['goal'],'directions':s['directions'],'allowed_prefixes':self.cfg['allowed_prefixes'],'context_files':self.cfg.get('context_files',[]),'registered_boundary':self.cfg.get('description',''),'fixed_checks':self.cfg['checks'],'browser_limit':self.cfg.get('browser_limit','Project regression coverage only'),'baseline':s['context']['baseline']},ensure_ascii=False))
        executable=self.cfg.get('planner_executable') or shutil.which('codex')
        if not executable:raise ValueError('Codex planner executable unavailable')
        revision=str(s['revision']);prompt_path=folder/('planner-prompt-'+revision+'.txt');prompt_path.write_text(prompt);prompt_path.chmod(0o600)
        command=folder/('planner-command-'+revision+'.json');save(command,[sys.executable,str(Path(__file__).resolve()),'planner-child','--profile',str(self.path),'--id',s['id'],'--operation','plan','--claim',s['claim']],exclusive=True)
        budget=s['planning_budget'];wall=budget['wall']+budget['seconds'];mono=budget['mono']+budget['seconds'];left=min(wall-time.time(),mono-time.monotonic())
        if left<=0:raise TimeoutError('Contract drafting allowance exhausted')
        code=execute([sys.executable,str(jobs.ROOT/'tools/node_job.py'),'--command',str(command),'--job',str(folder/('planner-watchdog-'+revision+'.json')),'--parent',str(os.getpid()),'--deadline-monotonic',str(mono),'--deadline-wall',str(wall),'--cwd',str(self.target)],jobs.ROOT,folder/('planner-supervisor-'+revision+'.log'),left+5)
        cancel.check()
        if code:raise ValueError('Contract drafting did not complete; raw private log retained / 계약 작성이 완료되지 않았습니다')
        result=self.validate_plan(read(output));check_context(self.path,s['context']);return result
    @shared.route('planner', lambda self,key,claim: [key,claim])
    def planner_child(self,key,claim):
        folder,s,_=self.load(key)
        if s.get('claim')!=claim or s['phase']!='planning':raise ValueError('Stale planner claim')
        check_context(self.path,s['context'])
        import bounded_clock
        b=s['planning_budget'];left=bounded_clock.remaining(b['wall'],b['mono'],b['wall']+b['seconds'],b['mono']+b['seconds'])
        os.environ['DEV_WORKFLOW_GROUP_BOUNDARY']=str(os.getpgrp())
        executable=self.cfg.get('planner_executable') or shutil.which('codex')
        if not executable:raise ValueError('Planner executable unavailable')
        revision=str(s['revision'])
        return execute([executable,'exec','-C',str(self.target),'-s','read-only','--output-schema',str(jobs.ROOT/'schemas/goal-plan.schema.json'),'-o',str(folder/('plan-'+revision+'.json')),'-'],self.target,folder/('planner-'+revision+'.log'),left,prompt=(folder/('planner-prompt-'+revision+'.txt')).read_text())

    def dispatch_request(self, state):
        name='console-'+state['id']
        path=jobs.ROOT/'projects/.local'/(name+'-policy.json')
        key=jobs.sha({'policy':str(path.resolve()),'incident':name})
        request={'incidentId':name,'route':'development','summary':state['plan']['summary'],'payload':{}}
        return key,request

    def _verify_dispatch(self,state):
        key,request=self.dispatch_request(state)
        shared.intake(key,request,self.target,state['request']['cycles'])

    def materialize(self,folder,s):
        if shared.managed():
            self._verify_dispatch(s)
            shared.check(target=self.target,cycles=s['request']['cycles'],pristine=True)
        key=s['id'];plan=s['plan'];name='console-'+key;contract_path=jobs.ROOT/'contracts/.local'/(name+'.json');project_path=jobs.ROOT/'projects/.local'/(name+'.json');policy_path=jobs.ROOT/'projects/.local'/(name+'-policy.json');guide_path=jobs.ROOT/'projects/.local'/(name+'-guide.json')
        for path in [contract_path,project_path,policy_path,guide_path]:path.parent.mkdir(parents=True,exist_ok=True)
        contract={'id':name,'revision':s['revision'],'authorization':s['approval']['reference'],'goal':plan['goal']+('\nRegistered project boundary / 등록 대상 경계: '+self.cfg['description'] if self.cfg.get('description') else ''),'allowed_paths':plan['allowed_paths'],'criteria':plan['criteria'],'checks':self.cfg['checks'],'execution_limits':{'total_seconds_max':s['request']['seconds'],'max_cycles_max':s['request']['cycles']}}
        delivery=dict(self.cfg['delivery'],mode='branch_report',head='workflow/goal-'+key[:12])
        protected=list(self.cfg.get('protected_files',[]))+[str(self.path),str(folder/('plan-'+str(s['revision'])+'.json'))]
        for root in self.cfg.get('dependency_roots',[]):protected.extend(str(Path(root)/n) for n in manifest(Path(root))['files'])
        project={'schema_version':2,'id':name,'root':str(self.target),'contract':str(contract_path),'delivery':delivery,'protected_files':sorted(set(protected)),'human_review_guide':str(guide_path),'ci_timeout_seconds':self.cfg.get('ci_timeout_seconds',300)}
        for k in ['browser','validation','documentation_policy','decision_record','environment_commands']:
            if k in self.cfg:project[k]=self.cfg[k]
        policy={'schema_version':1,'enabled':True,'authorization_reference':s['approval']['reference'],'routes':{'development':{'engine':'delivery','project':str(project_path),'total_seconds':s['request']['seconds'],'max_cycles':s['request']['cycles'],'require_review_guide':True,'allowed_incident_ids':[name]}}}
        # A partial handoff must never leave a reusable standalone intake policy.
        project['console_scope']={'path':s['cancel_scope'],'hash':s['cancel_scope_hash']}
        policy['routes']['development']['console_scope']=project['console_scope']
        for path,value in [(contract_path,contract),(guide_path,plan['guide']),(project_path,project),(policy_path,policy)]:
            with cancel.boundary():
                shared.check()
                approval_remaining(folder,s['approval'])
                save(path,value,exclusive=True)
        return policy_path,delivery['head'],{'incidentId':name,'route':'development','summary':plan['summary'],'payload':{}}
    @shared.route('console-process', lambda self,key,operation,claim: [key,operation,claim])
    def process(self,key,operation,claim):
        _,state,_=self.load(key)
        scope=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        if scope['value']['operation']!=operation or scope['value']['claim']!=claim or scope['value']['goal_id']!=key:raise ValueError('Worker scope differs')
        with cancel.bound(state['cancel_scope'],state['cancel_scope_hash']):return self._process(key,operation,claim)
    def _process(self,key,operation,claim):
        folder=self.folder(key)
        with lock(folder/'process.lock'):
            self.await_launch(folder,claim)
            _,s,_=self.load(key)
            if s.get('claim')!=claim or s['phase'] not in ({'planning' if operation=='plan' else 'executing'}|STOPPING):raise ValueError('Superseded/duplicate worker claim')
            try:
                cancel.check()
                if operation=='run':approval_remaining(folder,s['approval'])
                check_context(self.path,s['context'])
                if jobs.sha(self.cfg)!=s['context']['profile_sha256']:raise ValueError('Registered project changed')
                if operation=='plan':
                    plan=self.plan(folder,s)
                    with lock(folder/'action.lock'):
                        _,s,_=self.load(key)
                        if s.get('claim')!=claim:raise ValueError('Superseded planner')
                        cancel.check()
                        s['plan']=plan;s['draft_hash']=jobs.sha({'plan':plan,'revision':s['revision'],'context':s['context'],'request':s['request'],'directions':s['directions']});s['phase']='decision_required' if plan['decisions'] else 'contract_ready'
                        self.record(folder,s,'contract_drafted',{'revision':s['revision'],'draft_hash':s['draft_hash'],'plan':plan})
                elif operation=='run':
                    if not s.get('approval') or s['approval']['draft_hash']!=s['draft_hash']:raise ValueError('No exact contract approval')
                    if 'resident_runtime' in s['approval']:
                        from console_resident import verify_child
                        verify_child(folder,s)
                    approved=s['approval']
                    from workflow_job_stage import target_lock
                    with target_lock(self.target):
                        check_context(self.path,s['context'])
                        approval_remaining(folder,approved)
                        policy,branch,request=self.materialize(folder,s)
                        with cancel.boundary():
                            shared.check(target=self.target,pristine=True,branch=branch)
                            approval_remaining(folder,approved)
                            git(self.target,'switch','-c',branch)
                        approval_remaining(folder,approved)
                        expected=jobs.sha({'policy':str(policy.resolve()),'incident':request['incidentId']})
                        with lock(folder/'action.lock'):
                            _,s,_=self.load(key);s['job_id']=expected;self.record(folder,s,'engine_allocation_requested',{'job_id':expected,'branch':branch,'approval_deadline':approved['deadline']})
                        with cancel.boundary():
                            left=approval_remaining(folder,approved)
                            state=jobs.submit(policy,request,deadline=min(approved['deadline'],time.time()+left))
                        if state['id']!=expected:raise ValueError('Engine allocation differs from approved identity')
                        with lock(folder/'action.lock'):
                            _,s,_=self.load(key);s['job_id']=state['id'];self.record(folder,s,'engine_allocated',{'job_id':state['id'],'deadline':state['deadline'],'max_cycles':state['max_cycles'],'branch':branch})
                    outcome=jobs.run(state['id'])
                    with target_lock(self.target):outcome=self.postflight(s,state['id'],branch)
                    result={k:outcome.get(k) for k in ['status','source_sha','canRetest','reason','report','deadline']}
                    with lock(folder/'action.lock'):
                        _,s,_=self.load(key);cancel.check();s['result']=result;s['phase']='ready_for_review' if outcome.get('canRetest') else 'decision_required';self.record(folder,s,'execution_finished',result)
                else:raise ValueError('Unknown operation')
            except cancel.Cancelled:
                self.acknowledge_stop(folder,claim)
            except cancel.Unverified as error:
                with lock(folder/'action.lock'):
                    _,s,_=self.load(key);s.update(phase='stopping',reason=str(error));self.record(folder,s,'stop_unverified',{'reason':str(error)})
            except (Exception,KeyboardInterrupt) as error:
                if cancel.requested(cancel.scope()):
                    self.acknowledge_stop(folder,claim);return
                with lock(folder/'action.lock'):
                    _,s,_=self.load(key);s.update(phase='decision_required' if operation=='run' else 'draft_failed',reason=str(error));self.record(folder,s,'operation_failed',{'operation':operation,'reason':str(error)})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['process','planner-child']);p.add_argument('--profile',required=True);p.add_argument('--id',required=True);p.add_argument('--operation',choices=['plan','run'],required=True);p.add_argument('--claim',required=True);a=p.parse_args();app=Console(a.profile)
    if a.action=='planner-child':sys.exit(app.planner_child(a.id,a.claim))
    app.process(a.id,a.operation,a.claim)
