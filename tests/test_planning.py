import json
import shlex
import sys
from pathlib import Path

import pytest
from quantumshift.cli import main
from quantumshift.discovery import scan
from quantumshift.model import ModelError
from quantumshift.planning import PlanError, build_plan

FIXTURES = Path(__file__).parent / 'fixtures' / 'scan'

@pytest.fixture
def report():
    return scan(FIXTURES)

def test_each_operation_has_specific_plan(report):
    for index, finding in enumerate(report['findings']):
        plan = build_plan(report, index)
        assert plan['facts'][0]['rule_id'] == finding['rule_id']
        assert plan['unknowns'] and plan['compatibility_checks'] and plan['model'] is None
        if finding['operation'] in ('encrypt', 'decrypt'):
            assert 'not a direct replacement' in plan['recommended_actions'][0]
        if finding['operation'] in ('sign', 'verify'):
            assert 'signature' in plan['recommended_actions'][0]
        if finding['algorithm'] == 'X25519':
            assert 'key establishment' in plan['recommended_actions'][0]

def test_invalid_report_fails_before_model(report):
    class Bomb:
        def suggest(self, request):
            raise AssertionError('provider called')
    with pytest.raises(PlanError):
        build_plan(report, -1, Bomb())
    with pytest.raises(PlanError):
        build_plan({'schema_version': '1.0', 'findings': [{'rule_id': 'bad'}]}, 0, Bomb())

def test_selected_context_and_evidence_opt_in(report):
    class Capture:
        def suggest(self, request):
            self.request = request
            return ['Review compatibility']
    provider = Capture()
    plan = build_plan(report, 0, provider, 'test', 'test-model')
    assert 'evidence' not in provider.request['finding']
    assert 'findings' not in provider.request
    assert provider.request['finding']['path'] == report['findings'][0]['path']
    assert plan['model']['status'] == 'unverified'
    build_plan(report, 0, provider, 'test', 'test-model', include_evidence=True)
    assert provider.request['finding']['evidence'] == report['findings'][0]['evidence']

def test_cli_mock_and_validation(report, tmp_path, capsys):
    path = tmp_path / 'report.json'
    path.write_text(json.dumps(report))
    assert main(['plan', str(path), '--finding', '0', '--mock-model', '--format', 'json']) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['model']['provider'] == 'mock'
    assert result['model']['status'] == 'unverified'
    assert main(['plan', str(path), '--finding', '0', '--model-command', 'anything']) == 2
    assert capsys.readouterr().out == ''
    assert main(['plan', str(path), '--finding', '100']) == 2
    assert capsys.readouterr().out == ''

def test_command_provider_end_to_end(report, tmp_path, capsys):
    path = tmp_path / 'report.json'
    path.write_text(json.dumps(report))
    script = tmp_path / 'provider.py'
    capture = tmp_path / 'request.json'
    script.write_text('import json,sys\nfrom pathlib import Path\nr=json.load(sys.stdin)\nPath(sys.argv[1]).write_text(json.dumps(r))\nprint(json.dumps({"suggestions":["Check the peer"]}))\n')
    command = shlex.join([sys.executable, str(script), str(capture)])
    assert main(['plan', str(path), '--finding', '0', '--model-command', command, '--model-name', 'example', '--allow-model-data', '--format', 'json']) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['model']['suggestions'] == ['Check the peer']
    assert 'evidence' not in json.loads(capture.read_text())['finding']
    assert main(['plan', str(path), '--finding', '0', '--model-command', command, '--model-name', 'example', '--allow-model-data', '--include-evidence', '--format', 'json']) == 0
    capsys.readouterr()
    assert 'evidence' in json.loads(capture.read_text())['finding']

def test_bad_provider_does_not_print_plan(report, tmp_path, capsys):
    path = tmp_path / 'report.json'
    path.write_text(json.dumps(report))
    command = shlex.join([sys.executable, '-c', 'print("not json")'])
    assert main(['plan', str(path), '--finding', '0', '--model-command', command, '--model-name', 'test', '--allow-model-data']) == 3
    captured = capsys.readouterr()
    assert captured.out == '' and 'error' in captured.err

def test_openai_provider_request_and_response(report, monkeypatch):
    from quantumshift.model import OpenAIProvider
    import io
    captured = {}
    class Response(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *args): self.close()
    def fake_open(request, timeout):
        captured['payload'] = json.loads(request.data)
        captured['headers'] = dict(request.header_items())
        content = json.dumps({'suggestions': ['Check protocol and peer support.']})
        return Response(json.dumps({'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': content}]}]}).encode())
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    monkeypatch.setattr('urllib.request.urlopen', fake_open)
    plan = build_plan(report, 0, OpenAIProvider('test-model'), 'openai', 'test-model')
    payload = captured['payload']
    assert payload['store'] is False and payload['model'] == 'test-model'
    assert 'evidence' not in json.loads(payload['input'])['finding']
    assert plan['model']['status'] == 'unverified'
    assert plan['model']['suggestions'] == ['Check protocol and peer support.']
    assert 'test-key' not in json.dumps(plan)

