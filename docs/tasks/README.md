# Development tasks

Tasks are ordered by dependencies. Status describes repository state, not production readiness.

| ID | Task | Status | Depends on |
|---|---|---|---|
| 01 | [Project and CLI](01-project-cli.md) | Complete (0.1) | — |
| 02 | [Traversal and reporting](02-traversal-reporting.md) | Complete (0.1) | 01 |
| 03 | [Python detection rules](03-python-rules.md) | Complete (0.1) | 02 |
| 04 | [Fixture evaluation](04-fixture-evaluation.md) | Complete (0.1) | 03 |
| 05 | [Migration planning and model](05-planning-model.md) | Prototype and smoke evaluation; quality work pending | 04 |
| 06 | [Real-world benchmark](06-benchmark.md) | Planned | 04 |
| 07 | [Patch experiments](07-patch-experiments.md) | Planned | 05, 06 |
| 08 | [Expansion and user interface](08-expansion.md) | Planned | 07 |

See [workflows](../flows/README.md) and the exact 0.1 contract in [PRD](../../PRD.md#10-build-ready-specification-release-01).
