"""Declared validator outputs are evidence, never mutable harness inputs."""
import hashlib
from pathlib import Path
from development_loop import save


def tree(directory):
    import stat
    directory = Path(directory)
    if directory.is_symlink():raise ValueError('Symlink browser root refused')
    directory = directory.resolve()
    result = {'.': {'type': 'directory', 'mode': stat.S_IMODE(directory.lstat().st_mode)}}
    for path in directory.rglob('*'):
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
            raise ValueError('Symlink or special browser evidence refused')
        metadata = {'type': 'file' if stat.S_ISREG(mode) else 'directory', 'mode': stat.S_IMODE(mode)}
        if metadata['type'] == 'file':metadata['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        result[path.relative_to(directory).as_posix()] = metadata
    return result


def hashes(directory):
    return {name: data['sha256'] for name,data in tree(directory).items() if data['type']=='file'}


def outputs(cfg):
    names = cfg.get('validator_outputs', [])
    if not isinstance(names, list) or len(names) != len(set(names)):
        raise ValueError('Unique validator output paths required')
    for name in names:
        if (not isinstance(name, str) or not name or Path(name).is_absolute()
                or any(p in {'..', '.'} for p in name.split('/'))
                or name == cfg.get('result_file', 'browser-result.json')):
            raise ValueError('Safe relative validator output paths required')
    return names


def prepare(directory, cfg):
    before = tree(directory)
    if any(name in before for name in outputs(cfg)):
        raise ValueError('Validator output overlaps existing browser input')
    return before


def seal(attempt, cfg, before):
    after = tree(Path(attempt) / 'browser')
    names = outputs(cfg)
    if any(name not in after or after[name]['type']!='file' for name in names):
        raise ValueError('Declared validator output missing')
    generated = {name: after.pop(name) for name in names}
    if after != before:
        raise ValueError('Validator changed browser inputs or created undeclared output')
    save(Path(attempt) / 'browser-validator-artifacts.json', {'schema_version': 2, 'inputs': before, 'outputs': generated})


def verify(attempt, cfg, files):
    """Strict old policies remain valid without a new receipt."""
    import json
    names = outputs(cfg)
    receipt = Path(attempt) / 'browser-validator-artifacts.json'
    if not names and not receipt.exists():
        return files
    data = json.loads(receipt.read_text())
    current = tree(Path(attempt) / 'browser') if data.get('schema_version')==2 else dict(files)
    if data.get('schema_version') not in {1,2} or set(data.get('outputs', {})) != set(names):
        raise ValueError('Validator output receipt does not match policy')
    for name in names:
        if current.pop(name, None) != data['outputs'][name]:
            raise ValueError('Validator output missing or changed')
    if current != data.get('inputs'):
        raise ValueError('Validator inputs changed')
    return {name: digest for name,digest in files.items() if name not in names}
