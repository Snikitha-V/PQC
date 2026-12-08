import json
import subprocess
import sys
from pathlib import Path

def test_import_selects_whitelisted_examples_and_preserves_holdouts(tmp_path):
    base = tmp_path / 'base'
    base.mkdir()
    for split in ('train', 'valid', 'test'):
        (base / (split + '.jsonl')).write_text('')
        (base / (split + '-manifest.jsonl')).write_text('')
    patch = '''diff --git a/mla/file.rs b/mla/file.rs
--- a/mla/file.rs
+++ b/mla/file.rs
@@ -1 +1 @@
-old cryptographic code
+new cryptographic code
'''
    def record(repo, subject):
        return {'row': {'repo': repo, 'sha': 'abc', 'url': 'https://example.com/abc', 'message': subject,
                        'patch_encoding': 'utf-8', 'patch_content': patch}}
    page = tmp_path / 'page.json'
    page.write_text(json.dumps({'rows': [record('ANSSI-FR/MLA', 'hybrid encryption'),
                                          record('other/repo', 'hybrid encryption'),
                                          record('ANSSI-FR/MLA', 'unrelated')] }))
    out = tmp_path / 'out'
    script = Path(__file__).parent.parent / 'scripts' / 'import_pqc_corpus.py'
    result = subprocess.run([sys.executable, str(script), '--page', str(page), '--base-data', str(base), '--output', str(out), '--observed-revision', 'test-revision'], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    counts = json.loads(result.stdout)
    assert counts['added_hunks'] == 1
    row = json.loads((out / 'train.jsonl').read_text())
    assert 'old cryptographic code' in row['messages'][1]['content']
    assert 'new cryptographic code' not in row['messages'][1]['content']
    assert row['messages'][2]['content'] == 'new cryptographic code'
    assert (out / 'test.jsonl').read_text() == ''
    manifest = json.loads((out / 'train-manifest.jsonl').read_text())
    assert manifest['review_status'] == 'unreviewed'
