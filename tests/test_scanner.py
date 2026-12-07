import json
import os
from pathlib import Path
from quantumshift.discovery import scan
from quantumshift.report import to_json
from quantumshift.evaluate import evaluate
from quantumshift.cli import main

FIXTURES = Path(__file__).parent / 'fixtures' / 'scan'

def test_fixture_labels_and_determinism():
    result = scan(FIXTURES)
    labels = json.loads((FIXTURES / 'expected.json').read_text())
    assert evaluate(labels, result) == {'labeled_cases': 2, 'tp': 8, 'fp': 0, 'fn': 0, 'precision': 1.0, 'recall': 1.0}
    assert to_json(result) == to_json(scan(FIXTURES))
    assert len({finding['rule_id'] for finding in result['findings']}) == 7

def test_invalid_files_and_exclusions(tmp_path):
    (tmp_path / 'good.py').write_text('from cryptography.hazmat.primitives.asymmetric import rsa\nk = rsa.generate_private_key()\n')
    (tmp_path / 'broken.py').write_text('def ???')
    (tmp_path / 'bytes.py').write_bytes(b'\xff')
    (tmp_path / 'large.py').write_text('x' * 1000)
    (tmp_path / 'node_modules').mkdir()
    (tmp_path / 'node_modules' / 'ignored.py').write_text('invalid ?')
    report = scan(tmp_path, 200)
    assert report['coverage'] == {'eligible_python_files': 4, 'parsed_python_files': 1, 'skipped_python_files': 3}
    assert {w['code'] for w in report['warnings']} == {'syntax_error', 'invalid_utf8', 'oversized'}
    assert len(report['findings']) == 1

def test_symlinks_not_followed(tmp_path):
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'external.py').write_text('external secret')
    root = tmp_path / 'root'
    root.mkdir()
    (root / 'linked').symlink_to(outside, target_is_directory=True)
    (root / 'file.py').symlink_to(outside / 'external.py')
    report = scan(root)
    assert report['coverage']['eligible_python_files'] == 1
    assert [w['code'] for w in report['warnings']] == ['symlink', 'symlink']
    assert 'external secret' not in to_json(report)

def test_cli_empty_and_invalid(tmp_path, capsys):
    assert main(['scan', str(tmp_path)]) == 0
    out = capsys.readouterr()
    assert 'No findings' in out.out and 'Limited coverage' in out.out
    assert main(['scan', str(tmp_path / 'missing')]) == 2
    out = capsys.readouterr()
    assert not out.out and 'error' in out.err

def test_evaluation_duplicate_and_empty():
    import pytest
    item = {'path': 'a.py', 'line': 1, 'rule_id': 'x'}
    with pytest.raises(ValueError):
        evaluate({'cases': [], 'findings': [item, item]}, {'findings': []})
    result = evaluate({'cases': [], 'findings': []}, {'findings': []})
    assert result['precision'] is None and result['recall'] is None

def test_scope_and_reassignment():
    from quantumshift.python_scan import scan_python
    source = '''from cryptography.hazmat.primitives.asymmetric import rsa\nkey = rsa.generate_private_key()\ndef work():\n    key.sign(data)\n    local = rsa.generate_private_key()\n    local = object()\n    local.sign(data)\n'''
    assert [f['rule_id'] for f in scan_python('x.py', source)] == ['PY-RSA-KEYGEN', 'PY-RSA-KEYGEN']

def test_unreadable_file_is_skipped(tmp_path, monkeypatch):
    path = tmp_path / 'denied.py'
    path.write_text('x = 1')
    original = Path.open
    def open_file(self, *args, **kwargs):
        if self == path:
            raise PermissionError('denied')
        return original(self, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', open_file)
    report = scan(tmp_path)
    assert report['coverage'] == {'eligible_python_files': 1, 'parsed_python_files': 0, 'skipped_python_files': 1}
    assert report['warnings'][0]['code'] == 'unreadable'

def test_import_shadowed_by_parameter():
    from quantumshift.python_scan import scan_python
    source = 'from cryptography.hazmat.primitives.asymmetric import rsa\ndef f(rsa):\n    rsa.generate_private_key()\n'
    assert scan_python('x.py', source) == []

def test_json_cli_and_invalid_arguments(tmp_path, capsys):
    (tmp_path / 'a.py').write_text('from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key as gen\nk = gen()\n')
    assert main(['scan', str(tmp_path), '--format', 'json']) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert captured.err == ''
    assert result['findings'][0]['rule_id'] == 'PY-RSA-KEYGEN'
    assert result['findings'][0]['line'] == 2
    assert result['findings'][0]['column'] == 5
    import pytest
    with pytest.raises(SystemExit) as error:
        main(['scan', str(tmp_path), '--max-file-bytes', '0'])
    assert error.value.code == 2

def test_unicode_column_and_reassignments():
    from quantumshift.python_scan import scan_python
    source = '''from cryptography.hazmat.primitives.asymmetric import rsa\né = 0; k = rsa.generate_private_key()\nk += x\nk.sign(data)\nk = rsa.generate_private_key()\ndel k\nk.sign(data)\n'''
    findings = scan_python('a.py', source)
    assert [item['rule_id'] for item in findings] == ['PY-RSA-KEYGEN', 'PY-RSA-KEYGEN']
    assert findings[0]['column'] == 12

def test_duplicate_observations_are_false_positives():
    item = {'path': 'a.py', 'line': 1, 'rule_id': 'x'}
    result = evaluate({'cases': ['a.py'], 'findings': [item]}, {'findings': [item, item]})
    assert (result['tp'], result['fp'], result['fn']) == (1, 1, 0)

def test_scan_never_changes_target(tmp_path):
    file = tmp_path / 'a.py'
    file.write_text('x = 1\n')
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    scan(tmp_path)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before
