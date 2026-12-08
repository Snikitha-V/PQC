"""Fetch review evidence for RustCrypto commit examples; never execute code."""
import argparse
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

def fetch(url):
    request = urllib.request.Request(url, headers={'Accept':'application/vnd.github+json', 'User-Agent':'QuantumShift-research'})
    with urllib.request.urlopen(request, timeout=20) as response:
        # Refuse paginated review sets, as completeness is needed for latest-state checks.
        if 'rel="next"' in response.headers.get('Link', ''):
            raise ValueError('paginated API response')
        return json.load(response)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.manifest.read_text().splitlines() if line.strip()]
    unique = {row['sha']: row for row in rows if row['repo'] == 'RustCrypto/KEMs'}
    results = []
    for sha, row in unique.items():
        match = re.search(r'\(#(\d+)\)$', row['subject'])
        if not match:
            continue
        number = int(match.group(1))
        url = f'https://api.github.com/repos/RustCrypto/KEMs/pulls/{number}'
        record = {'sha':sha, 'pr':number, 'pr_url':f'https://github.com/RustCrypto/KEMs/pull/{number}', 'status':'unverified'}
        try:
            pr = fetch(url)
            reviews = fetch(url + '/reviews?per_page=100')
            latest = {}
            for review in reviews:
                if review.get('state') in ('APPROVED','CHANGES_REQUESTED','DISMISSED') and review.get('user'):
                    latest[review['user']['id']] = review
            author = pr['user']['id']
            head = pr['head']['sha']
            approved = [x for who,x in latest.items() if who != author and x['state'] == 'APPROVED' and x.get('commit_id') == head]
            if pr.get('merged_at') and pr.get('merge_commit_sha') == sha and approved:
                record.update(status='approved_head', reviewed_head=head, merged_at=pr['merged_at'], approvals=len(approved))
            else:
                record.update(status='not_proven', reason='merged commit, independent approval, or approved head mismatch')
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
            record.update(status='unverified', reason='API unavailable or incomplete')
        results.append(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2)+'\n')
    from collections import Counter
    print(dict(Counter(r['status'] for r in results)))

if __name__ == '__main__':
    main()
