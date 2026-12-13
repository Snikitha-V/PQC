"""Audit local patch datasets without loading a model or executing source code."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from quantumshift.patchcheck import apply_in_temp


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def audit(directory, reviews=None):
    summaries = {}
    repositories = {}
    seen_ids = {}
    errors = []
    review_map = {}
    if reviews is not None:
        for review in reviews:
            key = review.get('id')
            if not key or key in review_map:
                errors.append('review records contain a missing or duplicate ID')
            else:
                review_map[key] = review
    for split in ('train', 'valid', 'test'):
        def read(name):
            return [json.loads(line) for line in (directory / name).read_text(encoding='utf-8').splitlines() if line.strip()]
        rows = read(split + '.jsonl')
        manifest = read(split + '-manifest.jsonl')
        if not rows or len(rows) != len(manifest):
            errors.append(f'{split}: empty split or dataset/manifest length mismatch')
        repos, review_statuses, commits = Counter(), Counter(), set()
        for index, (row, meta) in enumerate(zip(rows, manifest)):
            label = f'{split}[{index}]'
            try:
                repos[meta['repo']] += 1
                review_statuses[meta.get('review_status', 'unknown')] += 1
                commits.add((meta['repo'], meta['sha']))
                sample_id = meta['id']
                if reviews is not None and split == 'train':
                    review = review_map.get(sample_id)
                    if review is None:
                        errors.append(f'{label}: no migration review')
                    elif any(review.get(k) != meta.get(k) for k in ('repo', 'sha', 'path')):
                        errors.append(f'{label}: review provenance mismatch')
                    elif review.get('classification') != 'approved_migration':
                        errors.append(f'{label}: candidate not approved as a migration')
                if sample_id in seen_ids:
                    errors.append(f'{label}: duplicate example ID also in {seen_ids[sample_id]}')
                seen_ids[sample_id] = label
                messages = row['messages']
                if [x['role'] for x in messages] != ['system', 'user', 'assistant']:
                    raise ValueError('invalid message roles')
                marker = 'Complete pre-change file:\n'
                user = messages[1]['content']
                if marker not in user:
                    raise ValueError('missing source context')
                before = user.split(marker, 1)[1]
                patch = messages[2]['content']
                if digest(before) != meta['before_sha256'] or digest(patch) != meta['patch_sha256']:
                    raise ValueError('source or patch hash mismatch')
                status, after = apply_in_temp(before, patch, meta['path'])
                if status != 'applied' or digest(after) != meta['after_sha256']:
                    raise ValueError('reference patch does not reproduce recorded target')
                if digest(before + '\0' + after) != sample_id:
                    raise ValueError('example ID mismatch')
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f'{label}: {exc}')
        repositories[split] = set(repos)
        summaries[split] = {'examples': len(rows), 'commits': len(commits), 'repositories': dict(repos), 'review_statuses': dict(review_statuses)}
    for left, right in (('train', 'valid'), ('train', 'test'), ('valid', 'test')):
        overlap = repositories[left] & repositories[right]
        if overlap:
            errors.append(f'{left}/{right}: repositories overlap: {sorted(overlap)}')
    return {'splits': summaries, 'errors': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--reviews', type=Path, help='require an approved migration review for each training example')
    args = parser.parse_args()
    reviews = None if args.reviews is None else [json.loads(line) for line in args.reviews.read_text(encoding='utf-8').splitlines() if line.strip()]
    result = audit(args.directory, reviews)
    print(json.dumps(result, indent=2))
    if result['errors']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
