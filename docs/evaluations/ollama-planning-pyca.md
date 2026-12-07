# Local model planning experiment

Date: 2026-12-07. Repository: [pyca/cryptography](https://github.com/pyca/cryptography) at `5c547be8b509b162a1d38d88fc0fd1d2dc00c4ff`. Scanner selected finding 0: RSA key generation in `docs/development/custom-vectors/rsa-oaep-sha2/generate_rsa_oaep_sha2.py:25`. This is a test-vector generation script, not an identified production deployment.

Model: locally installed Ollama `llama3.1:latest` (model ID reported by `ollama list`: `46e0c10c039e`), prompt `planning-v1`. The selected metadata and source line were included; no other code was provided in the request. The local API returned a valid structured response and the planner marked it unverified.

The model suggested reviewing the RSA public exponent, key size and compliance requirements. **It did not produce a substantive post-quantum migration plan** from this sparse input. Its suggestion to consider a more secure alternative to exponent 65537 should not be accepted without expert evidence, and it did not identify the surrounding test-vector context. This demonstrates that successful structured output is not evidence of useful or secure advice. More context and evaluated examples may help, but that remains to be tested.

Reproduce after installing Ollama and pulling the chosen local model:

```sh
quantumshift scan /path/to/cryptography --format json > /tmp/pqc-pyca-scan.json
quantumshift plan /tmp/pqc-pyca-scan.json --finding 0 --ollama --model-name llama3.1:latest --allow-model-data --include-evidence --format json > /tmp/pqc-local-plan.json
```

One finding and one run do not establish accuracy. No fine-tuning, benchmark or security audit was performed. Never automatically apply generated cryptographic changes.
