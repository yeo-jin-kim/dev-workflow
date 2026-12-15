"""Claim-bound cooperative stop gates; never signal a PID supplied by a caller."""
import shared_dispatch as shared
import contextlib,fcntl,hashlib,json,os,re,subprocess,threading,time,uuid
from pathlib import Path
ENV='DEV_WORKFLOW_CANCEL_SCOPE'
_local=threading.local()
class Cancelled(BaseException):pass
class Unverified(BaseException):pass

def sha(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def save(path,value,exclusive=False):
    from review_intake import durable
    durable(Path(path),value,exclusive=exclusive)
def prepare(root,folder,state,operation):
    claim=state['claim'];path=folder/(claim+'.scope.json')
    value={'version':1,'root':str(root),'goal_id':state['id'],'profile':state['profile_path'],'claim':claim,'revision':state['revision'],'draft_hash':state.get('draft_hash'),'operation':operation}
    if operation=='run' and state.get('approval'):
        value['console_deadlines']=[state['approval']['deadline'],state['approval']['monotonic_deadline']]
        if 'resident_runtime' in state['approval']:
            value['resident_approval']=sha(state['approval'])
    save(path,value,exclusive=True);return str(path),sha(value)
def scope(path=None,expected=None):
    if path is None:
        encoded=os.environ.get(ENV)
        if not encoded:return None
        try:binding=json.loads(encoded);path,expected=binding['path'],binding['hash']
        except Exception as error:raise Unverified('Invalid cancellation binding') from error
    try:
        path=Path(path)
        if path.is_symlink():raise ValueError('Symlink scope')
        value=read(path);folder=path.parent
        if sha(value)!=expected or folder.name!=value['goal_id'] or path.name!=value['claim']+'.scope.json' or folder.parent.name!='development-console' or folder.parent.parent.name!='.local' or str(folder.parents[2])!=value['root']:raise ValueError('Scope identity changed')
        if not re.fullmatch('[a-f0-9]{32}',value['claim']) or not re.fullmatch('[a-f0-9]{32}',value['goal_id']):raise ValueError('Invalid claim')
        return {'path':path,'hash':expected,'value':value,'folder':folder,'stop':folder/(value['claim']+'.stop.json'),'lock':folder/(value['claim']+'.boundary.lock'),'ledger':folder/(value['claim']+'.processes')}
    except Exception as error:raise Unverified('Cancellation scope needs verification: '+str(error)) from error
@contextlib.contextmanager
def bound(path,expected):
    prior=os.environ.get(ENV);scope(path,expected);os.environ[ENV]=json.dumps({'path':str(path),'hash':expected})
    try:yield
    finally:
        if prior is None:os.environ.pop(ENV,None)
        else:os.environ[ENV]=prior

def requested(s):
    if not s or not s['stop'].exists():return False
    try:
        if read(s['stop'])['scope_hash']!=s['hash']:raise ValueError('Stop belongs to another scope')
    except Exception as error:raise Unverified('Stop receipt needs verification') from error
    return True

def check():
    if requested(scope()):raise Cancelled('Owner requested stop; no next action / 사용자 중지 요청·다음 동작 차단')
@contextlib.contextmanager
def boundary(s=None,allow_stop=False):
    s=scope() if s is None else s
    if not s:yield;return
    key=(os.getpid(),str(s['lock']));stack=getattr(_local,'stack',[])
    if key in stack:
        if not allow_stop and requested(s):raise Cancelled('Stop requested')
        yield;return
    with s['lock'].open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX);_local.stack=stack+[key]
        try:
            if not allow_stop and requested(s):raise Cancelled('Stop requested')
            yield
        finally:_local.stack=stack

def request(s,reason):
    # Caller holds boundary then goal action lock. First durable request wins.
    if requested(s):return read(s['stop'])
    value={'scope_hash':s['hash'],'at':time.time(),'reason':reason};save(s['stop'],value,exclusive=True);return value

