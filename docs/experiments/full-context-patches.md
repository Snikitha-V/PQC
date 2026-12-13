# Full-context patch experiment: preparation status

This experiment is unfinished. The interrupted Qwen2.5-Coder-1.5B LoRA run produced no completed adapter or comparative evaluation. Do not interpret the data audit or passing tests as evidence of model improvement.

## Task and data

The prototype supplies the complete pre-change **single file**, repository name, path and upstream commit subject; it asks the model for a unified diff. It does not provide full repository context, dependencies or the downstream system's requirements. Commit subjects are imperfect instructions and may reveal aspects of the answer. The extracted change can contain work unrelated to a classical-to-post-quantum migration; for example, some RustCrypto changes optimize an existing ML-KEM implementation. These candidates need individual review before being labeled as migrations or used to support a migration claim.

Local artifacts are derived from third-party repositories and are not committed. `scripts/build_fullfile_dataset.py` extracts the source pairs, `scripts/build_patch_dataset.py` makes patch targets, and `scripts/filter_fullfile_length.py` excludes examples that exceed the model's sequence limit. Filtering does not silently truncate examples. Training examples marked `upstream_approved_head` refer to upstream PR approval, not independent review of the extracted example.

The current local `artifacts/fullcontext-ready` has 11 training files from 11 commits across two repositories (four with upstream approval and seven unreviewed), four unreviewed validation files from two commits in one repository, and eight test files from one commit in one repository with unverified review status. These counts are too small and concentrated for a proper migration benchmark. A repository-level split does not establish that pretrained model knowledge excludes the held-out changes.

## Lightweight checks

Run `.venv/bin/python scripts/audit_patch_dataset.py artifacts/fullcontext-ready` to check split repository overlap, duplicate IDs, hashes, and whether each reference patch reproduces its recorded target. This is an integrity check, not a semantic or security review. The audit runs Git patch application only on disposable files; it does not execute the source.

`scripts/evaluate_fullfile.py` can compare a base model and a completed adapter for generation stop reasons, patch application and exact reference match. These are diagnostic measurements, not functional or security tests; equivalent valid migrations can differ from a reference. A reliable benchmark still needs independently reviewed, diverse migration tasks, hidden tests, appropriate isolated execution, reproducible environments and base-versus-adapter measurements. Never execute generated code on the host.

## Before training again

Review and label candidate changes as actual migration tasks, expand independently sourced training and held-out repositories, verify licenses and review provenance, and establish benchmark tasks with functional checks. Choose a machine and resource limit suitable for training; the previous local run was stopped because it slowed the laptop. Keep incomplete model artifacts local and do not claim an adapter has been trained until the run and evaluation complete.
