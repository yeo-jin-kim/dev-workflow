"""Temporary roots and synthetic operator bindings only."""
from dataclasses import asdict, replace
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from shared_journal import Binding, Root, durable, sha


def example():
    return Binding('allocation', 'owner_reference', 'alpha', 'task', 'plan', ('one', 'two'),
                   *map(sha, ['request', 'paths', 'baseline', 'controller', 'policy', 'limits']))


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.checkout = self.base / 'checkout'
        self.checkout.mkdir()
        self.path = self.base / 'private'
        self.root = Root.provision(self.path, [self.checkout])
        self.binding = example()

    def bind(self, **changes):
        return self.root.bind(replace(self.binding, **changes), 'one')

    def test_shared_pin_aliases_and_restart(self):
        self.assertEqual(self.bind(), 'allocation')
        pin = Root(**json.loads(json.dumps(asdict(self.root))))
        original = {p: p.read_bytes() for p in self.path.iterdir()}
        self.assertEqual(pin.bind(replace(self.binding, incidents=('two', 'one')), 'two'), 'allocation')
        self.assertEqual(original, {p: p.read_bytes() for p in self.path.iterdir()})
        with self.assertRaises(ValueError):
            pin.bind(self.binding, 'unknown')
        with self.assertRaises(BlockingIOError), self.root._locked():
            pin.bind(self.binding, 'one')

    def test_changed_inputs_and_duplicate_grants(self):
        self.bind()
        for key in asdict(self.binding):
            changed = ('one', 'new') if key == 'incidents' else sha(key + '-changed')
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.bind(**{key: changed})
        other = replace(self.binding, allocation='new', grant='new', task='next', incidents=('next',))
        for conflict in (dict(task='task'), dict(grant=self.binding.grant), dict(incidents=('two', 'next'))):
            with self.assertRaises(ValueError):
                self.root.bind(replace(other, **conflict), 'next')
        self.assertEqual(self.root.bind(replace(other, project='beta', incidents=('one',)), 'one'), 'new')

    def test_strict_inputs(self):
        for changes in (dict(allocation='..'), dict(task=True), dict(grant=''), dict(incidents=('one','one')),
                        dict(incidents='one'), dict(controller='unverified'), dict(policy='A'*64)):
            with self.assertRaises(ValueError):
                self.bind(**changes)
        self.assertFalse((self.path / '1.json').exists())

    def test_no_checkout_or_implicit_recreation(self):
        with self.assertRaises(ValueError):
            Root.provision(self.checkout / 'nested', [self.checkout])
        with self.assertRaises(FileExistsError):
            Root.provision(self.path, [self.checkout])
        original = self.path.rename(self.base / 'saved')
        with self.assertRaises(FileNotFoundError):
            self.bind()
        self.assertFalse(self.path.exists())
        self.path.symlink_to(original)
        with self.assertRaises(ValueError):
            self.bind()
        self.path.unlink()
        shutil.copytree(original, self.path)
        with self.assertRaises(ValueError):
            self.bind()

    def test_permissions_links_and_changed_contents(self):
        self.bind()
        record = self.path / '1.json'
        data = record.read_text()
        record.chmod(0o644)
        with self.assertRaises(ValueError):
            self.bind()
        record.chmod(0o600)
        record.write_text(data.replace('alpha', 'beta'))
        with self.assertRaises(ValueError):
            self.bind()
        record.symlink_to(record.rename(self.base / 'outside'))
        with self.assertRaises(ValueError):
            self.bind()

    def test_large_entry_refused_before_mutation(self):
        with patch('shared_journal.MAX_BYTES', 128), self.assertRaises(ValueError):
            self.bind()
        self.assertFalse((self.path / '1.json').exists())
        self.assertEqual(self.bind(), 'allocation')

    def test_lost_tail_or_broken_head_is_not_fresh(self):
        self.bind()
        (self.path / '1.json').unlink()
        with self.assertRaises(ValueError):
            self.bind()
        (self.path / 'head.json').write_text('{}')
        with self.assertRaises(ValueError):
            self.bind()

    def test_partial_receipt_and_head_failure_freeze(self):
        def fail_head(path, value, **kwargs):
            if path.name == 'head.json':
                raise OSError('synthetic loss')
            durable(path, value, **kwargs)
        with patch('shared_journal.durable', side_effect=fail_head), self.assertRaises(OSError):
            self.bind()
        with self.assertRaises(ValueError):
            self.bind()
        (self.path / '1.json').write_text('{')
        with self.assertRaises(ValueError):
            self.bind()
