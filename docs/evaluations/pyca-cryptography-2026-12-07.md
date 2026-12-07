# Open-source scan: pyca/cryptography

- Repository: https://github.com/pyca/cryptography
- Revision: `5c547be8b509b162a1d38d88fc0fd1d2dc00c4ff`
- Source license: Apache-2.0 or BSD-3-Clause, per the repository's LICENSE. The source was downloaded to a temporary directory; it is not redistributed here.
- Date: 2026-12-07. Scanner: local QuantumShift 0.1 prototype, seven syntax rules in PRD section 10. The target's code was not executed.

## Procedure

Clone the repository and check out the revision above, then run (from this repository, with the documented virtual environment active):

```sh
quantumshift scan /path/to/cryptography --format json > /tmp/quantumshift-pyca-result.json
```

The original checkout was shallow and stored at `/private/tmp/quantumshift-pyca-cryptography`. The JSON output was stored outside the checkout. `git status --porcelain` showed no changes to the checkout after scanning.

## Results

- Python files: 245 eligible, 245 parsed, 0 skipped.
- Findings: 53 total: 7 RSA key generation, 1 RSA encryption, 44 X25519 key generation, and 1 X25519 exchange.
- Warnings: one skipped symbolic link (`CLAUDE.md`); no Python parsing warnings.
- Spot checks: [`generate_rsa_oaep_sha2.py` line 25](https://github.com/pyca/cryptography/blob/5c547be8b509b162a1d38d88fc0fd1d2dc00c4ff/docs/development/custom-vectors/rsa-oaep-sha2/generate_rsa_oaep_sha2.py#L25) generates an RSA key, and its [line 76](https://github.com/pyca/cryptography/blob/5c547be8b509b162a1d38d88fc0fd1d2dc00c4ff/docs/development/custom-vectors/rsa-oaep-sha2/generate_rsa_oaep_sha2.py#L76) calls encryption on a derived public key. [`test_x25519.py` line 184](https://github.com/pyca/cryptography/blob/5c547be8b509b162a1d38d88fc0fd1d2dc00c4ff/tests/hazmat/primitives/test_x25519.py#L184) tests an X25519 exchange with an invalid argument. These are test/vector-generation cases, not automatically production migration candidates.

No independent complete inventory or exhaustive label set was produced for this repository. The three spot checks establish only that those findings correspond to the cited calls; they do not establish precision, recall, or a security assessment. Rust code, loaded keys, cross-function flows and many cryptographic APIs are outside scanner coverage. The result must not be interpreted as a PQC migration benchmark or a judgment about the upstream project.
