"""Managed isolated entry and process tests. Git and Popen are real, providers are fixtures."""
from dataclasses import asdict, replace
import json
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import test_console_stop_process as stops
import test_console_resident as resident_fixture
import test_workflow_jobs as work
import shared_dispatch as gate
import workflow_jobs as jobs
import workflow_job_stage
import work_cancellation as cancel
from shared_journal import Root, Binding, sha, durable
from shared_reservation import Terms, Ceiling, LEVELS
from delivery_evidence import manifest, fingerprint


def configure(case, entry, steps, incident='one', expires=300, bind=True, slots=1,claimed_branch=None,limit=3):
    root, target = case.root, case.target
    p = patch.object(gate, 'ROOT', root)
    p.start()
    case.addCleanup(p.stop)
    tmp = tempfile.TemporaryDirectory(dir=root.parent)
    case.addCleanup(tmp.cleanup)
    outer = Path(tmp.name).resolve()
    store = Root.provision(outer/'journal', [root, target])
    start, tick = time.time()-1, time.monotonic()-1
    caps = tuple(Ceiling(level, name, 300, 3, start, tick, start+expires, tick+expires)
                 for level, name in zip(LEVELS, ('global','alpha','plan','queue','repo','task')))
    cycles = 0 if entry in ('recovery','quality-audit') or (entry=='console' and steps['console'][2]=='plan') else limit
    caps = (*caps[:-1],replace(caps[-1],cycles=cycles))
    initial=jobs.git(target,'branch','--show-current')
    execution=('workflow/goal-'+steps['console'][1][:12]
               if 'console' in steps and steps['console'][2]=='run' else initial)
    terms = Terms(300, cycles, slots, caps, sha(str(target)),
                  sha([str(target),claimed_branch or execution]), ('fixture',))
    authority = fingerprint([case.path])
    branch = initial
    steps = {role:sha(subject) for role,subject in steps.items()}
    binding = Binding('task','fixture','alpha','one','plan',(incident,),sha([entry,steps]),
                      sha([str(target),branch]),gate.baseline(target),manifest(root)['digest'],
                      sha(authority),sha(asdict(terms)))
    data = dict(version=1,root=asdict(store),binding=asdict(binding),terms=asdict(terms),
                authority=authority,target=str(target),branch=branch,execution_branch=execution,incident=incident,
                entry=entry,steps=steps)
    if bind:
        store.bind(binding,incident)
    ticket,pin = gate._paths()
    durable(ticket,data,exclusive=True)
    durable(pin,sha(data),exclusive=True)
    case.store = store
    return store


def rows(store, kind):
    with store._locked() as journal:
        return [event['data'] for event in journal.events if event['kind']==kind]


