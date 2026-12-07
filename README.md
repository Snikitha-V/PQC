# QuantumShift

QuantumShift is an early, offline research prototype for locating a narrow set of Python cryptographic calls. It scans without executing the target code and produces evidence, coverage counts and warnings. It does not yet contain an ML model, migration planner or patch generator.

## Start

Python 3.11 or newer is required. The following installation was verified in a virtual environment; installing development dependencies requires access to a Python package index or a suitable local cache.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
quantumshift scan tests/fixtures/scan --format text
quantumshift scan tests/fixtures/scan --format json > /tmp/quantumshift-scan.json
python -m quantumshift.evaluate tests/fixtures/scan/expected.json /tmp/quantumshift-scan.json
```

To scan a different local directory, replace `tests/fixtures/scan` with its path. Use `--max-file-bytes N` to adjust the 1 MiB per-file default. JSON is written to standard output; redirect it outside the target tree. Evidence contains source lines and may contain sensitive information.

The two authored fixture files currently have eight expected findings. Their result is a local correctness check, not a real-world accuracy estimate. See [development tasks](docs/tasks/README.md), [workflows](docs/flows/README.md), [the open-source scan report](docs/evaluations/pyca-cryptography-2026-12-07.md), and [PRD](PRD.md).

## Current limitations

Only the seven Python AST rules in PRD section 10 are supported. This is not full cryptographic discovery: dynamically loaded keys, wrappers, cross-function flows, other languages, infrastructure and dependency behavior are outside coverage. This initial scanner does not perform control-flow analysis and may miss or misclassify cases involving conditional execution or shadowing. Findings require human review. A clean scan does not mean the repository is quantum-safe, and no migration or benchmark score has been produced.

# PQC
