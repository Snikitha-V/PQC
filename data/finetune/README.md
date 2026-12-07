# Small fine-tuning feasibility dataset

These are manually written summaries and target suggestions based on public sources, not copied upstream patches or expert-validated security guidance. This tiny set is for pipeline feasibility only; it is not sufficient for a useful or safe PQC model. Each split uses a different repository or deployment. Related repositories and changes must stay in one split when expanding. Do not train on the held-out test case.

- Train: [RustCrypto/KEMs PR 47](https://github.com/RustCrypto/KEMs/pull/47) and [SSH.NET release notes](https://github.com/sshnet/SSH.NET/releases).
- Validation: [Cloudflare edge-to-origin documentation](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-to-origin/).
- Test: [age documentation](https://github.com/FiloSottile/age/blob/main/doc/age-keygen.1.ronn).

Labels were authored for this experiment and have not been independently reviewed. Model pretraining may have included these public sources. Counts: 2 train, 1 validation, 1 test. The corpus is too small to evaluate generalization, security, or real migration quality.

For a disposable local smoke run (requires Apple Silicon, MLX-LM and access to model weights), an example is:

```sh
python -m mlx_lm lora --model mlx-community/Qwen2.5-0.5B-Instruct-4bit --train --data data/finetune --adapter-path /tmp/pqc-adapter --iters 20 --batch-size 1 --num-layers 4 --max-seq-length 512 --steps-per-report 5 --steps-per-eval 10 --seed 42
```

Evaluate on `test.jsonl` only after training. Adapters and model weights should not be committed by default. The small model is different from the original Llama model and cannot be compared as a before/after Llama fine-tune.