class Admission(unittest.TestCase):
    def setUp(self):
        self.f = work.WorkItems()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.root, self.target, self.path = self.f.root, self.f.f.repo, self.f.policy
        self.key = sha(dict(policy=str(self.path),incident='one'))
        self.steps = {'work':[self.key,sha(self.f.request)]}

    def test_intake_pin_and_one_dispatch(self):
        configure(self,'work',self.steps)
        queued = self.f.submit()
        self.assertEqual(self.f.submit()['deadline'],queued['deadline'])
        self.assertEqual(rows(self.store,'reservation'),[])
        with patch.object(jobs,'execute',return_value=2) as launch:
            result = jobs.run(self.key)
            self.assertEqual(result['status'],'decision_required')
            self.assertEqual(jobs.run(self.key)['deadline'],queued['deadline'])
            self.assertEqual(launch.call_count,1)
        self.assertEqual(len(rows(self.store,'reservation')),1)
        self.assertEqual(jobs.check_allocation(queued), jobs.allocation_path(self.key))
        with self.assertRaises(ValueError):
            workflow_job_stage.execute(self.key)

    def test_wrong_request_and_alias_before_allocation(self):
        configure(self,'work',self.steps)
        for change in [dict(summary='other'),dict(incidentId='alternate')]:
            with self.assertRaises(ValueError):
                jobs.submit(self.path,dict(self.f.request,**change))
        self.assertFalse(jobs.allocation_path(self.key).exists())
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_missing_binding(self):
        configure(self,'work',self.steps,bind=False)
        with self.assertRaises(ValueError):
            self.f.submit()
        self.assertFalse(jobs.allocation_path(self.key).exists())

    def test_unavailable_pin_cannot_adopt_or_downgrade(self):
        configure(self,'work',self.steps)
        self.f.submit()
        ticket,pin=gate._paths()
        ticket.unlink()
        with self.assertRaises(FileNotFoundError):
            jobs.run(self.key)
        pin.unlink()
        with self.assertRaisesRegex(ValueError,'dispatch binding'):
            jobs.run(self.key)
        self.assertEqual(jobs.read(jobs.location(self.key)/'state.json')['status'],'queued')

    def test_baseline_drift_before_charge(self):
        configure(self,'work',self.steps)
        self.f.submit()
        (self.target/'task.txt').write_text('changed')
        with self.assertRaisesRegex(ValueError,'baseline'):
            jobs.run(self.key)
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_authority_drift_before_charge(self):
        configure(self,'work',self.steps)
        self.f.submit()
        self.path.write_text(self.path.read_text()+' ')
        with self.assertRaises(ValueError):
            jobs.run(self.key)
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_parallel_ticket_never_activates(self):
        configure(self,'work',self.steps,slots=2)
        with self.assertRaises(ValueError):
            self.f.submit()
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_stop_after_charge_before_spawn(self):
        configure(self,'legacy',{'legacy':'entry'})
        @gate.route('legacy',lambda: 'entry')
        def run():
            with patch.object(cancel,'check',side_effect=cancel.Cancelled):
                gate.spawn(['unreachable'])
        with patch.object(gate.subprocess,'Popen', wraps=gate.subprocess.Popen) as launch:
            with self.assertRaises(cancel.Cancelled):
                run()
            self.assertFalse(any(c.args[0][0]=='unreachable' for c in launch.call_args_list))
        with self.assertRaisesRegex(ValueError,'Already reserved'):
            run()
        self.assertEqual(len(rows(self.store,'reservation')),1)

        self.assertEqual(len(rows(self.store,'not_started')),1)

    def test_internal_entry_rejects_wrong_child_pid(self):
        configure(self,'work',self.steps)
        with self.store._locked() as journal:
            journal.append('transfer',dict(key='synthetic',role='worker',pid=os.getpid()+1))
        with patch.dict(os.environ,{gate.TRANSFER:'synthetic'}):
            with self.assertRaisesRegex(ValueError,'Child identity'):
                workflow_job_stage.execute(self.key)
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_unbound_resource_cycles_and_duplicate_stage(self):
        configure(self,'legacy',{'legacy':'entry','node':'bound'})
        @gate.route('node',lambda:'bound')
        def nested():
            with self.assertRaisesRegex(ValueError,'resource'):
                gate.check(resource='simulator')
            with self.assertRaisesRegex(ValueError,'cycle'):
                gate.check(cycles=4)
            self.assertLess(gate.timeout(400),300)
        @gate.route('legacy',lambda:'entry')
        def run():
            nested()
            with self.assertRaisesRegex(ValueError,'already claimed'):
                nested()
        run()
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_staged_resident_intake_does_not_enable_foreground(self):
        configure(self,'resident',dict(self.steps,resident='/fixture'))
        queued=self.f.submit()
        with self.assertRaisesRegex(ValueError,'Incorrect dispatch'):
            jobs.run(self.key)
        self.assertEqual(rows(self.store,'reservation'),[])
        self.assertEqual(jobs.status(self.key)['deadline'],queued['deadline'])

    def test_node_candidate_only(self):
        import node_repair_service as node
        contract=self.root/'contracts/node.json'
        durable(contract,{'production_apply_authorized':False})
        durable(self.path,dict(enabled=True,authorization_reference='fixture',target=str(self.target),
                               total_seconds=60,contract=str(contract),command=['fixture','{request}','{output}']))
        with patch.object(node,'ROOT',self.root):
            service=node.NodeRepairs(self.path)
            record,_=service.accept({'requestId':self.key})
            configure(self,'node',{'node':[str(self.path),self.key]})
            def worker(argv,out,timeout):
                durable(Path(argv[2]),dict(requestId=self.key,status='awaiting_owner_review',
                                          productionApplyAuthorized=False))
                return 0
            with patch.object(service,'dispatch',side_effect=worker) as launch:
                result=service.process(self.key)
                self.assertEqual(result['status'],'awaiting_owner_review')
                self.assertFalse(result['production_apply_authorized'])
                self.assertEqual(result['deadline'],record['deadline'])
                with self.assertRaises(ValueError):
                    service.process(self.key)
                self.assertEqual(launch.call_count,1)
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_branch_resource_must_match_real_checkout(self):
        configure(self,'work',self.steps,claimed_branch='unrelated')
        with self.assertRaises(ValueError):
            self.f.submit()
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_resume_and_link_cannot_exceed_reserved_cycles(self):
        f=self.f.f
        delivery=f.delivery(cycles=5)
        self.assertEqual(delivery.run()['status'],'ready_for_merge_approval')
        before=delivery.state_file.read_bytes()
        self.assertEqual(delivery.state['budget']['cycles'],1)
        project=json.loads(f.project.read_text())
        project['parent_budget']=dict(state_file=str(delivery.state_file),reason='Synthetic linked validation')
        f.project.write_text(json.dumps(project))
        configure(self,'delivery',{'delivery':'fixture'})
        @gate.route('delivery',lambda:'fixture')
        def attempt():
            for folder in ('run','linked'):
                with self.assertRaisesRegex(ValueError,'cycle limit'):
                    f.delivery(folder,cycles=1)
        attempt()
        self.assertEqual(delivery.state_file.read_bytes(),before)
        self.assertFalse(delivery.state_file.with_name('state.json.child.json').exists())
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_final_spawn_rechecks_local_time(self):
        configure(self,'legacy',{'legacy':'fixture'})
        @gate.route('legacy',lambda:'fixture')
        def attempt():
            def expired():
                raise TimeoutError('local time expired')
            gate.spawn(['unreachable'],final_guard=expired)
        with self.assertRaisesRegex(TimeoutError,'local time expired'):
            attempt()
        self.assertEqual(len(rows(self.store,'not_started')),1)

    def test_delivery_direct(self):
        import delivery_loop
        from types import SimpleNamespace
        folder=self.f.f.base/'direct'
        args=SimpleNamespace(codex=str(self.f.f.bindir/'codex'),max_cycles=3,total_seconds=300)
        configure(self,'delivery',{'delivery':[str(self.f.f.project),str(folder),args.codex,3]})
        with contextlib.redirect_stdout(io.StringIO()):
            delivery_loop.dispatch(args,self.f.f.project,folder)
        with self.assertRaises(ValueError):
            delivery_loop.dispatch(args,self.f.f.project,folder)
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_legacy_loop(self):
        import test_development_loop as legacy
        f=legacy.DevelopmentLoopTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.root=self.target
        configure(self,'legacy',{'legacy':[str(self.target),gate.path_id(f.contract),
                                             gate.path_id(f.state_dir),'codex',1,30,None]})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(f.go(),'complete')
        with self.assertRaises(ValueError):
            f.go()
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_quality_workflow_without_repair(self):
        import quality_workflow as quality
        output=self.root/'.local/quality'
        durable(self.path,dict(enabled=True,authorization_reference='fixture',target=str(self.target),
                               total_seconds=60,profile='task.txt',graph='graph',snapshot='snap',
                               content='content',node_id='node',
                               commands={k:[k,'{run}'] for k in ('audit','trial','compare')}))
        configure(self,'quality',{'quality':[str(self.path),str(output)]})
        def audit(argv,cwd,log,timeout):
            durable(output/'audit.json',dict(schema_version=1,binding={},findings=[]))
            return 0
        with patch.object(quality,'ROOT',self.root),patch.object(quality,'execute',side_effect=audit) as launch:
            result=quality.run(self.path,output)
            self.assertFalse(result['production_apply_authorized'])
            with self.assertRaises(ValueError):
                quality.run(self.path,output)
            self.assertEqual(launch.call_count,1)
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_expired_ticket_before_dispatch(self):
        configure(self,'work',self.steps,expires=.1)
        with self.assertRaises(TimeoutError):
            self.f.submit()
        self.assertFalse(jobs.allocation_path(self.key).exists())
        self.assertEqual(rows(self.store,'reservation'),[])


