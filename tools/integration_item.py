"""One separately approved W3 delivery over ordered, verified heads. No merge authority."""
from pathlib import Path
import re

import dependency_rules as rules
from delivery_evidence import git, manifest
from delivery_publish import repository_identity
from review_intake import sha, durable
from shared_journal import digest


def isolated_check(command, folder, index):
    # A trusted check opts into these substitutions. Port zero is bound by the
    # consuming test server, avoiding a racy find-free-port / reopen sequence.
    sandbox = folder / ('sandbox-' + str(index))
    sandbox.mkdir(mode=0o700)
    store, derived = sandbox / 'store', sandbox / 'DerivedData'
    store.mkdir(mode=0o700)
    derived.mkdir(mode=0o700)
    return [arg.replace('{test_store}', str(store)).replace('{derived_data}', str(derived))
            .replace('{test_port}', '0') for arg in command]


def validate(route, project, contract):
    plan = route['integration']
    if (route['engine'] != 'delivery' or 'console_scope' in route
            or project.get('integration_sha256') != sha(plan)
            or type(route.get('allowed_incident_ids')) is not list or len(route['allowed_incident_ids']) != 1
            or set(plan) != {'repository', 'base', 'heads', 'regression', 'interaction', 'resources'}
            or plan['repository'] != project['delivery']['repository']):
        raise ValueError('Separate pinned integration route and incident required')
    rules.revision(plan['base'])
    rules.resources(plan['resources'])
    if 'validation' in project and 'simulator' not in plan['resources']:
        raise ValueError('Mobile integration requires the simulator lease')
    checks = contract['checks']
    indices = [plan['regression'], plan['interaction']]
    if (any(type(i) is not int or not 0 <= i < len(checks) for i in indices)
            or checks[indices[0]] == checks[indices[1]]):
        raise ValueError('Distinct full regression and interaction checks required')
    heads = plan['heads']
    if type(heads) is not list or len(heads) < 2:
        raise ValueError('Ordered integration inputs required')
    branches = [project['delivery'][k] for k in ('base', 'head')]
    for source in heads:
        if (set(source) != {'work_item', 'branch', 'head', 'reads', 'writes', 'interfaces', 'human'}
                or type(source['human']) is not bool):
            raise ValueError('Explicit source and decision policy required')
        digest(source['work_item'])
        rules.revision(source['head'])
        branches.append(source['branch'])
    if (any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./-]*', b) or '..' in b for b in branches)
            or len({b.casefold() for b in branches}) != len(branches)
            or any(len({s[k] for s in heads}) != len(heads) for k in ('work_item', 'head'))):
        raise ValueError('Distinct branches, revisions and work items required')
    rules.independent(heads)
    if {path for s in heads for path in s['writes']} != set(contract['allowed_paths']):
        raise ValueError('Preparation scope must match approved files')


def lineage(plan, combined=None):
    return dict(repository=plan['repository'], base=plan['base'], plan_digest=sha(plan),
                heads=[{k: s[k] for k in ('work_item', 'branch', 'head', 'human')} for s in plan['heads']],
                combined=combined)


def check_refs(root, cfg, plan, candidate):
    if repository_identity(git(root, 'remote', 'get-url', cfg['remote'])) != plan['repository']:
        raise ValueError('Integration remote identity changed')
    expected = {cfg['base']: plan['base'], **{s['branch']: s['head'] for s in plan['heads']}}
    if candidate:
        expected[cfg['head']] = candidate
    raw = git(root, 'ls-remote', '--heads', cfg['remote'],
              *['refs/heads/' + b for b in [*expected, cfg['head']]])
    actual = {ref.removeprefix('refs/heads/'): head for head, ref in
              (line.split() for line in raw.splitlines())}
    if actual != expected:
        raise ValueError('Integration base, source or candidate ref changed')


def check_sources(root, cfg, plan):
    if git(root, 'rev-parse', '--is-shallow-repository') != 'false':
        raise ValueError('Complete integration history required')
    for source in plan['heads']:
        head = source['head']
        state, report = rules.verified_source(source['work_item'], plan['repository'], head,
                                              human=source['human'])
        other = Path(state['target'])
        if (other == root or other in root.parents or root in other.parents
                or report['source_branch'] != source['branch'] or report['target_branch'] != cfg['base']
                or report['target_sha'] != plan['base']):
            raise ValueError('Source checkout, branch or base differs')
        for name in source['reads']:
            for checkout in (root, other):
                path = checkout / name
                if path.resolve() != path or (path.is_file() and path.stat().st_nlink != 1):
                    raise ValueError('Read scope contains a path alias')
        rules.require_ancestor(root, plan['base'], head)
        history = rules.changes(root, 'log', '-m', '--format=', plan['base'] + '..' + head)
        if not history or history - set(source['writes']):
            raise ValueError('Committed source paths outside pinned scope')
        for path in history:
            rules.regular_path(root, path)
            rules.regular_path(other, path)
        for tree in (plan['base'], head):
            records = git(root, '--literal-pathspecs', '--no-replace-objects', 'ls-tree', '-rz',
                          tree, '--', *sorted(history))
            if any(not row.startswith(('100644 blob ', '100755 blob '))
                   for row in records.split('\0') if row):
                raise ValueError('Nonregular object in integration scope')


