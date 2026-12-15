"""Managed delivery crash evidence. Only the original live parent can seal a result."""
import math
import os
from pathlib import Path

import shared_dispatch as dispatch
from review_intake import durable, sha, strict_read
from shared_journal import Root, _read
from work_cancellation import group_members


def deadline(state):
    # The outer call already checked the persistent clock watermark. Never
    # acquire its second lock under the admission lock.
    import bounded_clock
    bounded_clock.remaining(state['created_at'], state['created_monotonic'],
                            state['deadline'], state['deadline_monotonic'])


def archive(folder, state):
    # Snapshot the original ticket for read-only review after controller rotation.
    ticket = dispatch._file(dispatch._paths()[0])
    if sha(ticket) != state['shared_dispatch']:
        raise ValueError('Dispatch ticket changed at intake')
    durable(folder / 'ticket.json', ticket, exclusive=True)


def original(folder, state):
    ticket = _read(folder / 'ticket.json')
    if (state['recovery_version'] != 1 or sha(ticket) != state['shared_dispatch']
            or ticket['steps']['work'] != sha([state['id'], state['request_sha256']])):
        raise ValueError('Original work ticket differs')
    return ticket


def _publications(events, token):
    pending = last = None
    for event in events:
        kind, data = event['kind'], event['data']
        if data.get('receipt') != token:
            continue
        if kind == 'publication_intent':
            if pending or data['sequence'] != (last['sequence'] + 1 if last else 1):
                raise ValueError('Conflicting publication intent')
            pending = data
        elif kind == 'publication_confirmed':
            if not pending or data != dict(receipt=token, intent=sha(pending)):
                raise ValueError('Conflicting publication receipt')
            last, pending = pending, None
    return last, pending


def publication(publisher, head, actual, incomplete):
    if not dispatch.managed():
        return None
    ticket = dispatch._CURRENT.get()
    dispatch.check(target=publisher.root, branch=publisher.config['head'])
    with ticket.root._locked() as journal:
        last, pending = _publications(journal.events, ticket.token)
        if pending:
            raise ValueError('Unresolved remote operation, no replay')
        data = dict(receipt=ticket.token, seal=ticket.seal, pid=os.getpid(),
                    sequence=last['sequence'] + 1 if last else 1,
                    repository=publisher.config['repository'], branch=publisher.config['head'],
                    base=publisher.state['base_sha'], run=publisher.state['run_id'],
                    head=head, previous=actual, incomplete=incomplete)
        ticket.remaining()
        journal.append('publication_intent', data)
        return data


def confirm(intent):
    if not intent:
        return
    ticket = dispatch._CURRENT.get()
    with ticket.root._locked() as journal:
        if _publications(journal.events, ticket.token)[1] != intent:
            raise ValueError('Publication intent changed')
        journal.append('publication_confirmed', dict(receipt=ticket.token, intent=sha(intent)))


def _one(values):
    value, = values
    return value


def _file(path):
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError('Missing or aliased completion proof')
    return strict_read(path)


def _termination(folder, state, events):
    job = _file(folder / 'watchdog.json')
    command = _file(folder / 'command.json')
    scope = state.get('cancellation', {}).get('hash')
    if scope:
        import work_cancellation as cancel
        try:
            claim = cancel.scope(state['cancellation']['path'], scope)
            registration = claim['ledger'] / ('watchdog-' + sha(str(folder / 'watchdog.json')) + '.json')
            if (cancel.requested(claim) or _read(registration) !=
                    dict(kind='watchdog', scope_hash=scope, job=str(folder / 'watchdog.json'))):
                raise ValueError('Missing registration or stopped scope')
        except cancel.Unverified as error:
            raise ValueError('Unverified cancellation evidence') from error
    pid, watchdog = job['pid'], job['watchdog']
    if (any(type(v) is not int or v <= 0 for v in (pid, watchdog, job['pgid']))
            or job['pgid'] != pid or pid == watchdog or job['scope_hash'] != scope
            or job['group_quiescent'] is not (True if scope else None)
            or job['status'] != 'finished' or job['reason'] != 'completed'
            or job['outcome'] != 'completed' or type(job['returncode']) is not int
            or job['returncode'] != 0 or not math.isfinite(job['ended_at'])
            or job['ended_at'] < state['created_at'] or job['ended_at'] > state['deadline']
            or command[1:] != [str(folder.parents[2] / 'tools/workflow_job_stage.py'), '--id', state['id']]):
        raise ValueError('Unverified watchdog outcome')

    def stage(role):
        return _one(e['data'] for e in events if e['kind'] == 'stage' and e['data']['role'] == role)

    def transfer(role):
        return _one(e['data'] for e in events if e['kind'] == 'transfer' and e['data']['role'] == role
                    and (role == 'worker' or e['data']['command'] == sha(command)))

    parent = stage('work')
    supervisor, worker = transfer('watchdog'), transfer('worker')
    supervisor_stage, worker_stage = stage('watchdog-' + sha(command)), stage('worker')
    for transfer_record in (supervisor, worker):
        intent = _one(e['data'] for e in events if e['kind'] == 'spawn_intent'
                      and e['data']['role'] == transfer_record['role']
                      and e['data']['command'] == transfer_record['command'])
        if dict(intent, pid=transfer_record['pid']) != transfer_record:
            raise ValueError('Spawn intent and transfer disagree')
    if (parent['subject'] != sha([state['id'], state['request_sha256']])
            or supervisor_stage['subject'] != sha(command) or worker_stage['subject'] != sha(state['id'])
            or worker['argv'] != sha(command[1:]) or parent['pid'] in (pid, watchdog)
            or supervisor['seal'] != state['shared_dispatch'] or worker['seal'] != state['shared_dispatch']
            or any((v['parent'], v['pid']) != (parent['pid'], watchdog) for v in (supervisor, supervisor_stage))
            or any((v['parent'], v['pid']) != (watchdog, pid) for v in (worker, worker_stage))):
        raise ValueError('Ambiguous managed process ownership')
    return job, parent


