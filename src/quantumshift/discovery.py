"""Traverse a local tree without following symlinks or executing source."""
import os
from pathlib import Path
from .rules import EXCLUSIONS
from .python_scan import scan_python

def scan(root, max_file_bytes=1048576):
    root = Path(root)
    findings, warnings = [], []
    counts = {'eligible_python_files': 0, 'parsed_python_files': 0, 'skipped_python_files': 0}
    def warn(path, code):
        warnings.append({'path': path.relative_to(root).as_posix(), 'code': code, 'message': code.replace('_', ' ')})
    def walk(directory):
        try:
            with os.scandir(directory) as entries:
                entries = sorted(entries, key=lambda entry: entry.name)
        except OSError:
            if directory != root:
                warn(directory, 'unreadable')
            else:
                raise
            return
        for entry in entries:
            path = Path(entry.path)
            try:
                if entry.is_symlink():
                    warn(path, 'symlink')
                    if path.suffix == '.py':
                        counts['eligible_python_files'] += 1
                        counts['skipped_python_files'] += 1
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in EXCLUSIONS:
                        walk(path)
                    continue
                if not entry.is_file(follow_symlinks=False) or path.suffix != '.py':
                    continue
                counts['eligible_python_files'] += 1
                with path.open('rb') as stream:
                    raw = stream.read(max_file_bytes + 1)
                if len(raw) > max_file_bytes:
                    code = 'oversized'
                else:
                    try:
                        source = raw.decode('utf-8')
                    except UnicodeDecodeError:
                        code = 'invalid_utf8'
                    else:
                        try:
                            findings.extend(scan_python(path.relative_to(root).as_posix(), source))
                        except SyntaxError:
                            code = 'syntax_error'
                        else:
                            counts['parsed_python_files'] += 1
                            continue
                counts['skipped_python_files'] += 1
                warn(path, code)
            except OSError:
                if path.suffix == '.py':
                    # The file may have failed before it was counted.
                    if not entry.is_symlink():
                        counts['skipped_python_files'] += 1
                        if counts['eligible_python_files'] < counts['parsed_python_files'] + counts['skipped_python_files']:
                            counts['eligible_python_files'] += 1
                warn(path, 'unreadable')
    walk(root)
    findings.sort(key=lambda x: (x['path'], x['line'], x['column'], x['rule_id']))
    warnings.sort(key=lambda x: (x['path'], x['code']))
    return {'schema_version': '1.0', 'scope': {'languages': ['python'], 'exclusions': EXCLUSIONS,
            'limitations': ['Python syntax-only; no cross-function dataflow']}, 'coverage': counts,
            'findings': findings, 'warnings': warnings}