def check_decisions(plan):
    for source in plan['heads']:
        rules.verified_source(source['work_item'], plan['repository'], source['head'], human=source['human'])


def verify_current(state, plan, project):
    """Freshness gate for a new human decision. Polling never contacts remotes."""
    root = Path(state['target'])
    cfg = project['delivery']
    head = state['source_sha']
    if (state.get('integration') != lineage(plan, head)
            or git(root, 'branch', '--show-current') != cfg['head'] or git(root, 'status', '--porcelain')):
        raise ValueError('Integration lineage or checkout changed')
    import delivery_handoff as handoff
    report = handoff.read(state['report'])
    if not handoff.ready(report) or report['identity'].get('integration') != state['integration']:
        raise ValueError('Combined delivery evidence differs')
    handoff.validate_report(state['report'], report)
    check_sources(root, cfg, plan)
    check_refs(root, cfg, plan, head)


def run(delivery, folder, state, plan):
    import workflow_jobs as jobs
    d = delivery
    cfg = d.project['delivery']
    root = d.root
    base = plan['base']
    if (state['baseline_head'] != base or state['baseline_branch'] != cfg['head']
            or d.state['baseline_head'] != base or d.state['base_sha'] != base
            or d.state.get('remote_head') or d.state['attempts']
            or git(root, 'status', '--porcelain', '--ignored')
            or git(root, 'rev-parse', 'HEAD') != base):
        raise ValueError('Fresh isolated checkout of approved base required')
    check_sources(root, cfg, plan)
    check_refs(root, cfg, plan, None)
    d.budget.cycle()
    d.recorder_at(d.dir / 'integration')
    d.state['attempts'].append(dict(cycle=d.state['budget']['cycles'], folder=str(d.recorder.folder),
                                    origin='integration'))
    d.checkpoint('preparing_integration')
    def authority():
        _, current, _, route, target = jobs.load(state['id'])
        if (current['status'] not in ('running', 'delivering') or route['integration'] != plan
                or target != root or current['authority'] != state['authority']):
            raise ValueError('Original integration approval changed')
        jobs.remaining(state)

    previous = base
    for i, source in enumerate(plan['heads']):
        authority()
        head = source['head']
        if (git(root, 'rev-parse', 'HEAD') != previous or git(root, 'branch', '--show-current') != cfg['head']
                or git(root, 'status', '--porcelain')):
            raise ValueError('Integration checkout moved')
        check_refs(root, cfg, plan, None)
        command = ['git', '--no-replace-objects', '-c', 'rerere.enabled=false', 'merge',
                   '--no-ff', '--no-edit', '--no-gpg-sign', head]
        if d.recorder.command(command, 'combine-' + str(i), cap=60):
            raise ValueError('Integration conflict or preparation failure. Preserve dedicated checkout')
        combined = git(root, 'rev-parse', 'HEAD')
        if git(root, '--no-replace-objects', 'show', '-s', '--format=%P', combined).split() != [previous, head]:
            raise ValueError('Combined parents differ from ordered plan')
        def entries(commit):
            return git(root, '--literal-pathspecs', '--no-replace-objects', 'ls-tree', '-rz',
                       commit, '--', *source['writes'])

        if entries(combined) != entries(head):
            raise ValueError('Combined paths differ from approved source tree')
        if rules.changes(root, 'diff', previous, combined) - set(source['writes']):
            raise ValueError('Merge changed paths outside this source scope')
        previous = combined
    record = lineage(plan, combined)
    state['integration'] = d.state['integration'] = record
    durable(d.recorder.folder / 'lineage.json', record, exclusive=True)
    d.persist()
    jobs.checkpoint(folder, state, 'delivering', engine_state=str(d.state_file))
    before = manifest(root)['digest']

    def guard():
        authority()
        d.guard()
        if (git(root, 'rev-parse', 'HEAD') != combined or git(root, 'branch', '--show-current') != cfg['head']
                or git(root, 'status', '--porcelain') or manifest(root)['digest'] != before):
            raise ValueError('Combined revision changed')
        d.publisher.scope()
        check_sources(root, cfg, plan)
        check_refs(root, cfg, plan, d.state.get('published_sha'))

    d.publisher.integration_guard = guard
    # A failed gate preserves the exact checkout. No implementation or repair.
    for step in (d.checks_and_validate, d.publish_unaccepted_candidate, d.review, d.publish_and_check):
        guard()
        feedback = step()
        if feedback:
            d.state['feedback'] = feedback
            d.checkpoint('decision_required')
            raise ValueError('Integration gate blocked: ' + step.__name__)
    guard()
