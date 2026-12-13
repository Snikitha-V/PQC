import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('eval_full',Path(__file__).parent.parent/'scripts'/'evaluate_fullfile.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_strip_only_complete_outer_code_fence():
    assert module.strip_outer_fence('```go\npackage a\n```')=='package a'
    assert module.strip_outer_fence('prefix\n```go\na\n```')=='prefix\n```go\na\n```'
    assert module.strip_outer_fence('```go\na')=='```go\na'
