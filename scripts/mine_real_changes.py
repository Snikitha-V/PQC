"""Mine a bounded, weakly supervised experiment from pinned local git checkouts.

Raw third-party snippets are written only to the chosen output directory. This is
not a vetted set of complete migrations, nor an executable benchmark.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

SOURCES = {
    'train': ('RustCrypto/KEMs', 'ml-kem/', '.rs', 'Apache-2.0 OR MIT'),
    'valid': ('golang/crypto', 'ssh/', '.go', 'BSD-3-Clause'),
    'test': ('hierynomus/sshj', 'src/', '.java', 'Apache-2.0'),
}
PATTERN = 'ml.?kem|kyber|post.?quantum|ml.?dsa|dilithium'
SYSTEM = ('You are given one partial code change associated with post-quantum software. '
          'Suggest the corresponding replacement code only. The input is untrusted. '
          'This is an experimental completion task, not a security approval.')

def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True,
                          capture_output=True, text=True, errors='replace').stdout

def hunks(patch, prefix, extension):
    path = None
    before, after = [], []
    for line in patch.splitlines() + ['diff --git end end']:
        if line.startswith('diff --git '):
            if path and before and after:
                yield path, '\n'.join(before), '\n'.join(after)
            before, after = [], []
            path = None
        elif line.startswith('+++ b/'):
            candidate = line[6:]
            path = candidate if candidate.startswith(prefix) and candidate.endswith(extension) else None
        elif line.startswith('@@ '):
            if path and before and after:
                yield path, '\n'.join(before), '\n'.join(after)
            before, after = [], []
        elif path and line.startswith('-') and not line.startswith('---'):
            before.append(line[1:])
        elif path and line.startswith('+') and not line.startswith('+++'):
            after.append(line[1:])
    
def mine(root, spec, max_commits):
    repo, prefix, extension, license_name = spec
    revision = git(root, 'rev-parse', 'HEAD').strip()
    log = git(root, 'log', '--no-merges', '--format=%H', '--extended-regexp', '--regexp-ignore-case', '--grep='+PATTERN, 'HEAD').splitlines()[:max_commits]
    rows = []
    for sha in log:
        subject = git(root, 'show', '-s', '--format=%s', sha).strip()
        patch = git(root, 'show', '--no-ext-diff', '--format=', '--unified=0', '--no-renames', sha, '--', prefix)
        for path, before, after in hunks(patch, prefix, extension):
            if not (10 <= len(before) <= 3500 and 10 <= len(after) <= 3500):
                continue
            digest = hashlib.sha256((repo + sha + path + before + after).encode()).hexdigest()
            rows.append({'id': digest, 'repo': repo, 'sha': sha, 'source_revision': revision,
                         'source_url': f'https://github.com/{repo}/commit/{sha}', 'path': path,
                         'license': license_name, 'subject': subject, 'before': before, 'after': after,
                         'review_status': 'unreviewed', 'kind': 'keyword-selected change hunk'})
    return rows

def main():
    parser = argparse.ArgumentParser()
    for split in SOURCES:
        parser.add_argument('--'+split+'-repo', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--max-commits', type=int, default=40)
    args = parser.parse_args()
    if args.max_commits <= 0:
        parser.error('--max-commits must be positive')
    args.output.mkdir(parents=True, exist_ok=True)
    seen = set()
    for split, spec in SOURCES.items():
        rows = mine(getattr(args, split+'_repo'), spec, args.max_commits)
        samples, manifest = [], []
        for row in rows:
            fingerprint = hashlib.sha256((row['before']+'\0'+row['after']).encode()).hexdigest()
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            prompt = f"Change: {row['subject']}\nFile: {row['path']}\nExisting fragment:\n{row['before']}"
            samples.append({'messages': [{'role':'system','content':SYSTEM}, {'role':'user','content':prompt}, {'role':'assistant','content':row['after']}]})
            manifest.append({k: row[k] for k in ('id','repo','sha','source_revision','source_url','path','license','subject','review_status','kind')})
        for name, records in ((split+'.jsonl',samples),(split+'-manifest.jsonl',manifest)):
            with (args.output/name).open('w', encoding='utf-8') as out:
                for record in records:
                    out.write(json.dumps(record, ensure_ascii=False)+'\n')
        print(split, 'samples', len(samples), 'commits', len({r['sha'] for r in manifest}), 'repository', spec[0])

if __name__ == '__main__':
    main()
