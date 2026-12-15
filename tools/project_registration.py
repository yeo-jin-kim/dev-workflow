"""Prepare a disabled entry for the existing console registry. Never launch target code."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import workflow_jobs as jobs
from review_intake import control_file, strict_read as read, durable as save


def git(root, *args):
    return subprocess.check_output(
        ['git', '--no-optional-locks', '-c', 'core.fsmonitor=false', '-C', str(root), *args],
        text=True, timeout=20).strip()


def inside(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError('Relative public path required')
    path = root
    for part in name.rstrip('/').split('/'):
        if not part or part.startswith('.'):
            raise ValueError('Hidden or escaping path')
        path /= part
        if path.is_symlink():
            raise ValueError('Symlink in registration path')
    return path


def inspect_project(profile, target, *, registered_head=None):
    profile = control_file(str(profile), 'projects')
    cfg = read(profile)
    slug = cfg['id']
    if (cfg['schema_version'] != 1 or cfg['enabled'] is not False
            or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,39}', slug)
            or profile != jobs.ROOT / 'projects' / (slug + '.json')):
        raise ValueError('Canonical disabled project profile required')
    contract = control_file(cfg['contract'], 'contracts')
    policy = read(contract)
    if (contract.parent != jobs.ROOT / 'contracts' / slug or policy['project'] != slug
            or policy['schema_version'] != 1 or policy['stage'] != 'registration_only'
            or any(policy[k] is not False for k in ('execution_authorized','merge_authorized','deployment_authorized'))
            or not all(policy[k] for k in ('documentation','required_validation','review','activation_blockers'))):
        raise ValueError('Registration contract cannot authorize execution')
    root = Path(target).absolute()
    if root.resolve(strict=True) != root or root == jobs.ROOT or root in jobs.ROOT.parents or jobs.ROOT in root.parents:
        raise ValueError('Separate canonical checkout required')
    if not (root / '.git').exists() or Path(git(root, 'rev-parse', '--show-toplevel')).resolve() != root:
        raise ValueError('Target must be the Git root')
    delivery = cfg['delivery']
    remote, base, repo = (delivery[k] for k in ('remote','base','repository'))
    if (delivery['mode'] != 'branch_report' or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]*', remote)
            or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_./-]*', base)
            or not re.fullmatch(r'[\w.-]+/[\w.-]+', repo)):
        raise ValueError('Invalid publication policy')
    allowed = {prefix + repo + suffix for prefix in ('https://github.com/', 'git@github.com:') for suffix in ('', '.git')}
    for options in ([], ['--push']):
        if git(root, 'remote', 'get-url', *options, '--all', remote) not in allowed:
            raise ValueError('Unexpected remote identity')
    head = git(root, 'rev-parse', 'HEAD')
    stale = (registered_head is not None and registered_head != head)
    if (stale or git(root, 'branch', '--show-current') != base or
            git(root, 'rev-parse', 'refs/remotes/' + remote + '/' + base) != head or
            git(root, 'status', '--porcelain', '--untracked-files=normal')):
        if registered_head is None:
            raise ValueError('Clean checkout matching cached remote base required')
        stale = True
    env = cfg['environment']
    cwd = inside(root, env['cwd'])
    for prefix in cfg['allowed_prefixes']:
        inside(root, prefix)
    inputs = cfg['documentation'] + cfg['protected_files']
    if (not cfg['documentation'] or not cfg['allowed_prefixes'] or not env['scripts']
            or not set(env['scripts']).issubset(policy['required_validation'])):
        raise ValueError('Scope, documentation and checks required')
    if stale:
        # Only a previously validated binding may be displayed. Never inspect
        # unfinished package contents or treat this as a fresh registration.
        if not re.fullmatch('[0-9a-f]{40}', registered_head):
            raise ValueError('Invalid registered revision')
        hashes = {}
        for name in inputs:
            inside(root, name)
            data = subprocess.check_output(
                ['git', '-C', str(root), 'cat-file', 'blob', registered_head + ':' + name],
                timeout=20)
            hashes[name] = hashlib.sha256(data).hexdigest()
        return cfg, policy, binding_for(profile, root, registered_head, cfg, policy, hashes), True
    for name in inputs:
        if not inside(root, name).is_file() or git(root, 'ls-files', '--', name) != name:
            raise ValueError('Missing tracked input: ' + name)
    if str((cwd / 'package.json').relative_to(root)) not in cfg['protected_files']:
        raise ValueError('Unprotected package manifest')
    package = read(cwd / 'package.json')
    if package.get('name') != env['package'] or not all(package.get('scripts', {}).get(k) for k in env['scripts']):
        raise ValueError('Package or required checks differ')
    hashes = {name: hashlib.sha256(inside(root, name).read_bytes()).hexdigest() for name in inputs}
    if head != git(root, 'rev-parse', 'HEAD'):
        raise ValueError('Checkout changed during inspection')
    return cfg, policy, binding_for(profile, root, head, cfg, policy, hashes), False


def binding_for(profile, root, head, cfg, policy, hashes):
    return {'profile': str(profile.relative_to(jobs.ROOT)), 'project': cfg['id'],
            'target': str(root), 'head': head, 'policy_digest': jobs.sha([cfg, policy, hashes])}


class Prepared:
    """A non-executable project in the same operator registry."""
    def __init__(self, slug, path):
        self.path = control_file(str(path), 'projects')
        if self.path != jobs.ROOT / 'projects/.local' / self.path.name:
            raise ValueError('Private project registration required')
        binding = read(self.path)
        if self.path != binding_path(binding):
            raise ValueError('Invalid binding digest')
        self.cfg, self.policy, current, self.stale = inspect_project(
            binding['profile'], binding['target'], registered_head=binding['head'])
        if binding != current or slug != current['project']:
            raise ValueError('Stale or renamed registration')
        if self.stale:
            self.cfg = dict(self.cfg, description='Checkout changed. Prepare again before use. / 작업 폴더 변경으로 재점검이 필요합니다.')
            self.policy = dict(self.policy, activation_blockers=['checkout_drift'] + self.policy['activation_blockers'])
        self.target = Path(current['target'])
        self.root = jobs.private(jobs.ROOT / '.local/development-console')
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)

    def listing(self):
        return []


def binding_path(binding):
    return jobs.ROOT / 'projects/.local' / ('registration-' + jobs.sha(binding) + '.json')


def persist(path, value):
    if path.parent.is_symlink() or path.is_symlink() or path.resolve() != path:
        raise ValueError('Unsafe local registry path')
    if path.exists():
        if read(path) != value:
            raise ValueError('Existing registration differs')
    else:
        save(path, value, exclusive=True)


def register(profile, target, registry=None):
    from development_console import registered_projects
    cfg, policy, binding, _ = inspect_project(profile, target)
    slug = binding['project']
    spec = {'schema_version': 1, 'default': slug, 'projects': {}}
    if registry:
        source = control_file(str(registry), 'projects')
        original = read(source)
        apps, _ = registered_projects(registry=source)
        if original != read(source):
            raise ValueError('Registry changed')
        spec = original
        for app in apps.values():
            root = Path(binding['target'])
            if root == app.target or root in app.target.parents or app.target in root.parents:
                raise ValueError('Overlapping registration')
    if slug in spec['projects'] or len(spec['projects']) >= 8:
        raise ValueError('Duplicate or full registry')
    path = binding_path(binding)
    persist(path, binding)
    spec['projects'][slug] = str(path.relative_to(jobs.ROOT))
    out = path.parent / ('registry-' + jobs.sha(spec) + '.json')
    persist(out, spec)
    prepared, _ = registered_projects(registry=out)
    if prepared[slug].stale:
        raise ValueError('Checkout changed during registration')
    return {'registry': str(out.relative_to(jobs.ROOT)), 'project': slug, 'head': binding['head'],
            'enabled': False, 'remote_verified_online': False, 'blockers': policy['activation_blockers'],
            'missing_tools': [k for k in cfg['environment']['tools'] if not shutil.which(k)]}


def owns_work_item(app, key):
    """Check ownership against immutable allocation before exposing state or proof."""
    if not app.cfg['enabled']:
        return False
    try:
        state = read(jobs.private(jobs.location(key) / 'state.json'))
        if state['id'] != key or state['target'] != str(app.target):
            return False
        jobs.check_allocation(state)
        return state['authority']['files'].get(str(app.path)) == hashlib.sha256(app.path.read_bytes()).hexdigest()
    except (ValueError, OSError, KeyError, TypeError):
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', required=True)
    parser.add_argument('--target', required=True)
    parser.add_argument('--registry')
    args = parser.parse_args()
    print(json.dumps(register(args.profile, args.target, args.registry), indent=2))
