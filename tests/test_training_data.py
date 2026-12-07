import json
from pathlib import Path

def test_smoke_training_splits_are_disjoint_and_well_formed():
    root = Path(__file__).parent.parent / 'data' / 'finetune'
    prompts = []
    for split in ('train', 'valid', 'test'):
        rows = [json.loads(line) for line in (root / f'{split}.jsonl').read_text().splitlines()]
        assert rows
        for row in rows:
            messages = row['messages']
            assert [m['role'] for m in messages] == ['system', 'user', 'assistant']
            assert isinstance(json.loads(messages[-1]['content'])['suggestions'], list)
            prompts.append(messages[1]['content'])
    assert len(prompts) == len(set(prompts))
