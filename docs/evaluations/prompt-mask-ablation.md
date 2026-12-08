# Local model training-method experiment

Date: 2026-12-08. Goal: test whether masking prompt tokens improves the small local model on the existing PQC-related code-hunk task. This is an exploratory single-seed experiment, not proof of migration or cryptographic correctness.

## Why this experiment

Our earlier LoRA runs optimized loss over prompt and completion tokens. [MLX-LM's LoRA guide](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) documents `--mask-prompt`, which trains on the response portion instead. This may reduce the incentive to repeat input, but an improvement must be measured. [LoRA](https://arxiv.org/abs/2106.09685) adapts a frozen model using a smaller set of trained weights. A quantized base can reduce memory requirements; our MLX run uses a 4-bit base with LoRA, and does not claim to reproduce all techniques in the original [QLoRA paper](https://arxiv.org/abs/2305.14314).

## Data and setup

The exact same data as the [previous experiment](pqc-corpus-lora.md): 413 training hunks across RustCrypto/KEMs and ANSSI-FR/MLA, 53 validation hunks from Go crypto, 31 test hunks from SSHJ. These are keyword-selected, weakly supervised and not independently reviewed. Many are partial refactors or tests, not complete migrations. They do not make a reliable security dataset.

Base `mlx-community/Qwen2.5-0.5B-Instruct-4bit`, revision `a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3`, MLX-LM 0.30.7. Masked LoRA: 100 steps, 4 layers, batch size 1, max sequence 1024, learning rate 1e-5, seed 42, 5 sampled validation batches, identical to the previous adapter except `--mask-prompt`. The prior adapter's loss included input tokens. Since their loss masks differ, training and validation losses cannot be directly compared across the two methods.

The token audit using the actual model tokenizer found 0 truncated examples and 0 examples with no retained answer tokens in each split. That check is specific to these files and this tokenizer; it does not validate code correctness.

## Result on all held-out hunks

| Variant | Exact matches | Number of hunks | Source commits |
|---|---:|---:|---:|
| Base | 0 | 31 | 4 |
| Prior unmasked adapter | 0 | 31 | 4 |
| New prompt-masked adapter | 0 | 31 | 4 |

Generation used temperature 0 and a 256-token cap. The prompt-masked adapter returned nonempty text on all cases, but many outputs were incomplete or wrong. Exact-match checking is narrow: semantically equivalent changes may be counted wrong. Generated code was not compiled, tested against peers or reviewed for security, so these results do not measure functional correctness. The 31 hunks are correlated within four commits from one repository; they are not 31 independent projects. Four of the cases were inspected during earlier experiments, so this split is now a development set, not a pristine final test.

The new adapter produced no measured exact-match gain on this set. Its last reported training loss was 1.356, and sampled validation loss was 0.394; these are not proof of useful behavior or directly comparable to unmasked loss. No model or generated output should be deployed.

## Reproduce

With the combined local dataset and pinned base model available, first run `scripts/audit_training_data.py` and inspect its report. Train with the command from `pqc-corpus-lora.md` using a new adapter path and add `--mask-prompt`. Then run:

```sh
python scripts/evaluate_real_changes.py --model /path/to/base --adapter artifacts/masked-lora --compare-adapter artifacts/pqc-corpus-lora --test artifacts/pqc-corpus-experiment/test.jsonl --manifest artifacts/pqc-corpus-experiment/test-manifest.jsonl --selection all --limit 31 --output artifacts/masked-lora/heldout-all.json
```

Adapters, raw third-party code and generated responses remain local and ignored by Git. The experiment code and provenance are tracked.

## Next research steps

1. Build a genuinely independent test set from repositories and commits not previously used for training or model selection. Investigate the released [PQCMigrate-Bench](https://arxiv.org/abs/2612.06106), which describes repository-level tasks and hidden tests. We have not located or run its release; do not claim benchmark scores.
2. Obtain independently reviewed examples that include the full task, source revision, intended behavior and executable tests. A merged PR or keyword match alone does not prove expert review, and current labels are not independently reviewed.
3. Improve training examples to include coherent code context and actual migration objectives instead of isolated changed lines. Compare fixed datasets, seeds, lengths, and masked versus unmasked loss; report failures and truncation.
4. Test a compact code-specialized base such as [Qwen2.5-Coder-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct) against the current base before fine-tuning. Model architecture and size change together, so do not attribute differences to one factor without controls. Check hardware, license and source revisions first.
5. Evaluate generated changes with isolated builds, regression and independent-peer tests and expert review; report compilation failures and tests not run separately. Do not execute arbitrary generated code on the host.
