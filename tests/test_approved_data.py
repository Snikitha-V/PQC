import importlib.util
import json
from pathlib import Path


def load_script(name):
    path = Path(__file__).parent.parent / 'scripts' / (name+'.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_filters_to_approved_and_preserves_holdouts(tmp_path, monkeypatch):
    mod = load_script('prepare_approved_changes')
    base, out = tmp_path/'base', tmp_path/'out'
    base.mkdir()
    samples = [{'messages': [{'role':'user','content':str(i)}]} for i in range(3)]
    manifest = [{'repo':'RustCrypto/KEMs','sha':sha} for sha in ('good','unknown','bad')]
    for name, rows in [('train.jsonl',samples),('train-manifest.jsonl',manifest)]:
        (base/name).write_text(''.join(json.dumps(r)+'\n' for r in rows))
    for split in ('valid','test'):
        for suffix in ('.jsonl','-manifest.jsonl'):
            (base/(split+suffix)).write_text('sentinel\n')
    evidence = [{'sha':'good','status':'approved_head','pr_url':'https://example.com/pr','reviewed_head':'head'},
                {'sha':'bad','status':'not_proven'}]
    def fake_git(repo, *args):
        if args[0]=='rev-parse': return mod.PR47_HEAD+'\n'
        if args[0]=='rev-list': return ''
        raise AssertionError(args)
    monkeypatch.setattr(mod.mine, 'git', fake_git)
    result = mod.build(base,evidence,tmp_path,out)
    assert result['train'] == 1
    saved = json.loads((out/'train-manifest.jsonl').read_text())
    assert saved['sha']=='good' and saved['review_status']=='upstream_approved_head'
    assert (out/'test.jsonl').read_text() == 'sentinel\n'

def test_rejects_unverified_review_head(tmp_path, monkeypatch):
    import pytest
    mod = load_script('prepare_approved_changes')
    base = tmp_path/'base'; base.mkdir()
    (base/'train.jsonl').write_text('')
    (base/'train-manifest.jsonl').write_text('')
    monkeypatch.setattr(mod.mine,'git',lambda *args:'wrong-head')
    with pytest.raises(ValueError,match='does not match'):
        mod.build(base,[],tmp_path,tmp_path/'out')
