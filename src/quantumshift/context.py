"""Opt-in, bounded context from the scanned local source tree."""
from pathlib import Path, PurePosixPath
from .planning import PlanError

MAX_SOURCE_BYTES = 1_048_576
MAX_CONTEXT_BYTES = 8_192

def source_context(root, finding, radius=12):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise PlanError('invalid source root')
    relative = PurePosixPath(finding['path'])
    if relative.is_absolute() or not relative.parts or any(p in ('..', '.') for p in relative.parts):
        raise PlanError('invalid source path')
    path = root
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise PlanError('source path contains a symlink')
    try:
        if not path.is_file():
            raise PlanError('source file is unavailable')
        with path.open('rb') as file:
            raw = file.read(MAX_SOURCE_BYTES + 1)
        if len(raw) > MAX_SOURCE_BYTES:
            raise PlanError('source file exceeds limit')
        lines = raw.decode('utf-8').splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise PlanError('source file cannot be read') from exc
    line = finding['line']
    if line > len(lines) or lines[line - 1].strip()[:200] != finding['evidence']:
        raise PlanError('scan finding no longer matches source')
    start, end = max(1, line - radius), min(len(lines), line + radius)
    excerpt = '\n'.join(f'{i}: {lines[i - 1]}' for i in range(start, end + 1))
    if len(excerpt.encode('utf-8')) > MAX_CONTEXT_BYTES:
        raise PlanError('source context exceeds limit')
    return {'path': finding['path'], 'start_line': start, 'end_line': end, 'text': excerpt}
