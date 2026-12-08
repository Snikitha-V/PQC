import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('mine', Path(__file__).parent.parent / 'scripts' / 'mine_real_changes.py')
mine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mine)

def test_hunk_extracts_before_after_without_crossing_files():
    patch = '''diff --git a/ml-kem/src/lib.rs b/ml-kem/src/lib.rs
--- a/ml-kem/src/lib.rs
+++ b/ml-kem/src/lib.rs
@@ -1 +1 @@
-old classical line
+new pqc line
@@ -5 +5 @@
-old second line
+new second line
'''
    assert list(mine.hunks(patch, 'ml-kem/', '.rs')) == [
        ('ml-kem/src/lib.rs', 'old classical line', 'new pqc line'),
        ('ml-kem/src/lib.rs', 'old second line', 'new second line')]
    assert list(mine.hunks(patch, 'ssh/', '.go')) == []
