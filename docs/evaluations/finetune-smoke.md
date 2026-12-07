# Local LoRA fine-tuning smoke test

Date: 2026-12-07. Trained locally on Apple Silicon (16 GB memory) with MLX-LM 0.30.7. The base was `mlx-community/Qwen2.5-0.5B-Instruct-4bit`, revision `a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3`. This is a different model from the installed Llama 3.1, not a fine-tune of Llama. It was chosen to fit a small experiment.

Data: 2 training examples, 1 validation example and 1 held-out test example. Examples are paraphrased from real public sources with authored target answers; they are not raw migration patches or independently validated security advice. See [dataset provenance](../../data/finetune/README.md). This is too little data for useful fine-tuning or generalization claims; there may be public-source contamination in the base model.

Training used 20 iterations, batch size 1, 4 layers, max sequence length 512, seed 42, learning rate 1e-5. Training completed and wrote a 2.8 MB LoRA adapter. Reported validation loss fell from 5.883 to 2.677 on a single validation example. These numbers are training diagnostics, not a model quality or security measurement.

A deterministic held-out generation compared base and adapter on the separate age case. The base produced a generic response in a JSON code fence rather than the requested schema and was truncated. The fine-tuned adapter returned a JSON-shaped response but repeated the instructions instead of giving a useful migration plan. A separate planner attempt using the fine-tuned adapter on the pyca finding failed because the generated output was invalid JSON; the planner safely returned an error. Neither result passes a useful migration-planning quality check. No security review or large benchmark was performed.

Adapter files are kept locally in ignored `artifacts/finetune-smoke/` and are not committed. Base weights were cached in a temporary directory; obtain the pinned revision again if the cache disappears. Commands to reproduce the training are in the dataset README; to compare outputs run:

```sh
python scripts/evaluate_mlx.py --model /path/to/pinned/model --adapter artifacts/finetune-smoke --test data/finetune/test.jsonl
```

Do not use this adapter for migrations. A credible next experiment requires a larger, licensed and independently reviewed dataset, stronger model, repository-level held-out cases, repeatable evaluation, and human cryptography review.
