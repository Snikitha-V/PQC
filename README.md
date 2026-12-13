<div align="center">

# ⚛️ QuantumShift

### See the cryptography. Navigate the shift.

**A Python cryptography discovery and migration-planning research toolkit.**

Find selected RSA and X25519 usage, trace it back to source, and turn findings into a starting point for post-quantum migration discussions.

[Get started](#-get-started) · [See it in action](#-see-it-in-action) · [Explore the toolkit](#-explore-the-toolkit) · [Research](#-research-lab) · [Limitations](#-scope--limitations)

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Runtime dependencies](https://img.shields.io/badge/runtime%20dependencies-zero-00BFA6)
![Scanner](https://img.shields.io/badge/scanner-offline-7C3AED)
![Status](https://img.shields.io/badge/status-research%20prototype-F59E0B)

</div>

---

> **The mission:** Make the first step toward cryptographic migration tangible: find relevant code, surface the evidence, and give humans a better starting point for review.
>
> QuantumShift is a research prototype. Findings and plans require human review; a clean scan does **not** establish that a repository is quantum-safe.

## ✨ From source code to migration conversation

```text
  PYTHON SOURCE          OFFLINE ANALYSIS          HUMAN REVIEW
 ┌──────────────┐       ┌────────────────┐       ┌─────────────────┐
 │ RSA / X25519 │ ────▶ │ AST + 7 rules  │ ────▶ │ Findings + plan │
 └──────────────┘       └────────────────┘       └─────────────────┘
                              │                          │
                         text or JSON              optional models
```

| Capability | What you get |
| :--- | :--- |
| 🔎 **Discover** | An offline, read-only scan for selected Python cryptographic calls. Target code is never executed. |
| 🧭 **Investigate** | Source locations and evidence, plus coverage counts and warnings in text or JSON. |
| 🗺️ **Plan** | Deterministic guidance that separates findings, inferences, unknowns, compatibility checks, and recommended actions. |
| 🧪 **Experiment** | Optional model-assisted planning and research workflows for datasets, fine-tuning, and patch evaluation. |

## 🚀 Get started

Requires **Python 3.11+**. Installing development dependencies requires a package index or a suitable local cache.

```sh
# Create an environment and install QuantumShift
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'

# Check the project and scan the included fixtures
python -m pytest -q
quantumshift scan tests/fixtures/scan --format text
```

Ready to explore your own code? Replace `tests/fixtures/scan` with a directory to scan. Use `--max-file-bytes N` to change the default 1 MiB per-file limit.

## ⚡ See it in action

The included fixtures produce output like this (excerpt):

```text
positive.py:4:7 PY-RSA-KEYGEN key_generation: key = rsa_alias.generate_private_key(public_exponent=65537, key_size=2048)
positive.py:5:1 PY-RSA-SIGN sign: key.sign(data, padding, algorithm)
positive.py:10:8 PY-X25519-KEYGEN key_generation: xkey = XKey.generate()
positive.py:11:1 PY-X25519-EXCHANGE key_exchange: xkey.exchange(peer)
Coverage: 2 parsed, 0 skipped, 2 eligible Python files.
```

Each finding links an operation to a source location and line of evidence. Coverage and warnings help you understand what the scan could actually inspect.

## 🧰 Explore the toolkit

### Scan → save → evaluate

```sh
quantumshift scan tests/fixtures/scan --format json > /tmp/quantumshift-scan.json
python -m quantumshift.evaluate tests/fixtures/scan/expected.json /tmp/quantumshift-scan.json
```

The two authored fixture files contain eight expected findings. This is a local correctness check, not a real-world accuracy estimate. Save reports outside the target tree; they can contain sensitive source lines.

### Turn a finding into a plan

Choose a **zero-based index** from the JSON report's `findings` array:

```sh
# Deterministic, offline guidance
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --format json

# Demonstrate the model interface with an offline mock
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --mock-model --format json
```

The mock demonstrates the interface; it is not a trained model. The default planner is deterministic and offline. Model-assisted suggestions are optional, unverified, and require explicit opt-in.

<details>
<summary><strong>🤖 Bring your own model adapter</strong></summary>

Use `--model-command 'your-adapter ...' --model-name MODEL --allow-model-data` with a separately configured adapter. It receives a JSON request on stdin and returns `{"suggestions": ["..."]}` on stdout. The selected finding's metadata is included by default; `--include-evidence` also includes its source line. An adapter may send this data to an external provider. See the [planning contract](docs/tasks/05-planning-model.md).

</details>

<details>
<summary><strong>☁️ OpenAI Responses API</strong></summary>

Set `OPENAI_API_KEY` securely in your environment, then explicitly opt in:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --openai --model-name gpt-4.1-mini --allow-model-data --format json
```

This may incur API charges. The key is not written to the plan, and the request sets `store: false`; provider data-handling policies may still apply. The selected path, line, rule, and algorithm metadata are sent. The source line is sent only with `--include-evidence`. A ChatGPT login alone is not an API key; choose a model available to your API account.

</details>

<details>
<summary><strong>🏠 Local Ollama model</strong></summary>

With Ollama running and a model installed:

```sh
quantumshift plan /tmp/quantumshift-scan.json --finding 0 --ollama --model-name llama3.1:latest --allow-model-data --include-evidence --format json
```

The client connects to `127.0.0.1:11434`. `--include-evidence` is optional. Add `--source-root /path/to/scanned/repo` to include up to 12 surrounding lines on each side (maximum 8 KiB); the scanner finding must still match the file. Only share paths and source you are willing to send to the selected provider.

</details>

### What can it find?

| Algorithm | Supported operations |
| :--- | :--- |
| **RSA** | Key generation, signing, verification, encryption, decryption |
| **X25519** | Key generation, key exchange |

These are seven specific Python AST rules, not a complete cryptographic inventory. See [PRD section 10](PRD.md) for the precise contract.

## 🔬 Research lab

QuantumShift also explores the harder question: how can tools help people reason about and evaluate migration changes? The repository includes early experiments in migration datasets, local fine-tuning, and patch evaluation. These have not produced a reliable migration adapter or a benchmark score.

- **Patch experiments:** [Full-context patches](docs/experiments/full-context-patches.md) · [Reviewed pilot](docs/experiments/reviewed-pilot.md)
- **Planning and scanning:** [Local Ollama planning](docs/evaluations/ollama-planning-pyca.md) · [Open-source scan report](docs/evaluations/pyca-cryptography-2026-12-07.md)
- **Fine-tuning:** [Small examples](docs/evaluations/finetune-smoke.md) · [Real changes](docs/evaluations/real-changes-lora.md) · [PQC-Corpus](docs/evaluations/pqc-corpus-lora.md) · [Prompt masking](docs/evaluations/prompt-mask-ablation.md) · [Qwen Coder](docs/evaluations/qwen-coder-reviewed.md)

Generated artifacts and third-party source material are kept local. The reports document methods, incomplete runs, and limitations.

## 🧱 Scope & limitations

- The scanner covers only the seven Python AST rules above. It does not cover other languages, infrastructure, dependency behavior, dynamically loaded keys, wrappers, or cross-function flows.
- It does not perform control-flow analysis and may miss or misclassify cases involving conditional execution or shadowing.
- A finding is a starting point for investigation, not a complete security assessment. Model suggestions are untrusted and are not security approval; no reliable migration or model accuracy measurement has been established.

---

<div align="center">

**Explore today. Prepare for what's next.**

[Development tasks](docs/tasks/README.md) · [Workflows](docs/flows/README.md) · [Product requirements](PRD.md)

</div>
