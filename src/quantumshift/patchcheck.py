"""Validate single-file unified diffs without executing generated code."""
import os
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

MAX_PATCH_BYTES=1_000_000

def apply_in_temp(before, patch, path):
    p=PurePosixPath(path)
    if p.is_absolute() or not p.parts or '..' in p.parts or path.startswith('-'):
        return 'invalid_path',None
    if len(patch.encode('utf-8')) > MAX_PATCH_BYTES:
        return 'oversized',None
    lines=patch.splitlines()
    if len(lines)<3 or lines[0] != '--- a/'+path or lines[1] != '+++ b/'+path:
        return 'invalid_header',None
    if sum(line.startswith('--- ') for line in lines)!=1 or sum(line.startswith('+++ ') for line in lines)!=1:
        return 'multiple_or_invalid_headers',None
    if any(line.startswith(('diff --git ','rename from ','rename to ','GIT binary patch','new file mode','deleted file mode','old mode','new mode')) for line in lines):
        return 'unsupported_metadata',None
    with tempfile.TemporaryDirectory(prefix='quantumshift-patch-') as folder:
        root=Path(folder)
        target=root.joinpath(*p.parts)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(before,encoding='utf-8')
        env=os.environ.copy()
        env['GIT_CONFIG_NOSYSTEM']='1'; env['GIT_CONFIG_GLOBAL']=os.devnull
        try:
            result=subprocess.run(['git','apply','--whitespace=nowarn','-'],input=patch.encode('utf-8'),
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=root,env=env,timeout=10,check=False)
        except (OSError,subprocess.TimeoutExpired):
            return 'apply_error',None
        if result.returncode:
            return 'does_not_apply',None
        return 'applied',target.read_text(encoding='utf-8')
