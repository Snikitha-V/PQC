import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('audit_patch', Path(__file__).parent.parent / 'scripts' / 'audit_patch_dataset.py')
audit_patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_patch)


def write_split(root, split, repo, before='old\n', after='new\n'):
    digest = lambda text: hashlib.sha256(text.encode()).hexdigest()
    patch = '--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-old\n+new\n'
    row = {'messages': [{'role': 'system', 'content': 'system'}, {'role': 'user', 'content': 'Complete pre-change file:\n' + before}, {'role': 'assistant', 'content': patch}]}
    meta = {'id': digest(before + '\0' + after), 'repo': repo, 'sha': 'a' * 40, 'path': 'a.py', 'before_sha256': digest(before), 'after_sha256': digest(after), 'patch_sha256': digest(patch)}
    (root / (split + '.jsonl')).write_text(json.dumps(row) + '\n')
    (root / (split + '-manifest.jsonl')).write_text(json.dumps(meta) + '\n')


def test_audit_finds_cross_split_duplicates_and_repository_overlap(tmp_path):
    for split in ('train', 'valid', 'test'):
        write_split(tmp_path, split, 'same/repo')
    errors = audit_patch.audit(tmp_path)['errors']
    assert any('duplicate example' in error for error in errors)
    assert any('repositories overlap' in error for error in errors)


def test_audit_detects_misaligned_reference_hash(tmp_path):
    for split in ('train', 'valid', 'test'):
        write_split(tmp_path, split, split + '/repo')
    path = tmp_path / 'test-manifest.jsonl'
    meta = json.loads(path.read_text())
    meta['after_sha256'] = 'incorrect'
    path.write_text(json.dumps(meta) + '\n')
    assert any('reference patch' in error for error in audit_patch.audit(tmp_path)['errors'])


def test_review_gate_rejects_unreviewed_and_excluded_candidates(tmp_path):
    for split in ('train', 'valid', 'test'):
        write_split(tmp_path, split, split + '/repo')
    meta = json.loads((tmp_path / 'train-manifest.jsonl').read_text())
    assert not any('no migration review' in error for error in audit_patch.audit(tmp_path)['errors'])
    assert any('no migration review' in error for error in audit_patch.audit(tmp_path, [])['errors'])
    review = {key: meta[key] for key in ('id', 'repo', 'sha', 'path')}
    review['classification'] = 'exclude_not_migration'
    assert any('not approved' in error for error in audit_patch.audit(tmp_path, [review])['errors'])
    review['classification'] = 'approved_migration'
    assert not any('review' in error or 'not approved' in error for error in audit_patch.audit(tmp_path, [review])['errors'])
