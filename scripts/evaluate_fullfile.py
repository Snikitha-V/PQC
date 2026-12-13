"""Evaluate full-context patch generations without executing generated code.

Exact match is diagnostic; this is not a functional migration benchmark.
"""
import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from quantumshift.patchcheck import apply_in_temp

def strip_outer_fence(text):
    text=text.strip()
    match=re.fullmatch(r'```[A-Za-z0-9_+.-]*\s*\n(.*?)\n```',text,re.S)
    return match.group(1).strip() if match else text

def main():
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',required=True)
    parser.add_argument('--adapter',required=True)
    parser.add_argument('--test',required=True,type=Path)
    parser.add_argument('--manifest',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--limit',type=int,default=8)
    parser.add_argument('--max-tokens',type=int,default=4096)
    args=parser.parse_args()
    if args.limit<1 or not 1 <= args.max_tokens <= 8192:
        parser.error('invalid limit or max token count')
    samples=[json.loads(x) for x in args.test.read_text().splitlines() if x.strip()]
    meta=[json.loads(x) for x in args.manifest.read_text().splitlines() if x.strip()]
    if len(samples)!=len(meta) or not samples:
        parser.error('test and manifest must be nonempty and aligned')
    # Verify reference patches before calling either model; a broken reference
    # must never be treated as a model failure.
    reference_files=[]
    for sample,manifest in zip(samples[:args.limit],meta[:args.limit]):
        marker='Complete pre-change file:\n'
        content=sample['messages'][1]['content']
        if marker not in content:
            parser.error('missing source context')
        before=content.split(marker,1)[1]
        status,target=apply_in_temp(before,sample['messages'][-1]['content'],manifest['path'])
        if status != 'applied':
            parser.error('reference patch could not be applied: '+status)
        reference_files.append((before,target))
    results=[]
    for variant,adapter in [('baseline',None),('adapter',args.adapter)]:
        model,tokenizer=load(args.model,adapter_path=adapter)
        for index,(sample,manifest) in enumerate(zip(samples[:args.limit],meta[:args.limit])):
            prompt=tokenizer.apply_chat_template(sample['messages'][:-1],tokenize=False,add_generation_prompt=True)
            parts=[]; final=None; started=time.monotonic()
            for item in stream_generate(model,tokenizer,prompt=prompt,max_tokens=args.max_tokens,sampler=make_sampler(temp=0.0)):
                parts.append(item.text); final=item
            text=''.join(parts)
            target=sample['messages'][-1]['content']
            before,reference=reference_files[index]
            stop_reason=final.finish_reason if final else 'no_result'
            patch_status,patched=apply_in_temp(before,strip_outer_fence(text),manifest['path']) if stop_reason == 'stop' else ('not_run',None)
            results.append({'variant':variant,'index':index,'commit':manifest['sha'],'path':manifest['path'],
                            'exact_match':text.strip()==target.strip(),
                            'fence_normalized_exact_match':strip_outer_fence(text)==target.strip(),
                            'patch_status':patch_status,
                            'matches_reference_file':patched == reference if patched is not None else None,
                            'generation_tokens':final.generation_tokens if final else None,
                            'stop_reason':stop_reason,
                            'elapsed_seconds':round(time.monotonic()-started,3),
                            'expected_sha256':hashlib.sha256(target.encode()).hexdigest(),'response':text})
            print(f'{variant}: {index+1}/{min(args.limit,len(samples))} stop={results[-1]["stop_reason"]}',file=sys.stderr,flush=True)
        del model
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    for variant in ('baseline','adapter'):
        subset=[x for x in results if x['variant']==variant]
        print(variant,'exact',sum(x['exact_match'] for x in subset),'/',len(subset),
              'normalized',sum(x['fence_normalized_exact_match'] for x in subset),
              'applied',sum(x['patch_status']=='applied' for x in subset),
              'reference_matches',sum(x['matches_reference_file'] is True for x in subset),
              'length_limited',sum(x['stop_reason']=='length' for x in subset))

if __name__=='__main__':
    main()
