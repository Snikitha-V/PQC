# Candidate patch review

These records identify candidate examples excluded after inspecting their file-level upstream diffs. They are tied to content-derived example IDs, source commits and paths. They are not approvals of the remaining examples, security assessments, license clearances or upstream code reviews. A migration commit may change files that are unrelated to the migration, including test-only code; review each extracted patch individually.

The six excluded records were inspected from the local Git objects. Four modify existing ML-KEM implementation details, one changes tests within a production file, and one fixes a comment. The remaining five training candidates have not yet been individually reviewed and must not be treated as approved migration training data.

Run `.venv/bin/python scripts/audit_patch_dataset.py artifacts/fullcontext-ready --reviews data/migration_review/train-exclusions.jsonl` as a training readiness gate. It fails on missing reviews, excluded examples, review provenance mismatches and integrity problems. Passing the gate does not establish benchmark quality, license clearance or cryptographic security. Do not promote an example to `approved_migration` without reviewing its source and documenting the evidence.
