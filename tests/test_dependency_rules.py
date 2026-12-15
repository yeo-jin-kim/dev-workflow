"""Static dependencies and path checks with temporary Git repositories."""
import os
import json
import unittest
from unittest.mock import patch

import test_approved_queue as queues
import dependency_rules as rules
from development_loop import save
from delivery_evidence import git


class Dependencies(unittest.TestCase):
    def setUp(self):
        self.q = queues.QueueTests()
        self.q.setUp()
        self.addCleanup(self.q.doCleanups)
        self.root = self.q.fixture.repo
        self.base = git(self.root, 'rev-parse', 'HEAD')

    def configure(self, **options):
        self.q.second(depends=False)
        self.q.config['tasks'][1].update(options)
        self.q.config['tasks'].reverse()
        save(self.q.path, self.q.config)
        self.q.approve()

    def runner(self, head):
        runner = self.q.runner()
        runner.verifier = lambda task, folder, grant: dict(head=head)
        return runner.run()

    def test_mixed_cycle_unknown_and_unpinned_edges(self):
        a = dict(depends_on=['b'])
        b = dict(code_requires={'c': self.base})
        c = dict(human_requires={'a': dict(work_item='b'*64, head=self.base)})
        with self.assertRaisesRegex(ValueError, 'cyclic'):
            rules.graph(dict(a=a, b=b, c=c))
        with self.assertRaises(ValueError):
            rules.graph(dict(a=a, b=b))
        for change in [dict(code_requires={'a': 'main'}), dict(human_requires={'a': True})]:
            with self.assertRaises(ValueError):
                rules.graph(dict(a={}, b=change))

    def test_code_dependency_requires_actual_approved_ancestor(self):
        self.configure(code_requires={'first': self.base})
        self.assertEqual(self.runner(self.base)['status'], 'delivered_awaiting_merge')
        self.assertEqual(self.q.executed, ['first', 'second'])

    def test_matching_delivery_without_inclusion_stays_blocked(self):
        self.q.fixture.cmd('git', 'commit', '--allow-empty', '-qm', 'not in main')
        missing = git(self.root, 'rev-parse', 'HEAD')
        self.q.fixture.cmd('git', 'push', '-q', 'origin', 'work')
        self.configure(code_requires={'first': missing})
        result = self.runner(missing)
        self.assertIn('approved baseline', result['handoff']['reason'])
        self.assertEqual(self.q.executed, ['first'])
        self.assertNotIn('second', result['jobs'])

    def test_human_edge_needs_exact_delivery_and_verified_decision(self):
        edge = dict(head=self.base, work_item='f'*64)
        self.configure(human_requires={'first': edge})
        with patch.object(rules, 'verified_source', side_effect=ValueError('Decision missing')) as gate:
            self.assertIn('Decision missing', self.runner(self.base)['handoff']['reason'])
            gate.assert_called_once_with(edge['work_item'], self.q.fixture.env['FIXTURE_REPO'], self.base, human=True)
        self.assertEqual(self.q.executed, ['first'])

    def test_wrong_human_revision_never_reaches_decision(self):
        self.configure(human_requires={'first': dict(head='1'*40, work_item='f'*64)})
        with patch.object(rules, 'verified_source', side_effect=AssertionError):
            self.assertIn('different delivery', self.runner(self.base)['handoff']['reason'])
        self.assertEqual(self.q.executed, ['first'])

    def test_lease_contention_is_transient_and_uncharged(self):
        self.q.config['tasks'][0]['resources'] = ['simulator', 'store']
        save(self.q.path, self.q.config)
        self.q.approve()
        with rules.leases(self.q.control, ['store']):
            first = self.q.runner().run()
            self.assertEqual(first['status'], 'resource_busy')
            self.assertFalse(first['jobs'])
            with rules.leases(self.q.control, ['simulator']):
                self.assertFalse(self.q.executed)
        second = self.q.runner().run()
        self.assertEqual(first['deadline'], second['deadline'])
        self.assertEqual(self.q.executed, ['first'])

    def test_scope_aliases_shared_interfaces_and_readers(self):
        left = dict(reads=['Docs'], writes=['src/Café'], interfaces=['api_schema'])
        right = dict(reads=['docs'], writes=['other'], interfaces=[])
        rules.independent([left, right])
        for claim in (dict(reads=['src']), dict(writes=['SRC/Cafe\u0301/file']),
                      dict(writes=['docs/file']), dict(interfaces=['API_SCHEMA'])):
            with self.subTest(claim=claim), self.assertRaises(ValueError):
                rules.independent([left, dict(right, **claim)])
        for invalid in ('/tmp/escape', '../x', 'a/.Git/config', 'a//b', '.Local/proof', 'a\\b', 'x\ny'):
            with self.assertRaises(ValueError):
                rules.path_parts(invalid)

    def test_publication_sees_both_rename_paths_and_all_git_layers(self):
        inventory = lambda allowed: rules.publication_paths(self.root, self.base, allowed)
        git(self.root, 'mv', 'task.txt', 'moved.txt')
        with self.assertRaises(ValueError):
            inventory(['moved.txt'])
        allowed = ['task.txt', 'moved.txt']
        self.assertEqual(set(inventory(allowed)), set(allowed))
        git(self.root, 'commit', '-qm', 'rename')
        with self.assertRaises(ValueError):
            inventory(['moved.txt'])
        (self.root / 'impl.md').write_text('edited')
        with self.assertRaises(ValueError):
            inventory(allowed)
        allowed.append('impl.md')
        (self.root / 'new file').write_text('new')
        with self.assertRaises(ValueError):
            inventory(allowed)
        self.assertEqual(set(inventory(allowed + ['new file'])), set(allowed + ['new file']))

    def test_history_detects_reverted_escape_and_unsafe_links(self):
        private = self.root / 'escape'
        private.write_text('unapproved')
        git(self.root, 'add', 'escape')
        git(self.root, 'commit', '-qm', 'outside')
        git(self.root, 'rm', '-q', 'escape')
        git(self.root, 'commit', '-qm', 'remove')
        self.assertIn('escape', rules.changes(self.root, 'log', '-m', '--format=', self.base + '..HEAD'))
        with self.assertRaises(ValueError):
            rules.publication_paths(self.root, self.base, ['task.txt'])
        private.symlink_to(self.root / 'task.txt')
        with self.assertRaises(ValueError):
            rules.publication_paths(self.root, self.base, ['escape'])
        private.unlink()
        os.link(self.root / 'task.txt', private)
        with self.assertRaises(ValueError):
            rules.regular_path(self.root, 'escape')

    def managed_contention(self, cli):
        from test_shared_dispatch import configure, rows
        from types import SimpleNamespace
        import contextlib
        import io
        self.q.config['tasks'][0]['resources'] = ['fixture']
        save(self.q.path, self.q.config)
        self.q.approve()
        self.root, self.path, self.target = self.q.control, self.q.path, self.q.fixture.repo
        args = SimpleNamespace(queue=str(self.path), approval=str(self.q.approval))
        subject = [args.queue, args.approval, str(self.q.state)]
        role = 'queue-cli' if cli else 'queue'

        def run():
            if not cli:
                return self.q.runner().run()['status']
            stream = io.StringIO()
            with patch.object(queues.queue, 'w1_engine', self.q.fake_engine), \
                    patch.object(queues.queue, 'verify_delivery', self.q.fake_verify), \
                    contextlib.redirect_stdout(stream):
                try:
                    queues.queue.dispatch(args, self.q.state, None)
                except SystemExit as exc:
                    self.assertEqual(exc.code, 2)
                except rules.ResourceBusy:
                    return 'resource_busy'
            return json.loads(stream.getvalue())['status']

        with rules.leases(self.root, ['fixture']):
            configure(self, role, {'queue': subject, role: subject})
            self.assertEqual(run(), 'resource_busy')
            self.assertEqual(rows(self.store, 'reservation'), [])
            self.assertFalse(self.q.executed)
        self.assertEqual(run(), 'delivered_awaiting_merge')
        self.assertEqual(len(rows(self.store, 'reservation')), 1)
        self.assertEqual(self.q.executed, ['first'])

    def test_managed_queue_contention_before_reservation(self):
        self.managed_contention(False)

    def test_managed_cli_contention_before_reservation(self):
        self.managed_contention(True)

    def test_multiple_push_destinations_rejected(self):
        from delivery_publish import push_destination
        from delivery_evidence import Halt
        cfg = dict(remote='origin', repository=self.q.fixture.env['FIXTURE_REPO'])
        self.assertEqual(push_destination(self.root, cfg), 'origin')
        git(self.root, 'config', '--add', 'remote.origin.pushurl', str(self.q.fixture.remote))
        git(self.root, 'config', '--add', 'remote.origin.pushurl', str(self.q.base / 'extra.git'))
        with self.assertRaisesRegex(Halt, 'push destination'):
            push_destination(self.root, cfg)

    def test_distinct_local_bare_repositories_with_same_stem(self):
        from delivery_publish import push_destination
        from delivery_evidence import Halt
        cfg = dict(remote='origin', repository=self.q.fixture.env['FIXTURE_REPO'])
        other = self.q.base / 'remote'
        git(self.root, 'init', '-q', '--bare', str(other))
        git(self.root, 'remote', 'set-url', '--push', 'origin', str(other))
        with self.assertRaises(Halt):
            push_destination(self.root, cfg)
        self.assertFalse(git(other, 'for-each-ref'))

    def test_github_identity_requires_canonical_remote_urls(self):
        from delivery_publish import push_destination
        from delivery_evidence import Halt
        cfg = dict(remote='origin', repository='fixture/repository')
        git(self.root, 'remote', 'set-url', 'origin', 'https://github.com/fixture/repository.git')
        for url in ('fixture/repository', 'git@githubXcom:fixture/repository',
                    'https://github.com/other/repository', ' https://github.com/fixture/repository'):
            with self.subTest(url=url), self.assertRaises(Halt):
                git(self.root, 'remote', 'set-url', '--push', 'origin', url)
                push_destination(self.root, cfg)
        git(self.root, 'remote', 'set-url', '--push', 'origin', 'git@github.com:fixture/repository.git')
        self.assertEqual(push_destination(self.root, cfg), 'origin')

    def test_git_url_rewrite_cannot_redirect_publication(self):
        from delivery_publish import push_destination
        from delivery_evidence import Halt
        cfg = dict(remote='origin', repository='fixture/repository')
        git(self.root, 'remote', 'set-url', 'origin', 'https://github.com/fixture/repository')
        git(self.root, 'config', 'url.fixture/.pushInsteadOf', 'https://github.com/fixture/')
        with self.assertRaises(Halt):
            push_destination(self.root, cfg)
