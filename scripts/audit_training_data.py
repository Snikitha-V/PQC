"""Inspect chat-template length and completion loss masking before LoRA training."""
import argparse
import json
from pathlib import Path
def audit(dataset, max_length):
    no_target = truncated = 0
    target_tokens = 0
    for index in range(len(dataset)):
        tokens, offset = dataset.process(dataset[index])
        clipped = min(len(tokens), max_length)
        truncated += len(tokens) > max_length
        # The loss predicts tokens at positions 1..N-1; the trainer masks
        # positions through offset and drops the final input token.
        retained = max(0, clipped - max(offset, 1))
        no_target += retained == 0
        target_tokens += retained
    return {'examples': len(dataset), 'max_sequence_length': max_length,
            'truncated': truncated, 'no_retained_completion_tokens': no_target,
            'retained_completion_tokens': target_tokens}

def main():
    from mlx_lm import load
    from mlx_lm.tuner.datasets import ChatDataset
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    parser.add_argument('--data', required=True, type=Path)
    parser.add_argument('--max-length', type=int, default=1024)
    args = parser.parse_args()
    if args.max_length <= 1:
        parser.error('max length must exceed one')
    _, tokenizer = load(args.model)
    results = {}
    for split in ('train', 'valid', 'test'):
        rows = [json.loads(line) for line in (args.data / (split+'.jsonl')).read_text().splitlines() if line.strip()]
        results[split] = audit(ChatDataset(rows, tokenizer, mask_prompt=True), args.max_length)
    print(json.dumps(results, indent=2))
    if any(v['no_retained_completion_tokens'] for v in results.values()):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
