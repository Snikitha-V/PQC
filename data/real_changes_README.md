# Weakly supervised real-change experiment

`../scripts/mine_real_changes.py` extracts before/after snippets from keyword-selected developer commits in three separately assigned source repositories. This is not a reviewed dataset of completed migrations: examples include test, refactoring and PQC implementation changes, many fragments are incomplete, and the input provides the developer's commit subject. The task is local code-hunk completion, not full-stack migration planning or security verification.

The train/validation/test repositories are RustCrypto/KEMs (`ml-kem` Rust files, Apache-2.0 OR MIT), golang/crypto (SSH Go files, BSD-3-Clause), and hierynomus/sshj (Java source, Apache-2.0). Verify the pinned checkouts and licenses before reuse. The source corpora and generated snippets stay outside the repository; provenance manifests are created alongside them. Repository splitting does not rule out similar cross-project code, shared ancestry, or exposure during model pretraining. A further expert-reviewed test is required.

Example (with separate checked-out repositories):

```sh
python scripts/mine_real_changes.py --train-repo /path/KEMs --valid-repo /path/crypto --test-repo /path/sshj --output /tmp/pqc-real-data --max-commits 40
```

The script never executes target code. Manifests give repo, source revision, commit, path, license and review status. No snippets are downloaded or redistributed by the script; it reads the supplied Git repositories, which may fetch missing objects if a partial clone is used. Store derived code under the applicable source license and do not redistribute blindly.
