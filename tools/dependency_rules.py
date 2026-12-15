"""Static prerequisites, local resource leases and publication scope."""
from contextlib import contextmanager, ExitStack
from itertools import combinations
from pathlib import Path
import re
import unicodedata

import shared_dispatch as shared
from delivery_evidence import git
from development_loop import lock


def revision(value):
    if type(value) is not str or not re.fullmatch('[a-f0-9]{40}', value):
        raise ValueError('Full pinned Git commit required')
    return value


def prerequisites(task):
    from shared_journal import digest
    delivery = task.get('depends_on', [])
    code, human = (task.get(key, {}) for key in ('code_requires', 'human_requires'))
    if (type(delivery) is not list or type(code) is not dict or type(human) is not dict
            or not all(type(name) is str for name in delivery) or len(set(delivery)) != len(delivery)):
        raise ValueError('Malformed prerequisites')
    for head in code.values():
        revision(head)
    for edge in human.values():
        if type(edge) is not dict or set(edge) != {'head', 'work_item'}:
            raise ValueError('A human edge requires a revision and work item')
        revision(edge['head'])
        digest(edge['work_item'])
    return sorted(set(delivery) | set(code) | set(human))


def graph(tasks):
    visiting, done = set(), set()

    def visit(name):
        if name not in tasks or name in visiting:
            raise ValueError('Unknown or cyclic dependency')
        if name in done:
            return
        visiting.add(name)
        for parent in prerequisites(tasks[name]):
            visit(parent)
        visiting.remove(name)
        done.add(name)

    for name in tasks:
        visit(name)


def verified_source(key, repository, head, *, human):
    """Read current W3 proof and any existing decision, never accept request claims."""
    import workflow_jobs as jobs
    import delivery_handoff as handoff
    from goal_sequence import verified
    state = jobs.status(key)
    if (state['engine'] != 'delivery' or not state['canRetest'] or state.get('source_sha') != head
            or not verified(dict(id=key, advance_on='human_pass' if human else 'verified_delivery'), state)):
        raise ValueError('Missing current delivery or human decision')
    note = state.get('retest')
    if note and note.get('work_item') != key:
        raise ValueError('Foreign human decision')
    path = jobs.private(state['report'])
    report = jobs.read(path)
    if (str(path) not in state['proof'] or not handoff.ready(report)
            or report['repository'] != repository or report['source_sha'] != head
            or report['reviewed_digest'] != state['candidate_digest']):
        raise ValueError('Source report identity differs')
    handoff.validate_report(path, report)
    return state, report


def require_ancestor(target, head, baseline):
    if git(target, '--no-replace-objects', 'merge-base', revision(head), revision(baseline)) != head:
        raise ValueError('Code dependency missing from approved baseline')


def verify_edges(task, tasks, jobs, approved):
    for name in prerequisites(task):
        receipt = jobs[name]['receipt']
        if jobs[name]['phase'] != 'delivered':
            raise ValueError('Delivery has not been verified')
        if name in task.get('code_requires', {}):
            head = task['code_requires'][name]
            if tasks[name]['group'] != task['group'] or receipt['head'] != head:
                raise ValueError('Wrong code delivery revision or repository')
            require_ancestor(Path(task['target']), head, approved['head'])
        if name in task.get('human_requires', {}):
            edge = task['human_requires'][name]
            if receipt['head'] != edge['head']:
                raise ValueError('Human decision is for a different delivery')
            verified_source(edge['work_item'], tasks[name]['group'], edge['head'], human=True)


class ResourceBusy(BlockingIOError):
    pass


def resources(names):
    from shared_journal import identifier
    if type(names) is not list or len(names) != len(set(names)):
        raise ValueError('Unique resource names required')
    for name in names:
        identifier(name)
    return sorted(names)


@contextmanager
def leases(controller, names):
    for name in resources(names):
        shared.check(resource=name)
    with local_leases(controller, names):
        yield


@contextmanager
def local_leases(controller, names):
    """Same nonblocking lock primitive as queue target locks. No task edge or grant."""
    from review_intake import sha
    with ExitStack() as stack:
        for name in resources(names):
            folder = controller / '.local/locks'
            folder.mkdir(parents=True, exist_ok=True)
            try:
                stack.enter_context(lock(folder / ('resource-' + sha(name))))
            except BlockingIOError as error:
                raise ResourceBusy('Resource in use: ' + name) from error
        yield


def path_parts(name):
    if (type(name) is not str or not name or '\\' in name or ':' in name
            or any(ord(c) < 32 for c in name)):
        raise ValueError('Unsafe relative path')
    parts = tuple(unicodedata.normalize('NFC', p).casefold() for p in name.split('/'))
    if any(p in ('', '.', '..', '.local', '.git') or p.endswith((' ', '.')) for p in parts):
        raise ValueError('Unsafe path component')
    return parts


def regular_path(root, name):
    path_parts(name)
    path = root / name
    if (path.resolve() != path or path.is_symlink()
            or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))):
        raise ValueError('Redirected or nonregular publication path')
    return path


def independent(scopes):
    """Directory claims cover descendants. Interface names are exclusive across paths."""
    normalized = []
    for scope in scopes:
        reads, writes, interfaces = (scope[key] for key in ('reads', 'writes', 'interfaces'))
        if not writes or not all(type(v) is list for v in (reads, writes, interfaces)):
            raise ValueError('Explicit read, write and interface scope required')
        access = [(path_parts(p), True) for p in writes] + [(path_parts(p), False) for p in reads]
        if len({p for p, _ in access}) != len(access):
            raise ValueError('Duplicate path or alias')
        names = {name.casefold() for name in resources(interfaces)}
        normalized.append((access, names))
    for (left, a), (right, b) in combinations(normalized, 2):
        if a & b:
            raise ValueError('Overlapping schema or API ownership')
        for x, write_x in left:
            for y, write_y in right:
                n = min(len(x), len(y))
                if (write_x or write_y) and x[:n] == y[:n]:
                    raise ValueError('Overlapping write or read/write scope')


def changes(root, *args):
    # Status precedes every path so git()'s surrounding whitespace trim cannot
    # change a filename. Disabling rename detection exposes both endpoints.
    raw = git(root, '--no-replace-objects', *args, '--name-status', '--no-renames', '-z', '--')
    if not raw:
        return set()
    fields = raw.split('\0')
    if fields.pop() or len(fields) % 2 or any(v not in ('A', 'M', 'D', 'T') for v in fields[::2]):
        raise ValueError('Ambiguous Git path inventory')
    return set(fields[1::2])


class OutsideScope(ValueError):
    pass


def publication_paths(root, baseline, allowed):
    committed = changes(root, 'diff', baseline, 'HEAD')
    if committed or git(root, 'rev-parse', 'HEAD') != baseline:
        # Include intermediate changes later reverted on the outgoing branch.
        # Exclude the already approved base side of legacy refresh merges.
        committed |= changes(root, 'log', '--format=', '--no-merges', baseline + '..HEAD')
    staged = changes(root, 'diff', '--cached')
    unstaged = changes(root, 'diff')
    raw = git(root, 'ls-files', '-t', '-z', '--others', '--exclude-standard')
    new = {entry[2:] for entry in raw.split('\0') if entry}
    net = changes(root, 'diff', baseline) | new
    if staged - net:
        raise ValueError('Index contains changes absent from reviewed working files')
    touched = committed | staged | unstaged | new | net
    if touched - set(allowed):
        raise OutsideScope('Changes outside authorized paths: ' + ', '.join(sorted(touched - set(allowed))))
    for name in touched:
        regular_path(root, name)
    return sorted(net)
