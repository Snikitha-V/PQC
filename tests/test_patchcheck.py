from quantumshift.patchcheck import apply_in_temp

def test_valid_patch_applies_without_running_code():
    patch='--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-old\n+new\n'
    status,text=apply_in_temp('old\n',patch,'a.py')
    assert status=='applied' and text=='new\n'

def test_rejects_wrong_file_and_extra_headers():
    patch='--- a/../x\n+++ b/../x\n@@ -1 +1 @@\n-old\n+new\n'
    assert apply_in_temp('old\n',patch,'../x')[0]=='invalid_path'
    assert apply_in_temp('old\n',patch,'a.py')[0]=='invalid_header'
    multi='--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-old\n+new\n--- a/b.py\n+++ b/b.py\n@@ -1 +1 @@\n-x\n+y\n'
    assert apply_in_temp('old\n',multi,'a.py')[0]=='multiple_or_invalid_headers'

def test_unapplicable_patch_is_reported():
    patch='--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-other\n+new\n'
    assert apply_in_temp('old\n',patch,'a.py')[0]=='does_not_apply'
