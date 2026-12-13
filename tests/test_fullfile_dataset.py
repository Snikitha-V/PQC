import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('fullfile', Path(__file__).parent.parent/'scripts'/'build_fullfile_dataset.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_extract_full_source_without_executing(monkeypatch, tmp_path):
    calls=[]
    def fake_git(root,*args):
        calls.append(args)
        if args[0]=='show' and args[1]=='-s': return b'add migration\n'
        if '^:' in args[-1]: return b'import a\nold_call()\n'
        return b'import a\nnew_call()\n'
    monkeypatch.setattr(module,'git',fake_git)
    before,after,subject=module.extract(tmp_path,'a'*40,'src/code.rs',1000)
    assert before=='import a\nold_call()\n'
    assert after=='import a\nnew_call()\n'
    assert subject=='add migration'
    assert all(call[0]=='show' for call in calls)

def test_excludes_oversized_and_benchmark_tests(monkeypatch,tmp_path):
    monkeypatch.setattr(module,'git',lambda root,*args:b'x'*100)
    assert module.extract(tmp_path,'a'*40,'src/code.rs',10) is None
    assert module.extract(tmp_path,'a'*40,'pkg/code_test.go',100) is None
    assert not module.safe_path('../outside.rs')
    assert not module.safe_path('/absolute.rs')

def test_no_exact_target_is_sent_to_model(monkeypatch, tmp_path):
    before='import package\nold_function()\n'
    after='import package\nnew_function()\n'
    monkeypatch.setattr(module,'git',lambda root,*args: b'change spec' if args[1]=='-s' else (before.encode() if '^:' in args[-1] else after.encode()))
    got=module.extract(tmp_path,'a'*40,'src/code.rs',1000)
    assert got[0] == before and got[1] == after
    assert got[1] not in got[0]