def start(argv,**kwargs):
    """Admission and actual spawn are ordered against durable stop acceptance."""
    s=scope()
    with boundary(s):
        if not s:return shared.spawn(argv,**kwargs),None
        s['ledger'].mkdir(exist_ok=True,mode=0o700);path=s['ledger']/(uuid.uuid4().hex+'.json')
        record={'scope_hash':s['hash'],'kind':'command','status':'admitting','argv':list(map(str,argv)),'parent':os.getpid(),'at':time.time()};save(path,record,exclusive=True)
        if not kwargs.get('start_new_session'):
            record['group_owner']={'kind':'root','pgid':os.getpgrp()}
            for entry in s['ledger'].glob('watchdog-*.json'):
                registration=read(entry);w=read(registration['job'])
                if registration.get('scope_hash')==s['hash'] and w.get('scope_hash')==s['hash'] and w.get('status')=='running' and w.get('pgid')==os.getpgrp():
                    record['group_owner']={'kind':'watchdog','job':registration['job'],'pgid':w['pgid'],'watchdog':w['watchdog']};break
        try:process=shared.spawn(argv,**kwargs)
        except BaseException:
            record.update(status='launch_unverified');save(path,record);raise
        record.update(status='running',pid=process.pid,pgid=process.pid if kwargs.get('start_new_session') else os.getpgrp(),session=bool(kwargs.get('start_new_session')));save(path,record)
        return process,(path,record)
def finished(receipt,process):
    if receipt:
        path,record=receipt;record.update(status='finished',returncode=process.returncode,ended_at=time.time());save(path,record)
def capture(argv,root,timeout=30):
    process,receipt=start(argv,cwd=root,stdout=subprocess.PIPE,text=True)
    try:out,_=process.communicate(timeout=timeout)
    except BaseException:
        # No cancellation signal: preserve the original synchronous timeout policy.
        process.kill();process.wait()
        if receipt:
            path,record=receipt;record.update(status='interrupted',returncode=process.returncode,ended_at=time.time());save(path,record)
        raise
    finished(receipt,process)
    if process.returncode:raise subprocess.CalledProcessError(process.returncode,argv,output=out)
    return out.strip()
def group_members(pgid,exclude=()):
    output=subprocess.check_output(['ps','-axo','pid=,pgid=,stat='],text=True,timeout=5,start_new_session=True)
    return [int(parts[0]) for line in output.splitlines() if len(parts:=line.split())>=3 and int(parts[1])==pgid and int(parts[0]) not in exclude and not parts[2].startswith('Z')]
def require_owned_group():
    s=scope()
    if not s:return
    pgid=os.getpgrp()
    if os.getsid(0)!=pgid:raise Unverified('Shared group is not a dedicated managed session')
    until=time.monotonic()+2
    while True:
        for path in s['ledger'].glob('*.json'):
            r=read(path)
            if r.get('kind')!='watchdog' or r.get('scope_hash')!=s['hash']:continue
            try:w=read(r['job'])
            except FileNotFoundError:continue
            if w.get('scope_hash')==s['hash'] and w.get('status')=='running' and w.get('pgid')==pgid:return
        if time.monotonic()>=until:raise Unverified('No owning watchdog receipt for shared group')
        check();time.sleep(.01)

def watchdog(job):
    s=scope()
    if not s:return None
    s['ledger'].mkdir(exist_ok=True,mode=0o700);path=s['ledger']/('watchdog-'+sha(str(Path(job).resolve()))+'.json');save(path,{'kind':'watchdog','scope_hash':s['hash'],'job':str(Path(job).resolve())},exclusive=True);return s['hash']
def verify(s,root_pid,exclude_root=False):
    """Every malformed/missing acknowledgement fails closed at the control layer."""
    try:return _verify(s,root_pid,exclude_root)
    except Unverified:raise
    except Exception as error:raise Unverified('Termination proof invalid: '+str(error)) from error

