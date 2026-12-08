# Fine-tuning RCA

Date: 2026-12-08. Scope: the Qwen2.5-Coder-1.5B LoRA run and its 31-case SSHJ development-set evaluation described in [the experiment report](../evaluations/qwen-coder-reviewed.md). This diagnoses evidence available now; it does not establish one experimentally proven root cause.

## Findings, ordered by evidence and impact

### 1. Training objective does not match the product

**Confirmed.** Training examples ask for added lines from a code diff, given a commit subject, path, and removed lines (`scripts/mine_real_changes.py`). The product planner instead requests JSON review suggestions using a finding and optional source context (`src/quantumshift/planning.py`, `scripts/mlx_plan_adapter.py`). This training does not directly teach the planner's requested input/output behavior or an end-to-end migration. Most examples modify an existing ML-KEM implementation, rather than showing migration of an application. Upstream PR approval does not validate the extracted fragments as complete training tasks.

### 2. Too little diverse and coherent training context

**Confirmed.** The approved subset has 46 hunks, from six commits in one Rust repository; 31 of the hunks are from one PR. Median input and output fragment lengths are two lines. The extraction uses zero-context diffs and keeps removed versus added lines; surrounding function definitions, imports, unchanged lines, callers and tests are absent. The result is often ambiguous without the missing context. Validation uses Go and test uses Java, so task, project and language all shift at once. These observations make poor transfer plausible, but the data do not isolate which factor has the largest causal effect.

### 3. Generated output is much longer than the expected answer

**Confirmed as an output pattern; cause not yet confirmed.** In the 31-case Qwen Coder comparison, the tuned outputs had a median of 256 re-tokenized output tokens; all 31 had at least 250, near the 256-token cap. The reference fragments had a median of 27 tokens. Base-model outputs had median 164 tokens, with 13 of 31 at least 250. The evaluation did not save generation stop reasons, so it cannot prove every answer was truncated or why the model failed to stop. The adapter's tendency to continue is consistent with poor completion calibration or insufficient task training, but either requires an ablation.

### 4. Our metric cannot establish migration correctness

**Confirmed.** Both base and adapter scored 0/31 exact matches. The base wrapped all 31 responses in code fences; removing a complete outer code fence still gave 0/31 in this diagnostic. The tuned outputs had no fences. Exact matching can reject valid alternatives, but no generated output was compiled, checked for semantic equivalence, or tested against a protocol peer. The 31 hunks come from four commits in one repository, and the set was inspected in earlier experiments. It is a development set, not a clean independent benchmark. The current result is failure to match reference fragments, not a measured security or migration success rate.

### 5. Loss and hyperparameters do not demonstrate improvement

**Confirmed limitation.** The run used one seed, 100 steps, batch size one, four LoRA layers, a 4-bit base and a tiny dataset. It reported validation loss on five sampled batches, not a complete independent task evaluation. It is not legitimate to infer downstream quality from the loss, or to compare it directly with losses that used a different mask or sampling. We have not tested whether rank, layer count, learning rate, step count or a larger base would fix the observed problems. The token audit found no examples with their completions completely truncated at the 1024-token training limit, so that specific failure is not supported by current evidence.

## Proposed sequence to establish causality

1. Define one objective: migration planning with structured JSON, or code patch generation. Build examples matching the chosen interface; do not mix the two outputs.
2. Replace isolated hunks with repository-level or complete-function tasks: pinned pre-change source, issue/specification, allowed context and reviewed post-change tests. Keep files and test code disjoint, license-aware and separated by repository and related forks.
3. Establish a frozen development set and a fresh, untouched test set with task-level functional, regression and independent-peer checks in an isolated environment. Treat missing, failed and unrun tests separately. Confirm exact-match and code-fence handling independently of functional results.
4. Save token count, model stop reason, output validity, and whether a generation reaches the cap. Compare base against the same model's LoRA adapters at fixed decoding settings; separately vary masking, training-data scope and training steps, keeping all else constant.
5. Report all attempts, per-repository results and human security-review status. Require reproducible improvement on the fresh held-out tasks before claiming the fine-tune helps.

Until this evidence exists, the model remains an experimental assistant and its output must not be used as a migration or security verdict.
