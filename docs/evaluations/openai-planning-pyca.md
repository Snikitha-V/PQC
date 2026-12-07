# OpenAI planner integration: pyca/cryptography

Target: [pyca/cryptography](https://github.com/pyca/cryptography), revision `5c547be8b509b162a1d38d88fc0fd1d2dc00c4ff`; see the [scanner report](pyca-cryptography-2026-12-07.md) for provenance and limitations.

The scanner parsed 245 Python files. Finding 0 is RSA key generation at `docs/development/custom-vectors/rsa-oaep-sha2/generate_rsa_oaep_sha2.py:25`.

A scan → plan → OpenAI-adapter test with a **simulated HTTP response** succeeded. This validates the integration path, not a real model's output. A real request was attempted and returned `OPENAI_API_KEY is not configured` before any network request. No real model quality, performance or security conclusion has been measured.

To run a live test after configuring credentials and API access:

```sh
quantumshift scan /path/to/cryptography --format json > /tmp/pqc-pyca-scan.json
quantumshift plan /tmp/pqc-pyca-scan.json --finding 0 --openai --model-name gpt-4.1-mini --allow-model-data --format json > /tmp/pqc-pyca-plan.json
```

Record the tested repository revision, selected finding, actual model, timestamp, selected context, results and limitations. Review suggestions against the source and protocol requirements; one result is not an accuracy benchmark. Do not include the API key or unreviewed sensitive code in committed artifacts.
