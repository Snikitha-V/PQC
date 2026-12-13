# Reviewed migration pilot

This is a pipeline smoke test, not a proper migration benchmark or evidence of improvement.

## Data and review

`scripts/build_reviewed_pilot.py` extracts four modified production files from [SSHJ commit 21e8224](https://github.com/hierynomus/sshj/commit/21e822457da1bce15013fdf6a9b8c4b20f7a09ee), which adds the `mlkem768x25519-sha256` key exchange. Each file-level diff was inspected for relevance: factory registration, raw X25519 shared-secret access, shared-secret encoding, and use of that encoding in key derivation. These are related pieces of one larger change; they are not independent tasks or a security review, and several depend on other files from the commit. The input supplies only the changed file and a commit subject, so it does not supply the full repository context needed for these dependencies. The upstream repository's license at the commit is Apache-2.0. Source contents remain local.

The unreviewed validation set uses four files from two golang/crypto commits; the test set uses eight files from one age commit. The repositories are disjoint, but the latter was used in an earlier smoke test and may be represented in model pretraining. Their functional correctness has not been checked. An audit verifies source/target hashes, review metadata and reference patch application, not migration safety.

## Training and diagnostic results

An 8,192-token, four-iteration LoRA run was interrupted during iteration 3 after the laptop became unresponsive. It produced no completed adapter. Reducing the maximum sequence length to 2,048 retained two training, one validation and three test files; this selected subset is not representative. A two-iteration LoRA run on Qwen2.5-Coder-1.5B-Instruct-4bit completed with two adapted layers, 0.659 million trainable parameters and 2.723 GB reported peak memory. Validation loss on a single unreviewed file was 0.717 at iteration 1 and 0.713 at iteration 2; this is not evidence of improvement.

The base and adapter were each evaluated on the same three held-out age files with a 256-token output limit. All six outputs reached the limit and none were evaluated for patch application. There were zero exact matches for both variants. Since all outputs were truncated, this comparison cannot determine model quality or whether fine-tuning helped. The generated outputs and model weights are local, under `artifacts/`.

Docker Desktop started, but fetching `golang:1.24-alpine` stalled while obtaining registry credentials; the download was interrupted and Docker was stopped to reduce load. No isolated compilation, upstream tests, handshake tests, or functional benchmark ran. Do not interpret these results as security validation.

To make a meaningful comparison, collect and independently review multiple actual migration changes across projects, supply sufficient pre-change multi-file context and explicit task instructions, construct repository-held-out functional tasks with pinned environments and tests, and run base and adapter with enough output budget without truncation. Use a machine with enough memory or a bounded remote training environment. Verify original and migrated baselines before scoring model patches.
