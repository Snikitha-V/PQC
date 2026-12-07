# Context experiment: pyca/cryptography

Repository and pinned revision are recorded in [the scan report](pyca-cryptography-2026-12-07.md). The same finding 0 and installed `llama3.1:latest` were used in the [earlier single-line run](ollama-planning-pyca.md) and a new run on 2026-12-07 with `--source-root` and `--include-evidence`. The new request included the source line and a bounded 25-line window. No other files were sent.

The model referred to generation of RSA keys for test vectors, a relevant detail not present in the earlier response, but still focused on exponent and key-size review and did not propose a concrete post-quantum migration. Its speculation about changing the fixed exponent is not substantiated. This informal comparison uses one finding and nondeterministic model output: it cannot establish a causal improvement or safety, and the target is a test-vector script, not an identified deployment.

Reproduce using the same scan report and checkout:

```sh
quantumshift plan /tmp/pqc-pyca-scan.json --finding 0 --ollama --model-name llama3.1:latest --allow-model-data --include-evidence --source-root /path/to/cryptography --format json
```

Inspect any model output against primary sources and have it reviewed before use.
