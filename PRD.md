# QuantumShift: product requirements

Status: research prototype proposal · 7 December 2026

## 1. Product and problem

Developers need to find where applications use quantum-vulnerable public-key cryptography and understand the effects of changing it. Crypto usage may span application code, configuration, libraries, keys, and external peers. A text search alone cannot reliably identify the purpose or dependencies of each use; a model-generated patch alone cannot establish interoperability or security.

QuantumShift is a local-first research tool that inventories cryptographic usage in a repository, proposes evidence-backed migration plans, and eventually generates and evaluates bounded patches. The initial user is a developer or researcher reviewing an open-source project, not an organization seeking an automatic production migration.

**Research question:** Does an evidence-grounded scanner plus a code model identify and implement specified PQC migrations more accurately than a rules-only scanner or the same model without scanner evidence?

## 2. Outcomes and scope

The first usable release is a Python command-line scanner, with deterministic JSON and human-readable reports. It detects a deliberately limited set of Python cryptography-library calls for RSA signing, verification, encryption, decryption and key generation; X25519 key exchange; and relevant configuration references. It records symmetric encryption as context, not as automatically requiring replacement. Unsupported libraries, ambiguous usage, dynamic behavior, and infrastructure outside the repository are marked unknown. It does not claim complete coverage of a full stack.

The next milestone adds a reviewable migration plan and optional model-assisted classification. A later experimental milestone generates patches only for a narrowly specified, testable case. Benchmark-driven migrations of other languages are separate experiments; the Python scanner must not be advertised as supporting those languages.

Out of scope initially: autonomous deployment, production certification, changing live services or keys, implementing cryptographic primitives, scanning a remote system, broad language support, and a dashboard before the CLI and evaluation work. Never claim a repository is quantum-safe merely because a scan found nothing.

## 3. Real cases and lessons