class ManagedConsole(unittest.TestCase):
    create=stops.ProcessStops.create
    draft=stops.ProcessStops.draft
    process=stops.ProcessStops.process
    approve=stops.ProcessStops.approve
    cleanup_other=stops.ProcessStops.cleanup_other
    wait=stops.ProcessStops.wait
    launch=stops.ProcessStops.launch
    finish_stop=stops.ProcessStops.finish_stop

    def setUp(self):
        stops.ProcessStops.setUp(self)
        self.target = self.f.f.repo

    def configure_console(self, view, entry='console', limit=3):
        key=view['id']
        s=self.app.load(key)[1]
        operation='run' if s.get('plan') else 'plan'
        steps={'console':self.app.dispatch_subject(s,operation,True if operation=='run' else None)}
        incident='console-'+key
        if operation=='run':
            request=dict(incidentId=incident,route='development',summary=s['plan']['summary'],payload={})
            policy=self.root/'projects/.local'/(incident+'-policy.json')
            steps['work']=[sha(dict(policy=str(policy),incident=incident)),sha(request)]
        if entry in ('resident','service'):
            steps['resident']=str(self.config)
        if entry=='service':
            steps['service']=str(self.config)
        configure(self,entry,steps,incident=incident,limit=limit)

    def test_planning_process_and_stop(self):
        request=dict(goal='Synthetic development goal',seconds=300,cycles=3,client_id='fixture-id')
        key=sha(dict(profile=str(self.path),client=request['client_id']))[:32]
        configure(self,'console',{'console':[str(self.path),key,'plan',1,request,[],None,None]})
        with patch.object(type(self.app),'launch',self.launch_original):
            view=self.app.create(request)
        self.assertEqual(view['id'],key)
        self.finish_stop(view)
        self.assertEqual(len(rows(self.store,'reservation')),1)
        self.assertEqual([r['role'] for r in rows(self.store,'transfer')],
                         ['console-process','watchdog','planner'])

    def test_resident_to_detached_worker_and_stop(self):
        import resident_service
        resident_fixture.prepare(self)
        resident=resident_service.activate(self.config,'Synthetic isolated activation')
        self.configure_console(self.waiting,'resident')
        resident.run(once=True)
        self.assertIsNone(resident.last_failure)
        done=self.finish_stop(self.waiting)
        self.assertFalse((self.f.f.fixture_state/'cihead').exists())
        self.assertEqual(len(rows(self.store,'reservation')),1)
        self.assertEqual([r['role'] for r in rows(self.store,'transfer')],
                         ['console-process','watchdog','worker'])
        self.assertEqual(jobs.status(done['job_id'])['status'],'stopped')

    def test_direct_complete_and_duplicate(self):
        view=self.draft()
        self.configure_console(view)
        with patch.dict(os.environ,{'STOP_PUSH':'1'}),patch.object(type(self.app),'launch',self.launch_original):
            current=self.approve(view)
            done=self.wait(lambda: (v if (v:=self.app.view(view['id']))['phase']
                                   in {'ready_for_review','decision_required'} else None),seconds=40)
        self.assertEqual(done['phase'],'ready_for_review',done.get('reason'))
        self.assertTrue(jobs.status(done['job_id'])['canRetest'])
        self.assertEqual((self.f.f.fixture_state/'workers').read_text(),'1')
        self.assertEqual(len(rows(self.store,'reservation')),1)
        with self.assertRaises(ValueError):
            self.launch(current)

    def test_missing_nested_work_denied_before_console_launch(self):
        view = self.draft()
        self.approve(view)
        state = self.app.load(view['id'])[1]
        configure(self, 'console', {'console':self.app.dispatch_subject(state,'run')})
        before = self.f.f.cmd('git','branch','--show-current')
        with self.assertRaisesRegex(ValueError,'Unbound dispatch step'):
            self.launch(view)
        self.assertEqual(self.f.f.cmd('git','branch','--show-current'),before)
        self.assertFalse((self.app.folder(view['id'])/(state['claim']+'.process.json')).exists())
        self.assertEqual(rows(self.store,'transfer'),[])

    def test_local_approval_expires_during_shared_file_check(self):
        view=self.draft()
        self.approve(view)
        folder,state,_=self.app.load(view['id'])
        self.configure_console(view)
        subject=self.app.dispatch_subject(state,'run')
        real_check=gate.check
        def check(**kwargs):
            result=real_check(**kwargs)
            if not kwargs:
                state['approval']['monotonic_deadline']=time.monotonic()-1
            return result
        @gate.route('console',lambda:subject)
        def run():
            with patch.object(gate,'check',side_effect=check):
                self.app.materialize(folder,state)
        with self.assertRaises(TimeoutError):
            run()
        self.assertFalse((self.root/'contracts/.local'/('console-'+view['id']+'.json')).exists())
        self.assertEqual(rows(self.store,'transfer'),[])

    def test_incomplete_configuration_blocks_both_resident_launchers(self):
        import resident_service
        resident_fixture.prepare(self)
        resident=resident_service.activate(self.config,'Isolated supervisor')
        self.configure_console(self.waiting,'service')
        gate._paths()[1].unlink()
        with self.assertRaises(FileNotFoundError):
            resident_service.supervise(self.config)
        with self.assertRaises(FileNotFoundError):
            resident.run(once=True)
        self.assertEqual(rows(self.store,'reservation'),[])
        self.assertEqual(rows(self.store,'transfer'),[])

    def assert_approval_denied_unchanged(self,view,reason):
        folder=self.app.folder(view['id'])
        before=fingerprint([p for p in folder.rglob('*') if p.is_file()])
        receipts=rows(self.store,'reservation')
        branch=jobs.git(self.target,'branch','--show-current')
        with patch.object(type(self.app),'launch',self.launch_original):
            with self.assertRaisesRegex(ValueError,reason):
                self.approve(view)
        self.assertEqual(fingerprint([p for p in folder.rglob('*') if p.is_file()]),before)
        self.assertTrue(self.app.view(view['id'])['can_approve'])
        self.assertEqual(jobs.git(self.target,'branch','--show-current'),branch)
        self.assertEqual(rows(self.store,'reservation'),receipts)
        self.assertEqual(rows(self.store,'transfer'),[])

    def test_console_smaller_shared_cycle_limit_preserves_draft(self):
        view=self.draft()
        self.configure_console(view,limit=1)
        self.assert_approval_denied_unchanged(view,'outside shared allocation')

    def test_console_busy_slot_preserves_draft(self):
        from shared_reservation import reserve
        view=self.draft()
        self.configure_console(view)
        ticket=gate._Ticket()
        reserve(ticket.root,ticket.binding,ticket.incident,ticket.terms,ticket.observe)
        self.assert_approval_denied_unchanged(view,'Already reserved')

    def compete(self, same_resource=False):
        # A second allocation with a different target and grant takes the only
        # slot. No worker is launched by either side of this interleaving.
        from shared_reservation import reserve
        ticket=gate._Ticket()
        original=ticket.terms
        limits=replace(original,ceilings=(*original.ceilings[:-1],replace(original.ceilings[-1],key='other')),
                       resources=original.resources if same_resource else ('other',),
                       checkout=sha('other-checkout'),branch=sha('other-branch'))
        binding=replace(ticket.binding,allocation='other',task='other',grant='other',incidents=('other',),
                        baseline=sha('other-source'),scope=sha('other-scope'),request=sha('other-request'))
        binding=replace(binding,limits=sha(limits.record(binding)))
        ticket.root.bind(binding,'other')
        reserve(ticket.root,binding,'other',limits,lambda:(binding.baseline,False))

    def late_conflict(self,same_resource=False):
        view=self.draft()
        self.configure_console(view)
        key=view['id']
        branch=jobs.git(self.target,'branch','--show-current')
        preview=gate.preview
        def interleave(*args,**kwargs):
            seal=preview(*args,**kwargs)
            self.compete(same_resource)
            return seal
        with patch.object(gate,'preview',side_effect=interleave),patch.object(type(self.app),'launch',self.launch_original):
            result=self.approve(view)
        self.assertEqual(result['phase'],'decision_required')
        self.assertFalse(result['can_stop'] or result['can_approve'])
        self.assertIn('capacity',result['reason'])
        folder,state,events=self.app.load(key)
        approval=events[-2]['data']
        self.assertEqual(events[-2]['kind'],'execution_approved')
        self.assertEqual(events[-1]['kind'],'dispatch_not_started')
        self.assertEqual(approval['admission'],events[-1]['data']['admission'])
        self.assertEqual(state['approval'],{k:approval[k] for k in state['approval']})
        self.assertEqual(state['request'],view['request'])
        self.assertEqual(jobs.git(self.target,'branch','--show-current'),branch)
        self.assertFalse((folder/(state['claim']+'.process.json')).exists())
        self.assertFalse(jobs.allocation_path(self.app.dispatch_request(state)[0]).exists())
        snapshot=fingerprint([p for p in folder.rglob('*') if p.is_file()])
        reopened=type(self.app)(self.path)
        self.assertEqual(reopened.view(key)['phase'],'decision_required')
        self.assertFalse(reopened.listing()[0]['blocks_new_work'])
        with self.assertRaises(ValueError):
            self.approve(view)
        with self.assertRaises(ValueError):
            self.launch_original(reopened,key,'run',state['claim'])
        self.assertEqual(fingerprint([p for p in folder.rglob('*') if p.is_file()]),snapshot)
        self.assertEqual([r['allocation'] for r in rows(self.store,'reservation')],['other'])
        self.assertFalse(rows(self.store,'stage') or rows(self.store,'transfer'))

    def test_late_slot_conflict_preserves_approval_and_never_replays(self):
        self.late_conflict()

    def test_late_resource_conflict_preserves_approval_and_never_replays(self):
        self.late_conflict(same_resource=True)

    def test_other_allocation_before_preview_does_not_change_draft(self):
        view=self.draft()
        self.configure_console(view)
        before=self.app.load(view['id'])
        self.compete()
        with self.assertRaisesRegex(BlockingIOError,'No free slot'):
            self.approve(view)
        self.assertEqual(self.app.load(view['id']),before)
        self.assertEqual([r['allocation'] for r in rows(self.store,'reservation')],['other'])

    def test_planning_lost_slot_is_unstarted_and_idempotent(self):
        request=dict(goal='Fixture',seconds=300,cycles=3,client_id='draft-busy')
        key=sha(dict(profile=str(self.path),client=request['client_id']))[:32]
        configure(self,'console',{'console':[str(self.path),key,'plan',1,request,[],None,None]})
        preview=gate.preview
        def interleave(*args,**kwargs):
            seal=preview(*args,**kwargs)
            self.compete()
            return seal
        with patch.object(gate,'preview',side_effect=interleave),patch.object(type(self.app),'launch',self.launch_original):
            result=self.app.create(request)
        self.assertEqual(result['phase'],'draft_failed')
        self.assertEqual(result['history'][-1]['kind'],'dispatch_not_started')
        self.assertEqual(self.app.create(request)['history'],result['history'])
        self.assertFalse(rows(self.store,'transfer'))

    def interrupt_admission(self,charged=False):
        view=self.draft()
        self.configure_console(view)
        # Simulate losing the caller before entering the route, or after the
        # durable shared reservation and claim but before launch permission.
        stack=contextlib.ExitStack()
        with stack:
            if charged:
                stack.enter_context(patch.object(type(self.app),'launch',self.launch_original))
                stack.enter_context(patch.object(self.app,'_verify_dispatch',side_effect=KeyboardInterrupt))
            else:
                stack.enter_context(patch.object(self.app,'launch',side_effect=KeyboardInterrupt))
            with self.assertRaises(KeyboardInterrupt):
                self.approve(view)
        folder,state,events=self.app.load(view['id'])
        self.assertEqual(state['phase'],'admitting')
        return folder,state

    def test_interrupted_admission_recovers_only_when_owner_gone(self):
        from development_loop import lock
        folder,state=self.interrupt_admission()
        key=state['id']
        app=type(self.app)(self.path)
        with lock(app.root/'intake.lock'):
            self.assertEqual(app.view(key)['phase'],'admitting')
        with patch.object(gate,'spawn',side_effect=AssertionError('No replay')):
            result=app.view(key)
            self.assertEqual(result['phase'],'decision_required')
            self.assertEqual(app.view(key)['history'],result['history'])
        self.assertEqual(app.load(key)[1]['approval'],state['approval'])
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'transfer'))

    def test_interrupted_after_charge_cannot_refund_or_replay(self):
        folder,state=self.interrupt_admission(charged=True)
        charges=rows(self.store,'reservation')
        self.assertEqual(len(charges),1)
        self.assertEqual(type(self.app)(self.path).view(state['id'])['phase'],'decision_required')
        with self.assertRaises(ValueError):
            self.launch_original(self.app,state['id'],'run',state['claim'])
        self.assertEqual(rows(self.store,'reservation'),charges)
        self.assertFalse(rows(self.store,'transfer'))

    def test_pending_stop_survives_restart(self):
        folder,state=self.interrupt_admission()
        bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        with cancel.boundary(bound):
            cancel.request(bound,'Stop before admission')
        app=type(self.app)(self.path)
        self.assertEqual(app.view(state['id'])['phase'],'stopped')
        self.assertEqual(app.load(state['id'])[1]['approval'],state['approval'])
        self.assertFalse(rows(self.store,'transfer') or rows(self.store,'reservation'))

    def test_conflicting_launch_evidence_blocks_recovery(self):
        folder,state=self.interrupt_admission()
        durable(folder/(state['claim']+'.process.json'),dict(pid=os.getpid(),claim=state['claim']))
        with self.assertRaisesRegex(ValueError,'Conflicting admission evidence'):
            type(self.app)(self.path).view(state['id'])
        self.assertEqual(self.app.load(state['id'])[1],state)
        self.assertFalse(rows(self.store,'transfer'))

    def test_recovery_cross_checks_transfer_even_without_local_receipt(self):
        folder,state=self.interrupt_admission(charged=True)
        with self.store._locked() as journal:
            journal.append('transfer',dict(seal=state['admission']['seal'],receipt=sha('conflict')))
        with self.assertRaisesRegex(ValueError,'transfer evidence'):
            self.app.view(state['id'])
        self.assertEqual(self.app.load(state['id'])[1],state)
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_pending_stop_crash_preserves_existing_proof(self):
        folder,state=self.interrupt_admission()
        bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        with cancel.boundary(bound):
            cancel.request(bound,'Stop during reservation')
        proof=folder/(state['claim']+'.stop-complete.json')
        durable(proof,dict(scope_hash=bound['hash'],kind='not_started',at=time.time()),exclusive=True)
        original=proof.read_bytes()
        self.assertEqual(type(self.app)(self.path).view(state['id'])['phase'],'stopped')
        self.assertEqual(proof.read_bytes(),original)

    def test_stop_during_live_admission_does_not_launch(self):
        view=self.draft()
        self.configure_console(view)
        def stop(app,key,operation,claim):
            state=app.load(key)[1]
            app.request_stop(key,dict(binding=state['cancel_scope_hash'],reason='Stop now'))
            self.launch_original(app,key,operation,claim)
        with patch.object(type(self.app),'launch',stop):
            result=self.approve(view)
        self.assertEqual(result['phase'],'stopped')
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'transfer'))

    def test_missing_pair_cannot_fall_back_or_close_without_proof(self):
        view=self.draft()
        self.configure_console(view)
        def disconnect(app,key,operation,claim):
            for path in gate._paths():
                path.unlink()
            self.launch_original(app,key,operation,claim)
        with patch.object(type(self.app),'launch',disconnect),self.assertRaises(FileNotFoundError):
            self.approve(view)
        state=self.app.load(view['id'])[1]
        self.assertEqual(state['phase'],'admitting')
        with self.assertRaises(ValueError):
            self.launch_original(self.app,state['id'],'run',state['claim'])
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'transfer'))

    def test_stop_after_baseline_check_precedes_charge(self):
        view=self.draft()
        self.configure_console(view)
        key=view['id']
        pristine=gate._Ticket.pristine
        stopped=[]
        def stop_after_check(ticket):
            pristine(ticket)
            state=self.app.load(key)[1]
            if state['phase']=='admitting':
                result=self.app.request_stop(key,dict(binding=state['cancel_scope_hash'],reason='Stop before charge'))
                stopped.append(result['phase'])
        with patch.object(type(self.app),'launch',self.launch_original),patch.object(gate._Ticket,'pristine',stop_after_check):
            result=self.approve(view)
        self.assertEqual(stopped,['stopped'])
        self.assertEqual(result['phase'],'stopped')
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'stage') or rows(self.store,'transfer'))

    def expire_local_before_charge(self,operation):
        import bounded_clock
        request=dict(goal='Fixture',seconds=60,cycles=3,client_id='expires-before-reservation')
        key=sha(dict(profile=str(self.path),client=request['client_id']))[:32]
        if operation=='run':
            self.app.create(request)
            view=self.process()
            self.configure_console(view)
        else:
            configure(self,'console',{'console':[str(self.path),key,'plan',1,request,[],None,None]})
        real_sample=bounded_clock.sample
        pristine=gate._Ticket.pristine
        expire=[]
        def checked(ticket):
            pristine(ticket)
            if self.app.folder(key).exists() and self.app.load(key)[1]['phase']=='admitting':
                expire.append(True)
        def sample(wall,tick,end,until):
            now,mono,left=real_sample(wall,tick,end,until)
            # The shared window is still live. Only the shorter local clock expires.
            return now,mono,(-1 if expire and end-wall<90 else left)
        with patch.object(type(self.app),'launch',self.launch_original),patch.object(gate._Ticket,'pristine',checked),patch.object(bounded_clock,'sample',sample):
            result=self.approve(view) if operation=='run' else self.app.create(request)
        self.assertTrue(expire)
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'stage') or rows(self.store,'transfer'))
        self.assertEqual(result['phase'],'decision_required' if operation=='run' else 'draft_failed')
        self.assertEqual(result['history'][-1]['kind'],'dispatch_not_started')

    def test_approval_expires_after_preflight_before_charge(self):
        self.expire_local_before_charge('run')

    def test_planning_expires_after_preflight_before_charge(self):
        self.expire_local_before_charge('plan')

    def test_busy_journal_cannot_drop_a_stop(self):
        folder,state=self.interrupt_admission()
        bound=cancel.scope(state['cancel_scope'],state['cancel_scope_hash'])
        with self.store._locked():
            self.app.request_stop(state['id'],dict(binding=bound['hash'],reason='Stop under contention'))
            self.assertTrue(cancel.requested(bound))
            self.assertFalse((folder/(state['claim']+'.stop-complete.json')).exists())
        self.assertEqual(self.app.view(state['id'])['phase'],'stopped')
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'transfer'))

    def test_busy_journal_defers_recovery_without_mutating_approval(self):
        folder,state=self.interrupt_admission()
        with self.store._locked():
            self.assertEqual(self.app.view(state['id'])['phase'],'admitting')
            self.assertEqual(self.app.load(state['id'])[1],state)
        self.assertEqual(self.app.view(state['id'])['phase'],'decision_required')
        self.assertFalse(rows(self.store,'reservation') or rows(self.store,'transfer'))

    def test_ambiguous_failure_after_admission_stays_blocked(self):
        view=self.draft()
        self.configure_console(view)
        with patch.object(type(self.app),'launch',self.launch_original),patch.object(gate,'spawn',side_effect=OSError('uncertain')):
            result=self.approve(view)
        self.assertEqual(result['phase'],'stopping')
        self.assertIn('dispatch_admitted',[e['kind'] for e in result['history']])
        self.assertNotIn('dispatch_not_started',[e['kind'] for e in result['history']])
        self.assertEqual(len(rows(self.store,'reservation')),1)
        self.assertTrue(self.app.listing()[0]['blocks_new_work'])

    def test_stale_console_authority_before_approval(self):
        view=self.draft()
        self.configure_console(view)
        with self.assertRaisesRegex(ValueError,'Unbound dispatch'):
            self.app.approve(view['id'],dict(draft_hash=view['draft_hash'],include_inherited=False))
        self.assertTrue(self.app.view(view['id'])['can_approve'])
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_stopped_or_busy_resident_never_charged(self):
        import resident_service
        import fcntl
        resident_fixture.prepare(self)
        resident=resident_service.activate(self.config,'Isolated resident')
        self.configure_console(self.waiting,'resident')
        with (resident.folder/'service.lock').open('a') as lease:
            fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError,'lifetime lease'):
                resident.run(once=True)
        (resident.folder/'stop').write_text('{}')
        resident.run(once=True)
        self.assertEqual(rows(self.store,'reservation'),[])

    def test_service_supervisor_lease_and_shutdown(self):
        import resident_service
        import fcntl
        resident_fixture.prepare(self)
        resident=resident_service.activate(self.config,'Isolated supervisor')
        self.configure_console(self.waiting,'service')
        original=resident.journal.read_bytes()
        with (resident.folder/'service.lock').open('a') as lease:
            fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            resident_service.supervise(self.config)
            self.assertEqual(rows(self.store,'reservation'),[])
        resident_service.supervise(self.config)
        self.assertEqual(jobs.read(resident.folder/'supervisor.json')['exit_code'],0)
        result=self.finish_stop(self.waiting)
        self.assertEqual(jobs.status(result['job_id'])['status'],'stopped')
        self.assertEqual(resident.journal.read_bytes(),original)
        self.assertEqual([r['role'] for r in rows(self.store,'transfer')],
                         ['resident','console-process','watchdog','worker'])
        resident_service.supervise(self.config)
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_sequence_uses_original_work_item_and_charge(self):
        import goal_sequence as sequence
        self.f.cfg['routes']['task']['project']=str(self.f.project)
        self.f.policy.write_text(json.dumps(self.f.cfg))
        project=jobs.read(self.f.project)
        project['browser']=self.cfg['browser']
        self.f.project.write_text(json.dumps(project))
        plan=self.root/'projects/sequence.json'
        durable(plan,dict(schema_version=1,enabled=True,id='fixture',total_seconds=300,
                          max_reserved_cycles=3,tasks=[dict(id='first',policy=str(self.f.policy),
                                                           request=self.f.request)]))
        job=sha(dict(policy=str(self.f.policy),incident='one'))
        with patch.object(sequence,'ROOT',self.root), patch.object(sequence,'notify'):
            key=sequence.approve(plan,'Isolated fixture')['id']
            configure(self,'sequence',{'sequence':key,'work':[job,sha(self.f.request)]})
            with patch.dict(os.environ,{'STOP_PUSH':'1'}):
                result=sequence.run(key)
            self.assertEqual(result['status'],'awaiting_human_retest',result.get('reason'))
            with self.assertRaises(ValueError):
                sequence.run(key)
            self.assertEqual(len(rows(self.store,'reservation')),1)
            self.assertFalse(jobs.status(job)['merge_authorized'])


