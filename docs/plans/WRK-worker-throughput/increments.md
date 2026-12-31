# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                                         | status  | priority | depends_on       | owned_modules                                                                                                                      | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------------------------- | ------- | -------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| WRK-01 | Python worker offset safety and capacity baseline             | pending | high     | [LOG-05, OPS-01] | [libs/py-common, apps/analyzer, apps/ingestor, docs]                                                                               | approval_required | true                    | null | null                 |
| WRK-02 | Job write policy and bounded independent-output concurrency   | pending | high     | [WRK-01]         | [apps/core, apps/analyzer, apps/ingestor, libs/py-common, configs, docs/contracts, docs/architecture/flows]                        | approval_required | true                    | null | null                 |
| WRK-03 | Platform bulk child-status application and parent aggregation | pending | high     | [WRK-02]         | [apps/core, docs/architecture/flows, docs/contracts]                                                                               | approval_required | true                    | null | null                 |
| WRK-04 | Independent Python dataset-writer service and signal batching | pending | high     | [WRK-03]         | [apps/core, apps/analyzer, apps/dataset-writer, libs/py-common, configs, docs/contracts, docs/architecture/flows, docs/operations] | approval_required | true                    | null | null                 |