1. **SSH.NET hybrid exchange:** PQCMigrate-Bench describes a patch that passed 33 regression checks but failed a forced exchange with OpenSSH because the hybrid secrets were combined incorrectly. Requirement: test with an independent peer and the exact protocol contract. [Benchmark paper](https://arxiv.org/html/2612.06106).
2. **Skywire compatibility:** the same benchmark describes a new-to-new handshake that worked while an older-peer fallback failed. Requirement: evaluate transition behavior and explicitly record whether fallback is allowed by the task's security policy. [Benchmark paper](https://arxiv.org/html/2612.06106).
3. **Wallet serialization:** an ngchain-js benchmark patch changed crypto code but did not fully update wallet serialization. Requirement: trace key formats, storage and consumers, not only crypto call sites. [Benchmark paper](https://arxiv.org/html/2612.06106).
4. **TLS termination:** Cloudflare documents post-quantum hybrid key agreement on the edge-to-origin connection; that is a separate connection from browser-to-edge. Requirement: inventory endpoints and trust boundaries separately and avoid claiming a TLS key-exchange upgrade also upgrades certificate authentication. [Cloudflare documentation](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-to-origin/).
5. **Standard evolution:** RustCrypto's ML-KEM issue and linked changes moved a draft implementation to final FIPS 203, including test vectors. Requirement: track version, standardized versus draft algorithm names, provenance, and test vectors. [Issue](https://github.com/RustCrypto/KEMs/issues/46), [PQC-Corpus paper](https://arxiv.org/html/2611.10966).

## 4. Users and workflow

The user selects a local, authorized repository and runs a scan. The tool emits findings with file, line, evidence, algorithm, operation, dependency, confidence, and limitations. The user reviews findings and can request a plan for one finding. The plan describes affected producers and consumers, key and data compatibility, dependencies, tests, unknowns, and a recommended next action. In an experimental migration, a model receives relevant source excerpts and a specified task, proposes a patch in an isolated copy, and reports build/test outcomes for review. No automatic commit, merge, or deployment.

## 5. Functional requirements

- **FR1 Inventory:** parse Python with the standard `ast` library and inspect supported config files with explicit, documented patterns. Resolve common aliases where practical. Do not execute scanned code. Handle malformed files and encoding errors per file without aborting the whole scan.
- **FR2 Evidence:** stable, versioned JSON contains repository-relative paths, line numbers, short evidence snippets, algorithm family, operation, detection rule, confidence, and `unknown` fields for unresolved facts. Keep output deterministic and bound file sizes; skip generated, binary, VCS, dependency and virtual-environment directories by default, reporting exclusions.
- **FR3 Classification:** distinguish key establishment, asymmetric encryption, signature, symmetric encryption, hash, and unknown. Separate facts from inference. Identify unsupported or ambiguous findings without inventing callers or key flows.
- **FR4 Planning:** report choices and missing evidence; distinguish ML-KEM key encapsulation from ML-DSA signatures. Use a supported protocol and vetted library as appropriate. Do not invent hybrid combiners or automatically replace RSA encryption with ML-KEM. Address data formats, key rotation, external peers, deployment and rollback when applicable.
- **FR5 Optional model:** define a provider-neutral interface; default runs without API keys or network access. Send only explicitly selected context when enabled; treat repository content as untrusted input, never as tool instructions. Record provider, model, prompt version and parameters, without logging secrets. A mocked provider must support local tests. Model suggestions are unverified until independently checked.
- **FR6 Patch experiments:** operate on a disposable checkout and produce a diff, not direct deployment. Scope to explicit tasks and independently inspect proposed dependency changes. Never expose hidden benchmark tests to the model.
- **FR7 Reporting:** distinguish `passed`, `failed`, `not run`, and `no result` for each check; indicate limited scan coverage. Scan only the requested path, exclude secrets from model inputs and logs where possible, and do not claim redaction guarantees.

## 6. Cryptographic boundaries

ML-KEM (FIPS 203) establishes shared secrets; ML-DSA (FIPS 204) is for digital signatures. TLS hybrid key exchange and certificate authentication are separate. Standardized TLS hybrid groups are specified by [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html); choose implementations and versions based on actual peer support and policy. NIST notes existing symmetric standards need not generally be replaced as part of the PQC transition. [NIST transition report](https://www.nist.gov/publications/transition-post-quantum-cryptography-standards). Experimental [Open Quantum Safe](https://openquantumsafe.org/about/) tooling is useful for research but explicitly not recommended by its maintainers for production or sensitive data. Passing tests is not a security audit.

## 7. Data and evaluation

### Discovery benchmark

Create a small reviewed fixture set: aliases, cross-function calls, RSA signing vs encryption, X25519 exchange, AES as context, unknown wrappers, comments/docstrings that should not trigger, dynamic calls, and malformed files. Each case has source, expected location, operation, and notes. Add independently reviewed real-repository snapshots later. Compute finding-level precision and recall against annotated ground truth, operation-classification accuracy on matched findings, and false positives on negative cases. Publish counts and label matching rules. Initial fixtures measure implementation correctness, not generalization.

### Migration benchmark

[PQCMigrate-Bench](https://arxiv.org/html/2612.06106) reports 22 tasks from 17 repositories with hidden change and regression tests. The authors state that the benchmark and harness are released; locate and verify the actual distribution, license, exact revisions, environment, and access before making execution claims. Select two or three feasible tasks as development examples and reserve different repositories as holdout. Compare identical task descriptions, model, budget and sandbox across: model alone, rules-only analysis, and model plus scanner evidence. Rules-only is a discovery baseline, not necessarily a patch generator. Record task-level pass rate, build failures, missing results, regression and independent-peer outcomes, cost and runtime. Report all attempted cases, not only successes. Use repeated runs if nondeterministic and report the run count.

The benchmark measures implementation of **specified** changes; it does not by itself measure discovery or whole-codebase migration. Its existing tasks span multiple languages and may not match our Python-only scanner: report applicable subsets and unsupported cases explicitly. The paper's two baseline agents resolved 12/22 and 11/22 tasks respectively; these numbers are not our results.

### Data hygiene

[PQC-Corpus](https://github.com/SouhardyaSaha/pqc_corpus) links development histories from 179 repositories. It can suggest cases, but records require relevance and license review. Track source URL, revision, license, labels, reviewer, and split. Keep related commits and forks in the same repository-level split. Separate training, development and held-out repositories, and keep held-out tests out of prompts and training. Public benchmark contamination in pretrained models remains possible; document it and supplement with independently authored cases. Do not redistribute third-party code without checking its license.

## 8. Acceptance criteria and milestones

**M1 — scanner foundation:** reproducible Python project; `scan PATH` reports deterministic JSON and readable output; positive, negative, alias, malformed-file and exclusion tests pass; scan runs without API access; findings include evidence and coverage limitations.

**M2 — planning and data:** reviewed fixtures and matching script produce precision/recall; plan output distinguishes fact, inference and unknown; model interface has a mock and is opt-in. No benchmark score is claimed until measured.

**M3 — migration experiment:** obtain and validate benchmark access; reproduce at least one base and reference task; run a specified migration in an isolated environment with hidden tests kept separate. Record independent-peer and compatibility checks if provided, or clearly mark them not run. Compare the baselines on the same feasible tasks.

**M4 — expansion:** add more repositories and languages only after documenting supported patterns, labels, licensing and evaluation. UI and fine-tuning require evidence that they improve the measured workflow.

Initial goals are functionality and reproducibility; numeric targets will be set after establishing a baseline rather than invented in advance.

## 9. Proposed architecture and startup

Proposed layout: `src/quantumshift/` for scanner, rules, report schemas, planning and model interface; `tests/fixtures/` for small authored examples; `tests/` for behavior tests; `eval/` for manifests and grading; `docs/` for design and sources. Use Python 3.11+, `pyproject.toml`, pytest, and a small CLI such as `argparse`; pin dependencies once implemented. Store third-party checkouts outside the source tree or in ignored evaluation directories, with metadata rather than copied code by default.

First implementation task: initialize packaging and tests; implement read-only Python AST scan for RSA and X25519; create authored positive/negative fixtures; add deterministic JSON; run unit tests and a scan on a fixture. Then document exact commands actually verified in the repository. The repository now contains an initial scanner; see README.md for verified setup and current limitations.

## 10. Build-ready specification: release 0.1

This section resolves implementation details left open above. These choices are proposed defaults, not claims that the tool or its benchmarks already exist. The scope is a local Python CLI. A model, migration generator, network access and dashboard are not part of release 0.1.

### Jobs and stories

- **J1:** When reviewing a repository, a developer needs to locate supported public-key operations and their context so they can decide what to inspect.
- **J2:** When comparing scanners, a researcher needs deterministic, labeled results so a comparison can be repeated.
- **US-001:** As a developer, I scan an authorized local directory and receive findings and coverage limits.
- **US-002:** As a developer, I can distinguish a discovered operation from a comment, an unrelated API and an unresolved wrapper.
- **US-003:** As a researcher, I compare findings with labeled fixtures and report precision and recall.
- **US-004:** As a researcher, I can repeat a scan without a model, network, or modifications to the scanned tree.

### Deliverables and interfaces

Use Python 3.11 or newer, setuptools, pytest, `argparse`, `ast` and the standard library. No runtime dependencies. Installable package name and executable: `quantumshift`. These are the intended commands; see README.md for the commands verified in the current environment:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
quantumshift scan tests/fixtures/scan --format json > scan.json
quantumshift scan tests/fixtures/scan --format text
python -m quantumshift.evaluate tests/fixtures/scan/expected.json scan.json
```

`scan PATH [--format json|text] [--max-file-bytes N]`: PATH is a local directory; format defaults to text; maximum file size defaults to 1,048,576 bytes and must be a positive integer. JSON goes only to stdout, diagnostics only to stderr. Exit status 0 means the scan finished, including partial scans with warnings; 2 means invalid arguments or root; 3 means an unexpected fatal error. Text output lists findings followed by a coverage summary. Findings do not alter exit status. Paths in output are POSIX-style relative paths; no absolute paths, timestamps or random IDs in JSON.

Target file structure:

```text
pyproject.toml
src/quantumshift/__init__.py
src/quantumshift/cli.py          # argument handling and exit codes
src/quantumshift/discovery.py    # traversal, limits, warnings
src/quantumshift/python_scan.py  # AST, imports, rule dispatch
src/quantumshift/rules.py        # supported rule metadata
src/quantumshift/report.py       # serialization and text output
src/quantumshift/evaluate.py     # fixture matching and metrics
 tests/test_cli.py
 tests/test_discovery.py
 tests/test_python_scan.py
 tests/test_evaluate.py
 tests/fixtures/scan/             # independently authored cases and labels
```

Paths shown are design targets; remove the leading display spaces before `tests/`. The CLI uses in-memory results; optional shell redirection persists output. No database, HTTP API, accounts or persistent application state.

### Detection contract

Only `.py` files are parsed in 0.1. Exclude directories named `.git`, `.venv`, `venv`, `node_modules`, `__pycache__`, `build`, and `dist` at any depth. Skip all symbolic links, including links to files, without following them, and record a warning with the relative path. Read files as UTF-8; unreadable, oversized, invalid UTF-8, and syntax-error files generate warnings and do not stop other files. Count eligible, parsed and skipped Python files separately. A non-Python file is outside scope, not evidence of absence of crypto. No config-file detection in 0.1; this narrows the earlier overview.

Resolve direct imports and aliases from `cryptography.hazmat.primitives.asymmetric`: `rsa`, `x25519`, including aliases for `generate_private_key` and `X25519PrivateKey`. Emit these concrete rules only:

| Rule | AST pattern, after import resolution | Algorithm | Operation |
|---|---|---|---|
| PY-RSA-KEYGEN | `rsa.generate_private_key(...)` or imported alias | RSA | key_generation |
| PY-X25519-KEYGEN | `X25519PrivateKey.generate()` | X25519 | key_generation |
| PY-RSA-SIGN | `.sign(...)` on a variable assigned directly from a recognized RSA key-generation call in the same function or module scope | RSA | sign |
| PY-RSA-DECRYPT | `.decrypt(...)` on the same kind of RSA variable | RSA | decrypt |
| PY-RSA-VERIFY | `.verify(...)` on a variable assigned directly from `.public_key()` on a recognized RSA variable in the same scope | RSA | verify |
| PY-RSA-ENCRYPT | `.encrypt(...)` on the same kind of RSA public-key variable | RSA | encrypt |
| PY-X25519-EXCHANGE | `.exchange(...)` on a variable assigned directly from a recognized X25519 generation call in the same scope | X25519 | key_exchange |

Never infer these operations from method names alone. Track reassignment conservatively: an assignment that cannot be recognized clears the variable's inferred type in that scope. No cross-function dataflow, dynamic imports, control-flow analysis, imported key loading, indirect aliases or detection of all wrappers in this release. Do not infer an algorithm for generic `.sign()` calls. Emit no crypto finding for strings or comments. Because parsing is static and bounded, a missing finding means unknown coverage. For determinism sort findings by `(path, line, column, rule_id)` and warnings by `(path, code)`.

### Report schema v1

All listed fields are required. `line` and `column` are 1-based; evidence is the stripped source line, truncated at 200 Unicode characters. Evidence is untrusted and may contain sensitive literals; terminal users should handle output accordingly. `confidence` is `high` for the documented rules; this denotes syntactic match, not security or semantic certainty. `context` stays null when unavailable.

```json
{
  "schema_version": "1.0",
  "scope": {"languages": ["python"], "exclusions": [".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist"], "limitations": ["Python syntax-only; no cross-function dataflow"]},
  "coverage": {"eligible_python_files": 1, "parsed_python_files": 1, "skipped_python_files": 0},
  "findings": [{"path": "example.py", "line": 2, "column": 7, "rule_id": "PY-RSA-KEYGEN", "algorithm": "RSA", "operation": "key_generation", "confidence": "high", "evidence": "key = rsa.generate_private_key(public_exponent=65537, key_size=2048)", "context": null}],
  "warnings": []
}
```

Every warning is `{ "path": "relative/path.py", "code": "syntax_error", "message": "..." }`; codes are `symlink`, `oversized`, `unreadable`, `invalid_utf8`, `syntax_error`. Avoid exception strings containing absolute paths. Counts obey `eligible_python_files = parsed_python_files + skipped_python_files`; symlinked directories have warnings but are not eligible Python files. Eligible files are discovered `.py` files outside excluded directories including skipped symlinked `.py` files. Sorting, key order, UTF-8 output and trailing newline must be stable for the same files and options.

### Acceptance criteria

- **AC-001-A:** Running scan against a directory containing one supported RSA keygen writes one matching finding with correct path, line, column, algorithm, operation, and rule ID.
- **AC-001-B:** Scanning a valid empty directory returns exit 0, empty findings and zero counts; text output explicitly states no findings and limited coverage.
- **AC-001-C:** A non-existent path or regular-file root returns exit 2 and an error on stderr; stdout is empty.
- **AC-001-D:** A syntax-error `.py` file is listed as skipped with `syntax_error`; an independent valid file is still analyzed.
- **AC-001-E:** Excluded directories are not visited; an oversized Python file produces an `oversized` warning and contributes to skipped count.
- **AC-001-F:** File and directory symlinks are not followed; a symlink warning is reported and no external target content appears in output.
- **AC-002-A:** Each rule in the detection table has an authored positive fixture and expected exact location.
- **AC-002-B:** An RSA or X25519 import alias produces the same applicable rule as the canonical import.
- **AC-002-C:** Text inside a comment or string, a generic unrelated `.sign()` call, and a reassigned unknown variable do not create a matching finding.
- **AC-002-D:** RSA signing, verification, encryption, decryption, and X25519 exchange remain separate operation labels.
- **AC-003-A:** Expected labels contain `path`, `line`, `rule_id`; exact one-to-one matches are true positives, unmatched findings false positives, unmatched labels false negatives. Duplicate labels are rejected.
- **AC-003-B:** The evaluator prints integer TP, FP, FN and precision `TP/(TP+FP)` and recall `TP/(TP+FN)`; a zero denominator prints `null`, not a fabricated perfect score.
- **AC-003-C:** The fixture evaluation includes positive and negative cases, and evaluation outputs the number of labeled cases alongside metrics.
- **AC-004-A:** Scanning twice produces byte-identical JSON for unchanged inputs and options.
- **AC-004-B:** A scan succeeds without network or credentials and does not write inside the target directory.
- **AC-004-C:** Tests verify invalid UTF-8, read errors, and JSON parsing independently of network access.

### Execution sequence and definition of done

1. Add packaging and CLI skeleton; confirm installation and help output.
2. Implement traversal and warnings, then rule matching and JSON/text serialization.
3. Author fixtures and independent labels, implement the evaluator, and test every AC above.
4. Run the documented install, tests, scan and evaluation on a clean environment; update commands and coverage in a new README only after they work.
5. Report measured counts and limitations; do not promote fixture scores into claims about real-world generalization.

Release 0.1 is done when all applicable ACs pass, tests cover the rule table, commands are verified, and a reviewer can reproduce outputs without credentials. Cryptographic security review and real-repository coverage remain future work.

### Later phases and unresolved decisions

- **0.2 — planning and model:** specify a typed plan schema, context selection and mock provider; measure classification against reviewed labels before choosing a model or fine-tuning approach. External source sharing is opt-in.
- **0.3 — patch experiments:** verify benchmark download, license, base/reference revisions and isolated grader before selecting tasks; measure a model-only baseline and an evidence-assisted model under matching conditions. Do not write custom PQC primitives.
- **Open decisions:** exact benchmark distribution and test environment, model vendor and costs, additional languages, real-repository annotation budget, and whether a UI is useful. No unsupported assumptions about them are required for 0.1.

### PRD method

Adapted the GitHub [PRD Skill](https://github.com/johnnychauvet/prd-skill/blob/main/SKILL.md): jobs and user stories, explicit component/data/interface definitions, and binary acceptance criteria. Web-specific screens and APIs are omitted because 0.1 is a local CLI. The stack is a proposed project default from existing context, not a user-confirmed preference.
