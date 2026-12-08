# Qwen2.5-Coder with upstream-approved change examples

Date: 2026-12-08. Exploratory code-hunk completion only; not an end-to-end PQC migration or security benchmark.

## Model and training

Base: [mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit](https://huggingface.co/mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit), revision `b3252a2f97102b1fb1571fec2c9b27219a8536be`, 4-bit MLX conversion, Apache-2.0 per model card. Local MLX-LM 0.30.7 on Apple Silicon. LoRA: 4 layers, 100 iterations, batch size 1, 1024-token maximum, learning rate 1e-5, seed 42, prompt loss masked, five sampled validation batches. The run reported about 1.319M trainable parameters, peak memory 2.102 GB, step-100 train loss 1.090 and sampled validation loss 0.276. These losses are diagnostics, not migration correctness.

Training used **46 hunks from six commits and five upstream-approved PRs** in RustCrypto/KEMs. Two hunks from the approved [FIPS 203 update](https://github.com/RustCrypto/KEMs/pull/47) were new to our prior dataset; 44 existing hunks were selected after checking upstream approval provenance. The dataset is heavily skewed: 31 hunks come from one PR. Approval was at the PR level and does not establish independent review of each extracted fragment, its label, model training, or produced code. Most source changes improve an existing PQC implementation, not migrate a full application. The [metadata and review provenance](../../data/reviewed/README.md) describe the checks and exclusions.

Input is a commit subject, path and removed lines; output is added lines from the diff. It is a weak partial-code task with little application context and is not the current planner's natural-language interface. Validation and test data come from different repositories, but may share code or have been seen during base-model pretraining. A tokenization audit found no truncated examples or empty response loss in any split at 1024 tokens. The weights and extracted third-party code stay local under ignored `artifacts/` and were not pushed.

## Development-set test

With greedy generation and a 256-token output cap, Qwen Coder before and after tuning each scored **0 exact matches out of 31 hunks**. The 31 hunks are from only four SSHJ commits and were already used during earlier iterations; they are a development set, not an untouched benchmark. Exact matching is strict and may reject valid alternatives, and no generated code was compiled, executed or reviewed for security. The result shows no exact-match gain on this narrow check; it does not prove a difference in migration performance. Do not use the adapter for migration decisions or code deployment.

## Proper benchmark status

The [PQCMigrate-Bench paper](https://arxiv.org/abs/2612.06106) describes 22 repository-level tasks and says its benchmark and harness are released, but searches of GitHub and Hugging Face and the paper's accessible HTML did not locate a runnable distribution. We have not run it. Docker is installed but the daemon was not running, so no isolated generated-code execution or interoperability checks were performed. A proper independent benchmark with executable tests and expert review remains outstanding.

## Reproduction

Use the prior dataset from `data/real_changes_README.md`, GitHub review metadata from `scripts/check_upstream_reviews.py`, and a checkout with `refs/quantumshift/pr47` at the approved head. Run `scripts/prepare_approved_changes.py` to prepare the local split; see [review provenance](../../data/reviewed/README.md). Audit token lengths using `scripts/audit_training_data.py`, then use the MLX-LM command in `prompt-mask-ablation.md` with the Qwen Coder model and this dataset. Evaluate with `scripts/evaluate_real_changes.py --selection all --limit 31`; this reproduces only the development-set diagnostic, not a functional benchmark.
