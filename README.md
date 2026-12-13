<div align="center">

# QuantumShift

**Explore cryptographic usage today. Prepare for post-quantum migration tomorrow.**

An early research prototype for finding selected cryptographic calls in Python,
reviewing the evidence, and exploring migration plans.

[Quick start](#quick-start) · [How it works](#how-it-works) · [Planning](#plan-a-finding) · [Research](#research-and-experiments) · [Limitations](#current-limitations)

</div>

> **Research prototype:** Findings and plans need human review. A clean scan does not mean a repository is quantum-safe, and the experimental models are not reliable migration tools.

## At a glance

| | |
| --- | --- |
| **Scan** | Find a narrow set of Python cryptographic calls without executing target code. |
| **Understand** | Review source evidence, coverage counts, and warnings in text or JSON. |
| **Plan** | Explore deterministic migration guidance or opt in to model-assisted suggestions. |
| **Experiment** | Investigate local training data and patch evaluation workflows. |

## How it works

```text
Python source  ──►  Offline scan  ──►  Findings + evidence  ──►  Reviewed plan
```

The scanner uses Python's AST and runs offline. The default planner is deterministic and offline, too. Model integrations are optional and require explicit opt-in; their suggestions are unverified.

## Quick start

You'll need **Python 3.11 or newer**. Installing development dependencies requires access to a Python package index or a suitable local cache.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
quantumshift scan tests/fixtures/scan --format text
```

To scan your own code, replace `tests/fixtures/scan` with the directory you want to inspect. Use `--max-file-bytes N` to change the default 1 MiB per-file limit.

### Save and evaluate a scan

```sh
quantumshift scan tests/fixtures/scan --format json > /tmp/quantumshift-scan.json
python -m quantumshift.evaluate tests/fixtures/scan/expected.json /tmp/quantumshift-scan.json
```

JSON goes to standard output; save the report outside the target tree. Reports can contain source lines and sensitive information. The two authored fixture files have eight expected findings: this is a local correctness check, not a real-world accuracy estimate.

## Plan a finding

Select a zero-based index from the scan report's `findings` array:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --format json
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --mock-model --format json
```

The first command produces a deterministic plan. The second demonstrates the model interface with a mock, not a trained model. Plans distinguish findings, inferences, unknowns, compatibility checks, and recommended actions.

### Bring your own model

For a separately configured adapter, use `--model-command 'your-adapter ...' --model-name MODEL --allow-model-data`. The adapter receives a JSON request on stdin and returns `{"suggestions": ["..."]}` on stdout. It may send metadata to an external provider. The selected finding's metadata is included by default; `--include-evidence` also includes its source line. See the [planning contract](docs/tasks/05-planning-model.md).

<details>
<summary><strong>OpenAI Responses API</strong></summary>

Set `OPENAI_API_KEY` securely in your environment, then explicitly opt in:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --openai --model-name gpt-4.1-mini --allow-model-data --format json
```

This may incur API charges. The key is not written to the plan, and the request sets `store: false`; provider data-handling policies may still apply. The selected path, line, rule, and algorithm metadata are sent. The source line is sent only with `--include-evidence`. A ChatGPT login alone is not an API key; choose a model available to your API account.

</details>

<details>
<summary><strong>Local Ollama model</strong></summary>

With Ollama running and a model installed:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --ollama --model-name llama3.1:latest --allow-model-data --include-evidence --format json
```

The client connects to `127.0.0.1:11434`. Use a local model if local-only handling is required. `--include-evidence` is optional. Add `--source-root /path/to/scanned/repo` to include up to 12 surrounding lines on each side (maximum 8 KiB); the scanner finding must still match the file. Only share paths and source you are willing to send to the selected provider.

</details>

## Research and experiments

The repository also contains early work on migration datasets, local fine-tuning, and patch evaluation. These experiments have not produced a reliable migration adapter or a benchmark score.

- [Full-context patch experiment](docs/experiments/full-context-patches.md) and [reviewed pilot](docs/experiments/reviewed-pilot.md)
- [Local Ollama planning experiment](docs/evaluations/ollama-planning-pyca.md) and [open-source scan report](docs/evaluations/pyca-cryptography-2026-12-07.md)
- Fine-tuning experiments: [small examples](docs/evaluations/finetune-smoke.md), [real changes](docs/evaluations/real-changes-lora.md), [PQC-Corpus](docs/evaluations/pqc-corpus-lora.md), [prompt masking](docs/evaluations/prompt-mask-ablation.md), and [Qwen Coder](docs/evaluations/qwen-coder-reviewed.md)

Generated artifacts and third-party source material are kept local. See the individual reports for methods, incomplete runs, and limitations.

## Current limitations

- The scanner supports only the seven Python AST rules described in [PRD section 10](PRD.md). It does not cover other languages, infrastructure, dependency behavior, dynamically loaded keys, wrappers, or cross-function flows.
- It does not perform control-flow analysis and may miss or misclassify cases involving conditional execution or shadowing.
- Model suggestions are untrusted and are not security approval. No reliable migration or model accuracy measurement has been established.

## Project documentation

[Development tasks](docs/tasks/README.md) · [Workflows](docs/flows/README.md) · [Product requirements](PRD.md)
