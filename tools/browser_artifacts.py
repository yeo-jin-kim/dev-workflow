"""Declared validator outputs are evidence, never mutable harness inputs."""
import hashlib
from pathlib import Path
from development_loop import save


def hashes(directory):
    directory = Path(directory).resolve()
    result = {}
    for path in directory.rglob('*'):
        if path.is_symlink():
            raise ValueError('Symlink browser evidence refused')
        if path.is_file():
            result[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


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
    before = hashes(directory)
    if any(name in before for name in outputs(cfg)):
        raise ValueError('Validator output overlaps existing browser input')
    return before


def seal(attempt, cfg, before):
    after = hashes(Path(attempt) / 'browser')
    names = outputs(cfg)
    if any(name not in after for name in names):
        raise ValueError('Declared validator output missing')
    generated = {name: after.pop(name) for name in names}
    if after != before:
        raise ValueError('Validator changed browser inputs or created undeclared output')
    save(Path(attempt) / 'browser-validator-artifacts.json', {'schema_version': 1, 'inputs': before, 'outputs': generated})


def verify(attempt, cfg, files):
    """Strict old policies remain valid without a new receipt."""
    import json
    names = outputs(cfg)
    receipt = Path(attempt) / 'browser-validator-artifacts.json'
    if not names and not receipt.exists():
        return files
    data = json.loads(receipt.read_text())
    current = dict(files)
    if data.get('schema_version') != 1 or set(data.get('outputs', {})) != set(names):
        raise ValueError('Validator output receipt does not match policy')
    for name in names:
        if current.pop(name, None) != data['outputs'][name]:
            raise ValueError('Validator output missing or changed')
    if current != data.get('inputs'):
        raise ValueError('Validator inputs changed')
    return current
