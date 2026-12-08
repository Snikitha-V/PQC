# PQC-Corpus LoRA comparison

Date: 2026-12-08. This is an exploratory code-hunk completion experiment, not a functional migration or security benchmark.

## Source and data

We accessed the existing [PQC-Corpus](https://huggingface.co/datasets/pqc-datasets/pqc-corpus) via its dataset viewer. The corpus contains real GitHub histories, not a ready-made set of verified migration instructions. The dataset's reported metadata license is CC-BY-4.0; source code in the records remains subject to each originating project's license. We selected only records from [ANSSI-FR/MLA](https://github.com/ANSSI-FR/MLA), which reports LGPL-3.0, and did not redistribute raw snippets or model weights. Historical file-specific licensing still requires verification before reuse or redistribution.

On the first viewer page, 61 records belonged to MLA; 24 had relevant keywords in their subjects, and 15 of those contributed 156 changed Rust hunks after size and duplicate filtering. These are weakly supervised and unreviewed: some are tests, maintenance or implementation changes, not complete application migrations. The data viewer marked the dataset view as partial; this is a page sample, not the entire corpus.

The combined training split had 413 hunks: the previous 257 from RustCrypto/KEMs plus 156 from MLA. The validation set remained 53 Go crypto hunks; the test set remained 31 SSHJ hunks. No exact before/after code-pair overlap was found between splits. Splitting by repository and exact-pair checks do not eliminate near duplicates, shared ancestry or pretraining contamination. [Metadata-only provenance](../../data/pqc_corpus/anssi-manifest.jsonl) is tracked; snippets and local model artifacts are ignored by Git.

Dataset repository metadata reported revision `b169d00762c93398af35a7f4a2aaa112bc17026c`; the viewer response did not independently guarantee that revision. The exact downloaded page had SHA-256 `3e1a2c7cc27a09cdd54b9d175a0883245c132de251c6e7774bd2845f1f81d251`. Generated split hashes: train `f4868a70cb42854aa8e59c32d9853b3edd49616bead4f7e8f7afa87d8afd7a3c`; validation `a1625c7154867bb9fb36e1ea6bd8955055b022018d20511b982c6a87850ac1d0`; test `a325492eae893850a5297a42efb52a5b221c7c6718f56ed7c1c08bc234adbc7d`.

## Training and evaluation

We trained from the same `mlx-community/Qwen2.5-0.5B-Instruct-4bit` base revision `a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3`, using MLX-LM 0.30.7 and LoRA: 4 layers, 100 steps, batch size 1, max sequence 1024, seed 42, learning rate 1e-5. This is a new Qwen adapter, not the installed Llama. It is stored locally at `artifacts/pqc-corpus-lora/` and is not pushed.

| Variant | Training hunks | Exact matches on same 4 test commits |
|---|---:|---:|
| Base Qwen | 0 | 0/4 |
| Prior adapter | 257 | 0/4 |
| PQC-Corpus adapter | 413 | 0/4 |

The four examples were one hunk from each SSHJ test commit. Base output was byte-identical across runs; both adapters gave different outputs for three of four examples. The new adapter still generated incorrect or repetitive fragments. Exact match is a strict, narrow indicator; the outputs were not compiled or tested for security or interoperability. Four cases and one seed are insufficient to show an improvement or establish generalization.

Reported new-run validation losses on five sampled batches were 3.595 at step 1, 1.709 at step 50 and 1.111 at step 100; they are diagnostics, not evidence of security or a directly controlled comparison with the earlier run. More training examples and a lower loss have **not** demonstrated improved migration performance.

## Reproduction

1. Obtain the previous real-change data as described in `data/real_changes_README.md`.
2. Download an authorized viewer page for the `commits_filtered` configuration of `pqc-datasets/pqc-corpus` and verify its hash above. Viewer ordering and revision may change.
3. Run `python scripts/import_pqc_corpus.py --page /path/page.json --base-data /path/previous-data --output /path/combined-data --observed-revision b169d00762c93398af35a7f4a2aaa112bc17026c`.
4. Run the LoRA command in `real-changes-lora.md` with the combined data and a new adapter path. Use `scripts/evaluate_real_changes.py` and the unchanged test manifest to compare the same cases.

No result here validates the trained adapter for use in migrations. Future work needs reviewed full-task examples, independently controlled test repositories, functional checks and expert cryptographic review.
