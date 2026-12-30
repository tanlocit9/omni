# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                                         | status  | priority | depends_on       | owned_modules                                                                                                                      | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------------------------- | ------- | -------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| P12-I1 | Python worker offset safety and capacity baseline             | pending | high     | [P11-I5, P13-I1] | [libs/py-common, apps/analyzer, apps/ingestor, docs]                                                                               | approval_required | true                    | null | null                 |
| P12-I2 | Job write policy and bounded independent-output concurrency   | pending | high     | [P12-I1]         | [apps/core, apps/analyzer, apps/ingestor, libs/py-common, configs, docs/contracts, docs/architecture/flows]                        | approval_required | true                    | null | null                 |
| P12-I3 | Platform bulk child-status application and parent aggregation | pending | high     | [P12-I2]         | [apps/core, docs/architecture/flows, docs/contracts]                                                                               | approval_required | true                    | null | null                 |
| P12-I4 | Independent Python dataset-writer service and signal batching | pending | high     | [P12-I3]         | [apps/core, apps/analyzer, apps/dataset-writer, libs/py-common, configs, docs/contracts, docs/architecture/flows, docs/operations] | approval_required | true                    | null | null                 |
