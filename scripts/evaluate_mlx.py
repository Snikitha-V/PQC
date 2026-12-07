"""Compare baseline and adapter on the held-out smoke example, not a benchmark."""
import argparse
import json
from pathlib import Path

from mlx_lm import generate, load
from mlx_lm.sample_utils import make_sampler

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    parser.add_argument('--adapter', required=True)
    parser.add_argument('--test', default='data/finetune/test.jsonl')
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.test).read_text().splitlines() if line.strip()]
    for kind, adapter in [('baseline', None), ('adapter', args.adapter)]:
        model, tokenizer = load(args.model, adapter_path=adapter)
        for row in rows:
            prompt = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=False, add_generation_prompt=True)
            answer = generate(model, tokenizer, prompt=prompt, max_tokens=300, sampler=make_sampler(temp=0.0), verbose=False)
            print(json.dumps({'variant': kind, 'input': row['messages'][-2]['content'], 'response': answer}, ensure_ascii=False))
        del model

if __name__ == '__main__':
    main()
