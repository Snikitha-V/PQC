# LoRA experiment on real PQC-related changes

Date: 2026-12-08. This is an exploratory experiment, not a security evaluation or end-to-end migration benchmark.

## Data and provenance

The local extraction used keyword-selected developer-authored commits, split by repository. The generated training data contains original third-party code; it is stored locally in ignored `artifacts/real-changes-data/` and is not redistributed in this repository. Metadata-only manifests are under `data/real_changes/`. Source licenses and reproduction instructions are documented in [dataset details](../../data/real_changes_README.md).

| Split | Repository | Pinned HEAD | Hunks | Commits |
|---|---|---|---:|---:|
| Train | RustCrypto/KEMs | `e481e81c1cf634b04e1ae2d1aeef20e781f42c68` | 257 | 19 |
| Validation | golang/crypto | `988db5b9fb6ef97414c924ef49936378bcf0ca9c` | 53 | 6 |
| Test | hierynomus/sshj | `2ed01d968653bba265b1bdef6e826e09c2874d59` | 31 | 4 |

Each input includes the original commit subject, file path and removed lines; the target is the added lines from the same diff hunk. Keyword filtering is noisy: data includes implementation, tests and refactoring, not just complete migrations. The examples have not been independently reviewed. Small local changes and a commit subject are not enough to reconstruct a whole migration, and adding lines without surrounding context does not produce runnable code. Repository-disjoint splitting does not rule out similar code across repositories or contamination in base-model pretraining.

## Training

Model: `mlx-community/Qwen2.5-0.5B-Instruct-4bit`, revision `a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3`. This is a small Qwen model, not the previously tested Llama. MLX-LM 0.30.7, LoRA, 4 layers, 100 iterations, batch size 1, sequence length 1024, learning rate 1e-5, seed 42. Adapter is stored locally in ignored `artifacts/real-changes-lora/`.

Training loss reported 0.931 at iteration 100. Validation loss on a sample of five validation batches was 2.502 at iteration 1, 1.263 at iteration 50, and 2.158 at iteration 100. Training diagnostics alone do not establish migration quality; sampled batches and the small validation set limit interpretation.

## Held-out test

The base and tuned model were tested on one hunk from each of four distinct SSHJ commits, using deterministic generation and a 256-token cap. Both produced **0/4 exact matches**. The tuned model produced repetition and incorrect code in some outputs. Exact match is a narrow diagnostic, not a functional or security test; neither generated patches were compiled nor verified for interoperability. Do not deploy the adapter.

An earlier exploratory run used five hunks from the same test commit: base 0/5, adapter 1/5 exact matches. The four-commit result above is the preferred report; neither sample supports a general performance claim.

## Reproduce

Generate the data using the command in `data/real_changes_README.md`, then run:

```sh
python -m mlx_lm lora --model /path/to/pinned/base --train --data /path/to/generated/data --adapter-path artifacts/real-changes-lora --iters 100 --batch-size 1 --num-layers 4 --max-seq-length 1024 --steps-per-report 20 --steps-per-eval 50 --val-batches 5 --save-every 100 --seed 42
python scripts/evaluate_real_changes.py --model /path/to/pinned/base --adapter artifacts/real-changes-lora --test /path/to/generated/data/test.jsonl --manifest /path/to/generated/data/test-manifest.jsonl --limit 5 --output artifacts/real-changes-lora/heldout.json
```

The released PQC-Corpus and PQCMigrate-Bench are useful future sources, but this experiment did not train or score on either. More diverse, independently reviewed migration tasks, a stronger model, separate repository-level splits, and functional tests are necessary before measuring useful migration ability.