class OtherPaths(unittest.TestCase):
    def test_queue_preserves_existing_reservation_and_refuses_duplicate(self):
        import test_approved_queue as queues
        q=queues.QueueTests()
        q.setUp()
        self.addCleanup(q.doCleanups)
        self.root,self.path,self.target=q.control,q.path,q.fixture.repo
        configure(self,'queue',{'queue':[str(q.path),str(q.approval),str(q.state)]})
        result=q.runner().run()
        self.assertEqual(result['status'],'delivered_awaiting_merge')
        prior=(q.state/'state.json').read_bytes()
        with self.assertRaises(ValueError):
            q.runner().run()
        self.assertEqual((q.state/'state.json').read_bytes(),prior)
        self.assertEqual(q.executed,['first'])
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_recovery_keeps_zero_repairs_and_original_proof(self):
        import test_review_resume as reviews
        import review_resume
        f=reviews.ReviewResumeTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.root,self.path,self.target=f.f.root,f.grant,f.f.f.repo
        key=f.allocate()['id']
        prior=f.old.read_bytes()
        configure(self,'recovery',{'recovery':key})
        with patch.object(jobs,'execute',return_value=2) as launch:
            review_resume.run(key)
            self.assertEqual(launch.call_count,1)
        with self.assertRaises(ValueError):
            review_resume.execute(key)
        with self.assertRaises(ValueError):
            review_resume.run(key)
        self.assertEqual(rows(self.store,'reservation')[0]['terms']['cycles'],0)
        self.assertEqual(f.old.read_bytes(),prior)

    def test_protocol_full_synthetic_repair(self):
        import test_quality_improvement as quality
        f=quality.QualityProtocolTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.root,self.path,self.target=f.ctrl,f.cfg,f.target
        jobs.git(self.root,'init','-q')
        (self.root/'.gitignore').write_text('.local/\n')
        configure(self,'protocol',{'protocol':str(self.path)})
        result=f.run_protocol()
        self.assertEqual(result['status'],'awaiting_human_retest')
        self.assertFalse(result['merge_authorized'])
        with self.assertRaises(ValueError):
            f.run_protocol()
        self.assertEqual(len(rows(self.store,'reservation')),1)

    def test_answer_and_review_intake_replay(self):
        import answer_dispatch
        import review_intake
        import test_review_intake as fixture
        import shutil
        f=fixture.IntakeTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.root,self.path,self.target=f.control,f.policy,f.f.repo
        shutil.copytree(stops.TOOLS,self.root/'tools',dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__'))
        notes={'reviewRecord':f.record}
        output=self.root/'.local/answer'
        key=review_intake.select_record(f.document)[1]
        base,_=review_intake.locations(key)
        configure(self,'answer',{'answer':[notes,str(self.path),str(output)],'review-intake':key,
                                 'queue':[str(base/'queue.json'),str(base/'approval.json'),
                                          str(self.root/'.local/review-runs'/key)]})
        with contextlib.redirect_stdout(io.StringIO()):
            result=answer_dispatch.dispatch(notes,self.path,output)
        self.assertEqual(result['phase'],'awaiting_human_retest',result)
        self.assertFalse(result['merge_authorized'])
        with self.assertRaises(ValueError):
            answer_dispatch.dispatch(notes,self.path,output)
        self.assertEqual(len(rows(self.store,'reservation')),1)
        self.assertIn('replay',[r['role'] for r in rows(self.store,'transfer')])

    def test_quality_intake_audit_only(self):
        import test_quality_intake as fixture
        f=fixture.IntakeTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.root,self.path,self.target=f.root,f.policy,f.target
        for path in (self.root,self.target):
            jobs.git(path,'init','-q')
            (path/'.gitignore').write_text('.local/\n')
            jobs.git(path,'add','.')
            jobs.git(path,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture')
        configure(self,'quality-audit',{'quality-audit':[str(self.path),f.notes]})
        result,_=f.intake.accept(f.notes)
        with self.assertRaises(ValueError):
            f.intake.process(result['id'])
        self.assertEqual(f.intake.get(result['id'])['status'],'queued')
        self.assertEqual(rows(self.store,'reservation')[0]['terms']['cycles'],0)