def _verify(s,root_pid,exclude_root=False):
    if type(root_pid) is not int or root_pid<=0:raise Unverified('Invalid root identity')
    if exclude_root:
        if root_pid!=os.getpid():raise Unverified('Cannot exclude another root process')
    else:
        observed=subprocess.run(['ps','-p',str(root_pid),'-o','stat='],capture_output=True,text=True,timeout=5,start_new_session=True)
        if observed.returncode not in (0,1):raise Unverified('Root liveness inspection failed')
        if observed.returncode==0 and any(line.strip() and not line.strip().startswith('Z') for line in observed.stdout.splitlines()):raise Unverified('Root PID still live or reused; termination needs verification')
    if group_members(root_pid,(root_pid,) if exclude_root else ()):raise Unverified('Root process group termination unverified')
    # The root group was checked above, with only this acknowledging root excluded.
    records=[read(path) for path in s['ledger'].glob('*.json')];terminated_groups={root_pid};watchdog_proofs={}
    for r in records:
        if r['scope_hash']!=s['hash']:raise Unverified('Foreign process receipt')
        if r.get('kind') not in {'watchdog','command'}:raise Unverified('Unknown process receipt kind')
        if r['kind']=='command':
            if not isinstance(r.get('argv'),list) or not r['argv'] or not all(isinstance(a,str) for a in r['argv']):raise Unverified('Invalid command argv')
            if any(type(r.get(k)) is not int or r[k]<=0 for k in ('pid','pgid','parent')) or type(r.get('session')) is not bool:raise Unverified('Invalid command ownership receipt')
            if r.get('status')=='finished' and (type(r.get('returncode')) is not int or not isinstance(r.get('ended_at'),(int,float))):raise Unverified('Invalid command completion receipt')
        if r['kind']=='watchdog':
            w=read(r['job'])
            if w.get('scope_hash')!=s['hash'] or w.get('status')!='finished' or w.get('group_quiescent') is not True:raise Unverified('Watchdog termination unverified')
            if 'pgid' not in w or (w['pgid'] is not None and (type(w['pgid']) is not int or w['pgid']<=0)) or type(w.get('returncode')) is not int or not isinstance(w.get('ended_at'),(int,float)):raise Unverified('Incomplete watchdog completion receipt')
            if w.get('pgid'):
                if group_members(w['pgid']):raise Unverified('Controlled worker group still active')
                if type(w.get('watchdog')) is not int or type(w.get('pid')) is not int or w['pid']!=w['pgid']:raise Unverified('Invalid watchdog ownership')
                terminated_groups.add(w['pgid']);watchdog_proofs[r['job']]=w
    for r in records:
        if r['kind']!='command':continue
        if not r.get('session'):
            owner=r.get('group_owner',{})
            if owner.get('kind')=='root':
                if owner.get('pgid')!=root_pid or r['pgid']!=root_pid:raise Unverified('Command root ownership differs')
            elif owner.get('kind')=='watchdog':
                w=watchdog_proofs.get(owner.get('job'),{})
                if not w or owner.get('pgid')!=r['pgid'] or w.get('pgid')!=r['pgid'] or owner.get('watchdog')!=w.get('watchdog'):raise Unverified('Command watchdog ownership differs')
            else:raise Unverified('Shared command owner missing')
        if r['status']!='finished':
            # A deadline may kill a worker before its finally block. Keep its raw
            # incomplete receipt; only the owning watchdog's group proof closes it.
            if r['status'] in {'running','interrupted'} and not r.get('session') and r.get('pgid') in terminated_groups:continue
            raise Unverified('Command completion unverified')
        if r.get('session'):
            if group_members(r['pgid']):raise Unverified('Owned supervisor group still active')
        elif r['pgid']!=root_pid and r['pgid'] not in terminated_groups:
            raise Unverified('Shared command has no verified owning group')

def completion(s):
    if os.getpid()!=os.getpgrp():raise Unverified('Root is not its verified session leader')
    with boundary(s,allow_stop=True):
        if not requested(s):raise Unverified('Durable stop request required')
        verify(s,os.getpid(),exclude_root=True)
        value={'scope_hash':s['hash'],'kind':'quiescent','root_pid':os.getpid(),'at':time.time()};save(s['folder']/(s['value']['claim']+'.stop-complete.json'),value,exclusive=True)

def publication_observations(s):
    result=[]
    for path in s['ledger'].glob('*.json'):
        r=read(path);argv=r.get('argv',[])
        if r.get('kind')=='command' and r.get('status')=='finished' and r.get('returncode')==0 and argv and Path(argv[0]).name=='git':
            index=1
            while index<len(argv) and argv[index].startswith('-'):
                index+=2 if argv[index] in {'-c','-C','--git-dir','--work-tree','--namespace','--config-env'} else 1
            if index<len(argv) and argv[index] in {'push','commit'}:result.append({'action':'git '+argv[index],'exit_code':0,'receipt':str(path)})
    return result
