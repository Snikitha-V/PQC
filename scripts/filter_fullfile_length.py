"""Exclude whole examples that do not fit; never truncate input or target."""
import argparse
import hashlib
import json
from pathlib import Path

def filter_rows(rows, manifest, dataset, max_length):
    if len(rows) != len(manifest) or len(rows) != len(dataset):
        raise ValueError('dataset and manifest length mismatch')
    kept, rejected = [], []
    for i, (row, meta) in enumerate(zip(rows, manifest)):
        tokens, offset = dataset.process(dataset[i])
        reason = None
        if len(tokens) > max_length:
            reason = 'sequence_too_long'
        elif offset >= len(tokens):
            reason = 'empty_completion'
        (rejected if reason else kept).append((row,meta,reason))
    return kept,rejected

def main():
    from mlx_lm import load
    from mlx_lm.tuner.datasets import ChatDataset
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',required=True)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--max-length',type=int,default=8192)
    args=parser.parse_args()
    if args.output.resolve()==args.input.resolve() or args.max_length<2:
        parser.error('output must differ from input and max length must exceed 1')
    _,tokenizer=load(args.model)
    args.output.mkdir(parents=True,exist_ok=True)
    summary={}
    for split in ('train','valid','test'):
        rows=[json.loads(x) for x in (args.input/(split+'.jsonl')).read_text().splitlines() if x.strip()]
        manifest=[json.loads(x) for x in (args.input/(split+'-manifest.jsonl')).read_text().splitlines() if x.strip()]
        kept,rejected=filter_rows(rows,manifest,ChatDataset(rows,tokenizer,mask_prompt=True),args.max_length)
        for name,values in ((split+'.jsonl',[r for r,_,_ in kept]),(split+'-manifest.jsonl',[m for _,m,_ in kept]),
                            (split+'-rejected.jsonl',[{'id':m['id'],'reason':reason} for _,m,reason in rejected])):
            (args.output/name).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in values),encoding='utf-8')
        summary[split]={'kept':len(kept),'rejected':len(rejected)}
    print(json.dumps(summary,indent=2))
    if any(x['kept']==0 for x in summary.values()):
        raise SystemExit('one or more splits are empty')
if __name__=='__main__':
    main()
