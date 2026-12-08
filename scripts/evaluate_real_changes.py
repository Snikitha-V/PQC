"""Compare baseline and adapter on held-out, unreviewed code hunks.

Exact matching is a diagnostic only, not proof of code correctness or security.
"""
import argparse
import hashlib
import json
from pathlib import Path

def select_indices(manifest, selection, limit):
    indices, seen = [], set()
    for i, meta in enumerate(manifest):
        if selection == 'all' or meta['sha'] not in seen:
            indices.append(i)
            seen.add(meta['sha'])
    return indices[:limit]

def main():
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    parser.add_argument('--adapter', required=True)
    parser.add_argument('--compare-adapter', help='optional earlier adapter for a controlled comparison')
    parser.add_argument('--test', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--limit', type=int, default=5)
    parser.add_argument('--selection', choices=['per-commit', 'all'], default='per-commit')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error('limit must be positive')
    rows = [json.loads(line) for line in args.test.read_text(encoding='utf-8').splitlines() if line.strip()]
    manifest = [json.loads(line) for line in args.manifest.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(rows) != len(manifest):
        parser.error('test and manifest must have equal lengths')
    indices = select_indices(manifest, args.selection, args.limit)
    rows = [(i, rows[i]) for i in indices]
    if not rows:
        parser.error('test split is empty')
    results = []
    variants = [('baseline', None)]
    if args.compare_adapter:
        variants.append(('previous_adapter', args.compare_adapter))
    variants.append(('adapter', args.adapter))
    for variant, adapter in variants:
        model, tokenizer = load(args.model, adapter_path=adapter)
        for i, row in rows:
            prompt = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=False, add_generation_prompt=True)
            answer = generate(model, tokenizer, prompt=prompt, max_tokens=256, sampler=make_sampler(temp=0.0), verbose=False)
            expected = row['messages'][-1]['content']
            results.append({'variant': variant, 'index': i, 'commit': manifest[i]['sha'], 'exact_match': answer.strip() == expected.strip(),
                            'expected_sha256': hashlib.sha256(expected.encode()).hexdigest(), 'response': answer})
        del model
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    for variant, _ in variants:
        subset = [r for r in results if r['variant'] == variant]
        print(variant, 'exact matches:', sum(r['exact_match'] for r in subset), '/', len(subset))

if __name__ == '__main__':
    main()