def test_openai_missing_key_and_bad_response(report, monkeypatch):
    from quantumshift.model import OpenAIProvider
    import io
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    with pytest.raises(ModelError, match='not configured'):
        build_plan(report, 0, OpenAIProvider('test'), 'openai', 'test')
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    monkeypatch.setattr('urllib.request.urlopen', lambda *args, **kwargs: io.BytesIO(b'{"status":"incomplete","output":[]}'))
    with pytest.raises(ModelError):
        build_plan(report, 0, OpenAIProvider('test'), 'openai', 'test')

def test_openai_cli_requires_explicit_consent(report, tmp_path, capsys):
    path = tmp_path / 'report.json'
    path.write_text(json.dumps(report))
    assert main(['plan', str(path), '--finding', '0', '--openai', '--model-name', 'test']) == 2
    assert capsys.readouterr().out == ''

def test_ollama_local_request_and_response(report, monkeypatch):
    from quantumshift.model import OllamaProvider
    import io
    captured = {}
    def fake_open(request, timeout):
        captured['url'] = request.full_url
        captured['payload'] = json.loads(request.data)
        content = json.dumps({'suggestions': ['Verify the peer and stored keys.']})
        return io.BytesIO(json.dumps({'done': True, 'message': {'content': content}}).encode())
    monkeypatch.setattr('urllib.request.urlopen', fake_open)
    plan = build_plan(report, 0, OllamaProvider('test'), 'ollama', 'test')
    assert captured['url'] == 'http://127.0.0.1:11434/api/chat'
    request = json.loads(captured['payload']['messages'][1]['content'])
    assert 'evidence' not in request['finding']
    assert plan['model']['suggestions'] == ['Verify the peer and stored keys.']
    assert plan['model']['status'] == 'unverified'

def test_ollama_rejects_invalid_output(report, monkeypatch):
    from quantumshift.model import OllamaProvider
    import io
    monkeypatch.setattr('urllib.request.urlopen', lambda *a, **kw: io.BytesIO(b'{"done":true,"message":{"content":"no"}}'))
    with pytest.raises(ModelError):
        build_plan(report, 0, OllamaProvider('test'), 'ollama', 'test')

def test_bounded_context_and_stale_or_traversal(tmp_path):
    from quantumshift.context import source_context
    from quantumshift.planning import PlanError
    file = tmp_path / 'sample.py'
    file.write_text('a = 1\nkey = rsa.generate_private_key()\nz = 3\n')
    finding = {'path': 'sample.py', 'line': 2, 'evidence': 'key = rsa.generate_private_key()'}
    context = source_context(tmp_path, finding, radius=1)
    assert context['start_line'] == 1 and context['end_line'] == 3
    assert '1: a = 1' in context['text']
    for path in ('../secret.py', '/etc/passwd'):
        with pytest.raises(PlanError):
            source_context(tmp_path, dict(finding, path=path))
    file.write_text('changed\n')
    with pytest.raises(PlanError):
        source_context(tmp_path, finding)

def test_source_context_opt_in(report, tmp_path, capsys):
    path = tmp_path / 'report.json'
    path.write_text(json.dumps(report))
    assert main(['plan', str(path), '--finding', '0', '--source-root', str(FIXTURES)]) == 2
    assert capsys.readouterr().out == ''
    assert main(['plan', str(path), '--finding', '0', '--source-root', str(FIXTURES), '--mock-model', '--format', 'json']) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan['model']['source_context_included'] is True
    assert 'text' not in plan['model']

def test_context_rejects_symlink_and_oversize(tmp_path):
    from quantumshift.context import source_context
    from quantumshift.planning import PlanError
    outside = tmp_path / 'outside.py'
    outside.write_text('value = 1\n')
    root = tmp_path / 'root'
    root.mkdir()
    (root / 'link.py').symlink_to(outside)
    with pytest.raises(PlanError):
        source_context(root, {'path': 'link.py', 'line': 1, 'evidence': 'value = 1'})
    (root / 'big.py').write_text('value = 1\n' + 'x' * 1048576)
    with pytest.raises(PlanError):
        source_context(root, {'path': 'big.py', 'line': 1, 'evidence': 'value = 1'})
