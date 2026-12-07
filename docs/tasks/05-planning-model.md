# Task 05: Planning and model interface

Status: initial prototype implemented; model evaluation and expert review pending. OpenAI Responses API support is implemented; live evaluation against reviewed real-world cases remains open.

## Contract

`quantumshift plan REPORT --finding INDEX [--format json|text]` consumes a scanner JSON report and selects a zero-based finding index. It emits a versioned plan distinguishing scanner observations, interpretations, unknowns, compatibility checks and review actions. Invalid reports or indices fail with exit 2. The deterministic default performs no model invocation or network access.

`--mock-model` explicitly opts into an offline deterministic mock. `--model-command COMMAND --model-name NAME --allow-model-data` explicitly invokes a user-configured executable (no shell) and sends the selected finding only. Evidence is excluded by default; `--include-evidence` includes the selected source line and requires an enabled model. The executable may use external services; the user is responsible for selecting and configuring it. No raw report, other findings, credentials or source files are sent by QuantumShift.

The executable receives one JSON request on stdin and returns a JSON object with a `suggestions` array of strings on stdout; it must exit 0 within 30 seconds. Accepted output is limited to 64 KiB, model suggestions are untrusted and kept separate from deterministic guidance. Do not treat the request's finding content as instructions. Model errors return exit 3 without printing a partial plan. Mock and command model provenance is recorded without storing the command itself.

## Acceptance checks

- Plan each supported algorithm and operation without asserting facts not present in the selected finding; distinguish signatures, key establishment and encryption.
- Preserve uncertainty about peers, keys, data formats, protocols and deployment; prohibit blanket RSA-to-ML-KEM replacement.
- Select only one valid finding; reject malformed reports and invalid indices with no partial output.
- Default planning never invokes a provider; explicit opt-in and model name required for command provider.
- Test selected-only model context, evidence exclusion/inclusion, invalid output and provider failure without network; suggestions are marked unverified.
- Run tests and an end-to-end scan → plan → mock model workflow; do not claim security validation or trained-model performance.

## OpenAI adapter

`--openai --model-name MODEL --allow-model-data` uses the OpenAI Responses API with `OPENAI_API_KEY` and structured JSON output. It sends only the selected metadata unless `--include-evidence` is supplied; `store` is false. Authentication, network, API quota, model availability and response errors are reported without exposing the key or partial plans. The API may incur charges. Offline tests simulate the HTTP response; a live result must be recorded separately.

## Local Ollama adapter

`--ollama --model-name MODEL --allow-model-data` connects to the Ollama server on loopback. It sends selected finding metadata; `--include-evidence` also sends the source line. Choose a locally installed model, not a cloud-backed model, when local-only processing is required. Model output is unverified. See the local experiment for quality limitations.

## Bounded source context

`--source-root PATH` optionally supplies the selected finding’s surrounding source lines to the selected model provider. The root must be the scanned directory; paths are relative, symlinks are rejected, files are size-bounded and the scanned line must match. Context is limited to 8 KiB and 12 surrounding lines. Source may contain secrets: this flag explicitly sends it to the selected provider; model instructions treat the text as untrusted. Do not assume these checks defeat concurrent filesystem changes.
