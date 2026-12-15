"""One optional launch handoff. The existing console owns the entire job lifecycle."""
import shared_dispatch as shared
import os
import re
import subprocess
import sys
import time

import work_cancellation as cancel
import workflow_jobs as jobs
from development_console import Console, approval_remaining
from development_loop import lock
from review_intake import durable as save, strict_read as read


def runtime(probe=False):
    if sys.platform == 'darwin' and sys.version_info < (3, 10):
        raise ValueError('Resident console requires a shared macOS monotonic clock (Python 3.10+)')
    if probe:
        before = time.monotonic()
        try:
            child = float(subprocess.check_output(
                [sys.executable, '-I', '-c', 'import time; print(time.monotonic())'], timeout=5))
        except subprocess.SubprocessError as error:
            raise ValueError('Child clock probe failed') from error
        if not before <= child <= time.monotonic():
            raise ValueError('Child monotonic clock differs')
    return {'python': sys.executable, 'version': sys.version,
            'path_sha256': jobs.sha(os.environ.get('PATH', os.defpath))}


def validate_spec(spec):
    if (not isinstance(spec, dict) or set(spec) != {'profile', 'goal_id', 'claim', 'scope_sha256'}
            or not isinstance(spec['profile'], str) or not spec['profile']
            or any(not isinstance(spec[k], str) or not re.fullmatch('[a-f0-9]{32}', spec[k])
                   for k in ('goal_id', 'claim'))
            or not isinstance(spec['scope_sha256'], str) or not re.fullmatch('[a-f0-9]{64}', spec['scope_sha256'])):
        raise ValueError('One exact console goal binding required')


def ensure_unstarted(folder, state):
    if (state['phase'] != 'awaiting_resident' or state.get('resident') or state.get('job_id')
            or (folder/(state['claim']+'.process.json')).exists()):
        raise ValueError('Goal already admitted or ambiguous; no replay')


def prove_unstarted(folder, state, bound):
    ensure_unstarted(folder, state)
    complete = folder/(state['claim']+'.stop-complete.json')
    if not complete.exists():
        save(complete, {'scope_hash': bound['hash'], 'kind': 'not_started', 'at': time.time()}, exclusive=True)


def reconcile_wait(app, key, observed):
    bound = cancel.scope(observed['cancel_scope'], observed['cancel_scope_hash'])
    with cancel.boundary(bound, allow_stop=True):
        folder, state, _ = app.load(key)
        if state['phase'] != 'awaiting_resident':
            return
        ensure_unstarted(folder, state)
        if cancel.requested(bound):
            # Recover a durable stop even if the operator process died before journaling it.
            prove_unstarted(folder, state, bound)
            return
        try:
            approval_remaining(folder, state['approval'])
        except (ValueError, TimeoutError) as error:
            with lock(folder/'action.lock'):
                state.update(phase='decision_required', reason=str(error))
                app.record(folder, state, 'resident_wait_failed', {'reason': str(error)})


def verify_wait(app, state, folder, bound, record, seconds):
    ensure_unstarted(folder, state)
    approval = state['approval']
    scope = bound['value']
    draft = {k: state[k] for k in ('plan', 'revision', 'context', 'request', 'directions')}
    if (app.cfg.get('execution_dispatch') != 'resident' or jobs.sha(app.cfg) != state['context']['profile_sha256']
            or state['context']['controller'] != record['binding']['controller']
            or approval.get('resident_runtime') != runtime() or scope.get('resident_approval') != cancel.sha(approval)
            or scope['profile'] != str(app.path) or scope['operation'] != 'run'
            or scope['revision'] != state['revision'] or scope['draft_hash'] != state['draft_hash']
            or jobs.sha(draft) != approval['draft_hash'] or state['draft_hash'] != approval['draft_hash']
            or read(folder/('plan-'+str(state['revision'])+'.json')) != state['plan']):
        raise ValueError('Console approval, runtime or draft changed')
    if (approval['deadline'] > record['deadline']
            or approval['monotonic_deadline'] > record['created_monotonic'] + seconds):
        raise ValueError('Approval exceeds resident lifetime')
    approval_remaining(folder, approval)


def handoff(resident, record, *, admit=False):
    spec = resident.cfg['console_goal']
    app = Console(spec['profile'])
    key = spec['goal_id']
    folder, state, _ = app.load(key)
    if (state['id'] != key or state['claim'] != spec['claim']
            or state['cancel_scope_hash'] != spec['scope_sha256']):
        raise ValueError('Resident goal claim differs')
    try:
        bound = cancel.scope(state['cancel_scope'], spec['scope_sha256'])
        if bound['folder'] != folder or bound['value']['claim'] != spec['claim']:
            raise ValueError('Resident scope differs')
        with cancel.boundary(bound, allow_stop=True):
            with lock(folder/'action.lock'):
                _, current, _ = app.load(key)
                if current != state or cancel.requested(bound):
                    raise ValueError('Goal changed or stopped')
                verify_wait(app, state, folder, bound, record, resident.cfg['total_seconds'])
                if not admit:
                    return
                resident.require_activation()
                if not resident.guard():
                    raise ValueError('Resident stopped or expired')
                approval_remaining(folder, state['approval'])
                shared.check(target=app.target,pristine=True)
                if shared.managed():
                    shared.expected('console',app.dispatch_subject(state,'run'))
                    app._verify_dispatch(state)
                    approval_remaining(folder, state['approval'])
                # Journal before spawning. Another resident ID or a lost receipt cannot replay.
                state['resident'] = {'id': resident.cfg['id'], 'allocation': jobs.sha(record),
                                     'scope_sha256': bound['hash']}
                state['phase'] = 'executing'
                app.record(folder, state, 'resident_admitted', state['resident'])
                save(resident.folder/'console.dispatch.json', state['resident'], exclusive=True)
            app._launch(key, 'run', spec['claim'])
    except cancel.Unverified as error:
        raise ValueError(str(error)) from error


def verify_allocation(bound, job_id):
    scope = bound['value']
    folder, state, _ = Console(scope['profile']).load(scope['goal_id'])
    if (state['phase'] != 'executing' or state['claim'] != scope['claim']
            or state.get('job_id') != job_id or folder != bound['folder']):
        raise ValueError('Console no longer owns this allocation')
    verify_child(folder, state)
    approval_remaining(folder, state['approval'])


def verify_child(folder, state):
    bound = cancel.scope()
    if (state['resident']['scope_sha256'] != bound['hash']
            or bound['value']['resident_approval'] != cancel.sha(state['approval'])
            or state['approval']['resident_runtime'] != runtime()
            or read(folder/('plan-'+str(state['revision'])+'.json')) != state['plan']):
        raise ValueError('Resident handoff changed before execution')


if __name__ == '__main__':
    # A runtime comparison only. Never open a project, grant or execution journal.
    import json
    print(json.dumps(runtime(probe=True), indent=2))
