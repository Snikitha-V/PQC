"""Create a small dataset linked to upstream-approved PR heads.

Upstream approval is provenance, not independent validation of each extracted
hunk or cryptographic correctness. Raw snippets are not redistributed.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

spec = importlib.util.spec_from_file_location('mine', Path(__file__).with_name('mine_real_changes.py'))
mine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mine)
PR47_HEAD = 'a96cf4b35d1830851bafe647de62c9d5a901d88c'
PR47_PARENT = '19e8266cb837353eed74e92e1ace8cf0240846d7'
PR47_URL = 'https://github.com/RustCrypto/KEMs/pull/47'

def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]

def build(base, evidence, repo, output):
    if base.resolve() == output.resolve():
        raise ValueError('output must differ from input')
    samples = read_jsonl(base/'train.jsonl')
    manifest = read_jsonl(base/'train-manifest.jsonl')
    if len(samples) != len(manifest):
        raise ValueError('input and manifest differ in length')
    approved = {r['sha']:r for r in evidence if r.get('status')=='approved_head'}
    selected = [(sample, row) for sample,row in zip(samples,manifest) if row['repo']=='RustCrypto/KEMs' and row['sha'] in approved]
    result_samples, result_manifest = [], []
    for sample,row in selected:
        item = dict(row)
        item.update(review_status='upstream_approved_head', review_pr=approved[row['sha']]['pr_url'], reviewed_head=approved[row['sha']]['reviewed_head'])
        result_samples.append(sample)
        result_manifest.append(item)
    verified_head = mine.git(repo, 'rev-parse', 'refs/quantumshift/pr47').strip()
    if verified_head != PR47_HEAD:
        raise ValueError('PR 47 head does not match approved revision')
    commits = mine.git(repo,'rev-list','--reverse',f'{PR47_PARENT}..{PR47_HEAD}').splitlines()
    for sha in commits:
        subject = mine.git(repo,'show','-s','--format=%s',sha).strip()
        patch = mine.git(repo,'show','--no-ext-diff','--format=','--unified=0','--no-renames',sha,'--','ml-kem/')
        for path,before,after in mine.hunks(patch,'ml-kem/','.rs'):
            if before == after or not (10 <= len(before) <= 3500 and 10 <= len(after) <= 3500):
                continue
            ident = hashlib.sha256((sha+'\0'+path+'\0'+before+'\0'+after).encode()).hexdigest()
            prompt = f'Change: {subject}\nFile: {path}\nExisting fragment:\n{before}'
            result_samples.append({'messages':[{'role':'system','content':mine.SYSTEM}, {'role':'user','content':prompt}, {'role':'assistant','content':after}]})
            result_manifest.append({'id':ident,'repo':'RustCrypto/KEMs','sha':sha,'source_url':f'https://github.com/RustCrypto/KEMs/commit/{sha}',
                                    'path':path,'license':'Apache-2.0 OR MIT','subject':subject,'review_status':'upstream_approved_head',
                                    'review_pr':PR47_URL,'reviewed_head':PR47_HEAD})
    if not result_samples:
        raise ValueError('no approved examples')
    output.mkdir(parents=True, exist_ok=True)
    for split in ('valid','test'):
        for suffix in ('.jsonl','-manifest.jsonl'):
            shutil.copyfile(base/(split+suffix),output/(split+suffix))
    for filename, data in (('train.jsonl',result_samples),('train-manifest.jsonl',result_manifest)):
        (output/filename).write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in data),encoding='utf-8')
    return {'previous_approved_hunks':len(selected),'pr47_added_hunks':len(result_samples)-len(selected),'train':len(result_samples),
            'training_commits':len({r['sha'] for r in result_manifest})}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data',required=True,type=Path)
    parser.add_argument('--evidence',required=True,type=Path)
    parser.add_argument('--repo',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(build(args.data,json.loads(args.evidence.read_text()),args.repo,args.output),indent=2))

if __name__=='__main__':
    main()
