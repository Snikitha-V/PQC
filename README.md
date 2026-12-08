# QuantumShift

QuantumShift is an early, offline research prototype for locating a narrow set of Python cryptographic calls. It scans without executing the target code and produces evidence, coverage counts and warnings. It includes an initial migration planner and an optional model-command interface. It does not train a model or generate patches.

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

## Plan a finding

Create a JSON scan report first, then select a zero-based index from its `findings` array:

```sh
quantumshift scan tests/fixtures/scan --format json > /tmp/quantumshift-scan.json
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --format json
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --mock-model --format json
```

The default is deterministic and offline. The mock demonstrates the interface; it is not a trained model. Plans separate findings, inferences, unknowns, compatibility checks and recommended actions. All plans require human review.

For a real model, supply a command you have configured separately: `quantumshift plan REPORT --finding 0 --model-command 'your-adapter ...' --model-name MODEL --allow-model-data`. The adapter receives a JSON request on stdin and returns `{"suggestions": ["..."]}` on stdout. It can send metadata to an external provider. By default only the selected finding's metadata is included; add `--include-evidence` to include its source line. Model output is untrusted and labeled unverified. QuantumShift also supports the OpenAI Responses API directly, as described below. It does not transmit source by default. See [planning contract](docs/tasks/05-planning-model.md).

### OpenAI model integration

Set `OPENAI_API_KEY` in the environment securely, then opt in to sending the selected finding metadata:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --openai --model-name gpt-4.1-mini --allow-model-data --format json
```

This invokes the OpenAI Responses API and may incur API charges. The API key is read from the environment and is not written to the plan. The request sets `store: false`; provider data-handling policies may still apply. The selected path, line, rule and algorithm metadata are sent; the source line is sent only with `--include-evidence`. Model responses are unverified and are not security approval. A ChatGPT login alone is not an API key. Choose a model available to your API account.

### Local Ollama model

With Ollama running and a model installed, select it explicitly:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --ollama --model-name llama3.1:latest --allow-model-data --include-evidence --format json
```

Add `--source-root /path/to/scanned/repo` to include up to 12 surrounding lines on each side (maximum 8 KiB) in the model request. Use it only for code you are willing to share with the selected provider; paths and source lines can contain secrets. The scanner finding must still match the file.

The client connects to `127.0.0.1:11434`; the selected model must be local if local-only handling is required. `--include-evidence` is optional. This Ollama command uses pretrained weights. Separate local LoRA experiments are documented for [small examples](docs/evaluations/finetune-smoke.md) and [real PQC-related code changes](docs/evaluations/real-changes-lora.md), and [PQC-Corpus](docs/evaluations/pqc-corpus-lora.md), and [prompt masking](docs/evaluations/prompt-mask-ablation.md), and [Qwen Coder with approved-source examples](docs/evaluations/qwen-coder-reviewed.md); none of the experimental adapters is reliable for migration. See the [local-model experiment](docs/evaluations/ollama-planning-pyca.md).

## Current limitations

Only the seven Python AST rules in PRD section 10 are supported. This is not full cryptographic discovery: dynamically loaded keys, wrappers, cross-function flows, other languages, infrastructure and dependency behavior are outside coverage. This initial scanner does not perform control-flow analysis and may miss or misclassify cases involving conditional execution or shadowing. Findings require human review. A clean scan does not mean the repository is quantum-safe, and no reliable migration, model accuracy measurement or benchmark score has been produced.

# PQC
