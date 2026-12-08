"""Add a bounded PQC-Corpus page to an existing local training split.

PQC-Corpus records are third-party material under their originating licenses.
Only the explicitly allowed source repository is imported; outputs stay local.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import shutil
from pathlib import Path

spec = importlib.util.spec_from_file_location('mine_real_changes', Path(__file__).with_name('mine_real_changes.py'))
mine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mine)
REPO = 'ANSSI-FR/MLA'
CORPUS = 'pqc-datasets/pqc-corpus'
KEYWORDS = re.compile(r'\b(?:ml.?kem|kyber|post.?quantum|hybrid|hpke|dhkem)\b', re.I)

def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--page', required=True, type=Path)
    parser.add_argument('--base-data', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--observed-revision', required=True, help='dataset metadata revision observed when obtaining the page; not proof of page revision')
    args = parser.parse_args()
    if args.output.resolve() == args.base_data.resolve():
        parser.error('output must differ from base data')
    page = json.loads(args.page.read_text(encoding='utf-8'))
    samples = read_jsonl(args.base_data / 'train.jsonl')
    manifest = read_jsonl(args.base_data / 'train-manifest.jsonl')
    if len(samples) != len(manifest):
        parser.error('training and manifest lengths differ')
    existing = set()
    for row in samples:
        existing.add(hashlib.sha256((row['messages'][1]['content']+'\0'+row['messages'][2]['content']).encode()).hexdigest())
    counts = {'records_seen': 0, 'records_selected': 0, 'added_hunks': 0}
    page_hash = hashlib.sha256(args.page.read_bytes()).hexdigest()
    for wrapped in page.get('rows', []):
        row = wrapped['row']
        if row.get('repo') != REPO:
            continue
        counts['records_seen'] += 1
        subject = row.get('message', '').split('\n', 1)[0]
        patch = row.get('patch_content')
        if not KEYWORDS.search(subject) or row.get('patch_encoding') != 'utf-8' or not isinstance(patch, str):
            continue
        counts['records_selected'] += 1
        for path, before, after in mine.hunks(patch, '', '.rs'):
            if before == after or not (10 <= len(before) <= 3500 and 10 <= len(after) <= 3500):
                continue
            prompt = f"Change: {subject}\nFile: {path}\nExisting fragment:\n{before}"
            fingerprint = hashlib.sha256((prompt+'\0'+after).encode()).hexdigest()
            if fingerprint in existing:
                continue
            existing.add(fingerprint)
            samples.append({'messages':[{'role':'system','content':mine.SYSTEM}, {'role':'user','content':prompt}, {'role':'assistant','content':after}]})
            manifest.append({'id':fingerprint, 'repo':REPO, 'sha':row['sha'], 'source_url':row['url'],
                             'path':path, 'license':'LGPL-3.0 (verify historical file)', 'subject':subject,
                             'review_status':'unreviewed', 'kind':'keyword-selected change hunk',
                             'dataset':CORPUS, 'observed_dataset_revision':args.observed_revision, 'page_sha256':page_hash})
            counts['added_hunks'] += 1
    if not counts['added_hunks']:
        parser.error('no qualifying corpus examples')
    args.output.mkdir(parents=True, exist_ok=True)
    for split in ('valid', 'test'):
        for suffix in ('.jsonl', '-manifest.jsonl'):
            shutil.copyfile(args.base_data/(split+suffix), args.output/(split+suffix))
    for name, records in (('train.jsonl',samples), ('train-manifest.jsonl',manifest)):
        with (args.output/name).open('w', encoding='utf-8') as out:
            for record in records:
                out.write(json.dumps(record, ensure_ascii=False)+'\n')
    print(json.dumps({**counts, 'combined_train':len(samples), 'page_sha256':page_hash}, indent=2))

if __name__ == '__main__':
    main()
