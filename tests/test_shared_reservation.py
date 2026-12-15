"""Accounting fixtures only. Child processes race on journal writes, never launch work."""
from contextlib import contextmanager
from dataclasses import replace
import multiprocessing
from pathlib import Path
import tempfile
import os
import unittest
from unittest.mock import patch

from test_shared_journal import Root, durable, example, sha
from shared_reservation import Ceiling, LEVELS, Terms, inherit, reserve


def fixture(number, limits=None, project='alpha', plan='plan', **changes):
    key = 'job' + str(number)
    binding = replace(example(), allocation=key, grant='grant'+key, task=key,
                      project=project, plan=plan, incidents=(key,))
    ceilings = tuple(Ceiling(level, name, *(limits or {}).get(level, (500, 12)),
                             1000, 100, 1500, 600) for level, name in
                     zip(LEVELS, ('global', project, plan, 'queue', 'repo', key)))
    terms = replace(Terms(60, 2, 4, ceilings, sha(key), sha('branch'+key), (key,)), **changes)
    return replace(binding, limits=sha(terms.record(binding))), terms


@contextmanager
def clock(wall=1010, mono=110):
    with patch('bounded_clock.time.time', return_value=wall), \
            patch('bounded_clock.time.monotonic', return_value=mono):
        yield


def clear():
    return example().baseline, False


def race(root, binding, terms, barrier, results, checkout):
    os.chdir(checkout)
    with clock():
        barrier.wait(timeout=20)
        try:
            reserve(root, binding, binding.task, terms, clear)
        except BlockingIOError:
            results.put('busy')
        except ValueError as exc:
            if 'Already reserved' not in str(exc):
                raise
            results.put('duplicate')
        else:
            results.put('reserved')


class ReservationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.path = self.base / 'ledger'
        self.root = Root.provision(self.path, [Path(__file__).parent.parent])
        self.b, self.t = self.bind(1)

    def bind(self, number, **opts):
        b, t = fixture(number, **opts)
        self.root.bind(b, b.task)
        return b, t

    def charge(self, b=None, t=None, observer=clear):
        b = b or self.b
        return reserve(self.root, b, b.task, t or self.t, observer)

    def charges(self):
        with self.root._locked() as journal:
            return [e['data'] for e in journal.events if e['kind']=='reservation']

    def test_two_processes_one_charge_across_reloaded_pins(self):
        ctx = multiprocessing.get_context('spawn')
        barrier, results = ctx.Barrier(2), ctx.Queue()
        children = []
        for name in ('first', 'second'):
            checkout = self.base / name
            checkout.mkdir()
            args = (self.root, self.b, self.t, barrier, results, checkout)
            children.append(ctx.Process(target=race, args=args))
        for child in children:
            child.start()
        for child in children:
            child.join(30)
            if child.is_alive():
                child.terminate()
                child.join(5)
            self.assertEqual(child.exitcode, 0)
        self.assertEqual([results.get(timeout=5) for _ in children].count('reserved'), 1)
        self.assertEqual(len(self.charges()), 1)

    def test_same_charge_for_nested_stage_after_restart(self):
        with clock():
            token = self.charge()
        with clock(1040, 140):
            pin = Root(**vars(self.root))
            receipt = inherit(pin, self.b, self.b.task, self.t, clear, token)
            self.assertEqual((receipt['deadline'], receipt['deadline_monotonic']), (1060, 160))
            with self.assertRaises(ValueError):
                self.charge()
            with self.assertRaises(ValueError):
                inherit(pin, self.b, self.b.task, self.t, clear, sha('forged'))
            with self.assertRaises(ValueError):
                inherit(pin, self.b, self.b.task, self.t, lambda: (self.b.baseline, True), token)
        with clock(1061, 161), self.assertRaises(TimeoutError):
            inherit(pin, self.b, self.b.task, self.t, clear, token)
        self.assertEqual(self.charges(), [receipt])

    def test_independent_seconds_and_cycles(self):
        with clock():
            for level in LEVELS:
                for pair in ((59, 12), (500, 1)):
                    with self.subTest(level=level, pair=pair):
                        b,t = self.bind(level+str(pair[0]), limits={level: pair})
                        with self.assertRaisesRegex(ValueError, level+' budget'):
                            self.charge(b,t)
        self.assertEqual(self.charges(), [])

    def test_totals_across_plans_and_projects(self):
        with clock():
            for level in LEVELS[:-1]:
                with self.subTest(level=level):
                    self.root = Root.provision(self.base / level, [Path(__file__).parent.parent])
                    limits = {level: (119, 12)}
                    self.charge(*self.bind(1, limits=limits))
                    other = self.bind(2, limits=limits, project='alpha' if level=='project' else 'beta',
                                      plan='plan' if level=='plan' else 'other')
                    with self.assertRaisesRegex(ValueError, level+' budget'):
                        self.charge(*other)
                    self.assertEqual(len(self.charges()), 1)

    def test_stale_cancelled_or_unbound_never_charge(self):
        with clock():
            for obs in ((sha('stale'),False), (self.b.baseline, True), (self.b.baseline,None)):
                with self.assertRaises(ValueError):
                    self.charge(observer=lambda: obs)
            with self.assertRaises(ValueError):
                self.charge(*fixture('missing'))
            with self.assertRaises(ValueError):
                self.charge(t=replace(self.t, cycles=1))
            with self.assertRaises(ValueError):
                reserve(self.root,self.b,'unknown',self.t,clear)
        self.assertEqual(self.charges(), [])

    def test_every_deadline_and_clock_rollback(self):
        self.root = Root.provision(self.base / "expiry", [Path(__file__).parent.parent])
        for i, cap in enumerate(self.t.ceilings):
            for field, cutoff in [('deadline', 1009), ('deadline_monotonic', 109)]:
                caps = list(self.t.ceilings)
                caps[i] = replace(cap, **{field:cutoff})
                with clock(), self.assertRaises(TimeoutError):
                    self.charge(*self.bind(1, ceilings=tuple(caps)))
                # Use a new store for the next independent expired binding.
                self.root = Root.provision(self.base / (cap.level+field), [Path(__file__).parent.parent])
        self.b, self.t = self.bind(1)
        with clock(1020,120):
            self.charge()
        with clock(1019,119), self.assertRaises(ValueError):
            self.charge(*self.bind(2))
        self.assertEqual(len(self.charges()), 1)

    def test_slots_and_resource_conflicts(self):
        with clock():
            self.charge()
            for n, name in enumerate(('checkout', 'branch', 'resources'), 2):
                with self.assertRaises(BlockingIOError):
                    self.charge(*self.bind(n, **{name:getattr(self.t, name)}))
            with self.assertRaises(ValueError):
                self.charge(*self.bind(5, slots=8))
            with self.assertRaises(ValueError):
                self.charge(*self.bind(6, limits={'global':(501,12)}))
            for n in range(7,10):
                self.charge(*self.bind(n))
            with self.assertRaisesRegex(BlockingIOError, 'slot'):
                self.charge(*self.bind(10))
        self.assertEqual(len(self.charges()), 4)

    def test_invalid_capacity_or_resource_inputs(self):
        for changes in (dict(ceilings=self.t.ceilings[:-1]), dict(slots=True), dict(cycles=6),
                        dict(seconds=3601), dict(resources=()), dict(resources=('z','a')),
                        dict(resources=('a','a')), dict(checkout='fixture')):
            with self.assertRaises(ValueError):
                replace(self.t, **changes).record(self.b)
        with self.assertRaises(ValueError):
            replace(self.t.ceilings[0], deadline=float('nan')).validate()

    def test_interruption_at_head_and_receipt_loss(self):
        def interrupt(path, value, **kwargs):
            if path.name == 'head.json':
                raise OSError('interrupted')
            durable(path, value, **kwargs)
        with clock(), patch('shared_journal.durable', side_effect=interrupt), self.assertRaises(OSError):
            self.charge()
        with clock(), self.assertRaises(ValueError):
            self.charge()
        self.root = Root.provision(self.base / 'loss', [Path(__file__).parent.parent])
        self.b,self.t = self.bind(1)
        with clock():
            token = self.charge()
            (self.base / 'loss' / '2.json').unlink()
            with self.assertRaises(ValueError):
                self.charge()
            with self.assertRaises(ValueError):
                inherit(self.root, self.b, self.b.task, self.t, clear, token)

    def test_earliest_parent_clips_both_clocks_and_preserves_charge(self):
        caps = list(self.t.ceilings)
        caps[1] = replace(caps[1], deadline=1020)
        caps[2] = replace(caps[2], deadline_monotonic=115)
        caps[-1] = replace(caps[-1], key='job2')
        binding, terms = self.bind(2, ceilings=tuple(caps))
        with clock():
            token = self.charge(binding, terms)
        receipt, = self.charges()
        self.assertEqual((receipt['deadline'], receipt['deadline_monotonic']), (1015, 115))
        self.assertEqual(receipt['terms']['seconds'], 60)
        with clock(1016, 111), self.assertRaises(TimeoutError):
            inherit(self.root, binding, binding.task, terms, clear, token)
        self.assertEqual(self.charges(), [receipt])

    def test_totals_are_cumulative_for_cycles(self):
        with clock():
            self.charge(*self.bind(2, limits={'repository':(500,3)}))
            with self.assertRaisesRegex(ValueError, 'repository budget'):
                self.charge(*self.bind(3, plan='other', limits={'repository':(500,3)}))
        self.assertEqual(len(self.charges()), 1)

    def test_lock_contention_does_not_charge_or_observe(self):
        with self.root._locked(), self.assertRaises(BlockingIOError):
            self.charge(observer=lambda: self.fail('observer called under contention'))
        self.assertEqual(self.charges(), [])