def _proof(folder, state, events, last, token, opening):
    job, parent = _termination(folder, state, events)
    if not isinstance(opening, str) or parent['commitment'] != sha(opening):
        raise ValueError('Missing live work owner proof')
    report = _file(Path(state['report']))
    if (str(Path(state['report'])) not in state['proof'] or not last or last['incomplete'] is not False
            or last['seal'] != state['shared_dispatch'] or last['pid'] != job['pid']
            or last['branch'] != state['source_branch'] or last['head'] != state['source_sha']
            or last['base'] != state['target_sha'] or last['repository'] != report['repository']
            or last['run'] != report['identity']['run_id']
            or report['source_sha'] != last['head'] or report['target_sha'] != last['base']
            or report['reviewed_digest'] != state['candidate_digest']):
        raise ValueError('Publication and work item disagree')
    return dict(receipt=token, work=state['id'], owner=parent['pid'], opening=opening, state=sha(state),
                watchdog=sha(job), publication=sha(last), history=sha(events))


def _snapshot(folder, state, ticket, history):
    binding = ticket['binding']
    expected = dict(binding, incidents=sorted(binding['incidents']))
    if _one(e['data'] for e in history if e['kind'] == 'binding'
            and e['data']['allocation'] == binding['allocation']) != expected:
        raise ValueError('Original binding missing')
    reservations = [e['data'] for e in history if e['kind'] == 'reservation'
                    and e['data']['allocation'] == binding['allocation']]
    marker = folder / 'admitting.json'
    if ticket['entry'] == 'work':
        if not reservations and not marker.exists():
            return 'unreserved', None
        if _read(marker) != dict(work=state['id'], seal=state['shared_dispatch']):
            raise ValueError('Admission marker changed')
    if not reservations:
        return 'admission_uncertain', None
    reservation = _one(reservations)
    if (reservation['root'] != ticket['root']['nonce'] or sha(reservation['terms']) != binding['limits']
            or 'probe' in reservation):
        raise ValueError('Reservation differs')
    token = sha(reservation)
    events = [e for e in history if e['data'].get('receipt') == token]
    receipts = [e for e in history if e['kind'] == 'work_receipt'
                and (e['data']['work'] == state['id'] or e['data']['receipt'] == token)]
    last, pending = _publications(events, token)
    if receipts and (_one(receipts) != events[-1] or pending or state['status'] != 'awaiting_human_retest'):
        raise ValueError('Conflicting completion history')
    if pending:
        return 'publication_uncertain', token
    if last and not receipts:
        return 'published_unsealed', token
    if not receipts:
        return ('spawn_uncertain' if any(e['kind'] in ('spawn_intent', 'transfer') for e in events)
                else 'reserved'), token
    receipt = receipts[0]['data']
    if receipt != _proof(folder, state, events[:-1], last, token, receipt['opening']):
        raise ValueError('Managed delivery receipt differs')
    return 'receipt_verified', token


def finish(folder, state):
    """Called only after successful wait in the dispatching process. Never on restart."""
    ticket = dispatch._CURRENT.get()
    archived = original(folder, state)
    dispatch.check(target=state['target'])
    import workflow_jobs
    workflow_jobs.remaining(state)
    workflow_jobs.status(state['id'])  # Check raw evidence and current HEAD before sealing.
    with ticket.root._locked() as journal:
        phase, token = _snapshot(folder, state, archived, journal.events)
        if phase != 'published_unsealed' or token != ticket.token:
            raise ValueError('Missing managed publication')
        events = [e for e in journal.events if e['data'].get('receipt') == token]
        last, _ = _publications(events, token)
        proof = _proof(folder, state, events, last, token, ticket.work_opening)
        tip, count = journal.tip, len(journal.events)
    # A peer can append during the out-of-lock process check. Only repeat
    # observation, never the job, publication or receipt write.
    while True:
        job = _file(folder / 'watchdog.json')
        if (proof['owner'] != os.getpid() or sha(job) != proof['watchdog']
                or group_members(job['watchdog']) or group_members(job['pgid'])):
            raise ValueError('Unverified process termination')
        with ticket.root._locked() as journal:
            if (_file(folder / 'state.json') != state
                    or _proof(folder, state, events, last, token, ticket.work_opening) != proof):
                raise ValueError('Completion proof changed')
            ticket.remaining()
            deadline(state)
            if journal.tip != tip:
                if not ticket.pilot:
                    raise ValueError('Completion proof changed')
                ticket.root.check_peer_append(journal, token, count, tip)
                tip, count = journal.tip, len(journal.events)
                continue
            journal.append('work_receipt', proof)
            return


def inspect(folder, state):
    """Read-only observation. No wait, replay, new claims, refunds or release."""
    try:
        ticket = original(folder, state)
        with Root(**ticket['root']).observation() as journal:
            phase, token = _snapshot(folder, state, ticket, journal)
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError):
        phase, token = 'unverified', None
    return dict(phase=phase, reservation=token, replay=False, release=False)
