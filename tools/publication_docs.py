"""Keep private verification references out of new, publishable documentation."""
import html
from pathlib import Path
import re
from urllib.parse import unquote

from delivery_evidence import Halt, git
from dependency_rules import regular_path


GUIDANCE = (
    'Keep operator evidence private. In repository documentation describe checks, '
    'results and limitations in both languages. Link only repository-relative source, '
    'tests and documentation or public references. Refer to the separate verification '
    'report in words. Never include machine-local URLs, absolute workstation paths, '
    'controller evidence paths, work item IDs or private run IDs in tracked documents.'
)
_DOCS = {'.md', '.markdown', '.mdx', '.rst', '.txt', '.adoc', '.asciidoc', '.htm', '.html'}
_PRIVATE = re.compile(
    # Only identifier boundaries use ASCII. Keep Unicode whitespace in paths.
    r'(?a:\bWorkflow-Run)\s*:\s*\S+|(?a:\bconsole-[0-9a-f]{32}\b)'
    r'|(?a:\bfile):\s*/|(?:^|[\s(<\x60\[=\x22\x27])(?:[a-z]:)?/(?:users|home|private/(?:tmp|var)|tmp)/'
    r'|(?:^|[^\w.])\.(?:codex/worktrees|local/(?:work-items|operational-cycle|work-allocations))(?:/|\b)'
    r'|(?:^|[^\w.])delivery/(?:attempt-\d+|state\.json|reports/)',
    re.IGNORECASE,
)


def _inspect(name, lines, private_ids):
    for line in lines:
        value = unquote(html.unescape(line)).replace('\\', '/')
        if _PRIVATE.search(value) or any(key in value.casefold() for key in private_ids):
            # The rejected line may itself contain private information.
            raise Halt('publication_blocked', f'Remove private verification references from {name}. ' + GUIDANCE)


_DIFF_OPTIONS = ('--no-color', '--no-ext-diff', '--no-textconv', '--no-renames', '--text', '--unified=0')


def _private_ids(state):
    folder = Path(state['state_dir'])
    keys = [str(folder).casefold(), state['run_id'].casefold()]
    if folder.parent.parent.name == 'work-items':
        keys.append(folder.parent.name.casefold())
    return keys


def _additions(diff):
    # Combined merge diffs mark each parent separately. Check only additions
    # absent from every parent, preserving lines inherited from remote history.
    columns = 1
    for line in diff.splitlines():
        if line.startswith('@@'):
            columns = len(line) - len(line.lstrip('@')) - 1
        elif line.startswith('+' * columns):
            yield line[columns:]


def check_documents(root, baseline, paths, state):
    """Check tracked and untracked candidate documents before staging."""
    keys = _private_ids(state)
    for name in paths:
        if Path(name).suffix.lower() not in _DOCS:
            continue
        path = regular_path(root, name)
        if git(root, '--literal-pathspecs', 'ls-files', '--others', '--exclude-standard', '--', name):
            _inspect(name, path.read_text(encoding='utf-8').splitlines(), keys)
        diff = git(root, '--no-replace-objects', '--literal-pathspecs', 'diff', *_DIFF_OPTIONS,
                   baseline, '--', name)
        _inspect(name, _additions(diff), keys)


def check_outgoing(root, head, base, remote, state):
    """The local starting revision may already contain unpublished commits."""
    if head in (base, remote):
        return
    revisions = [head, '^' + base]
    if remote:
        revisions.append('^' + remote)
    # Include all outgoing paths, even those deleted before the final tree.
    specs = [':(glob,icase)**/*' + ext for ext in sorted(_DOCS)]
    history = git(root, '--no-replace-objects', 'log', '--format=', '--full-history', '-c',
                  '-p', *_DIFF_OPTIONS, *revisions, '--', *specs)
    keys = _private_ids(state)
    _inspect('outgoing documentation history', _additions(history), keys)
    messages = git(root, '--no-replace-objects', 'log', '--format=%B', *revisions, '--')
    _inspect('outgoing commit messages', messages.splitlines(), keys)
