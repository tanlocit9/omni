# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                                              | status  | priority | depends_on          | owned_modules                                                                                      | execution_mode | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------------------------------ | ------- | -------- | ------------------- | -------------------------------------------------------------------------------------------------- | -------------- | ----------------------- | ---- | -------------------- |
| OPS-01 | Truthful execution stage model and baseline instrumentation        | pending | critical | [DAG-04, QUERY-07]  | [apps/core, apps/analyzer, apps/ingestor, libs/py-common, libs/contracts, database, configs, docs] | autonomous     | false                   | null | null                 |
| OPS-02 | Job Operations dashboard, daily throughput, lag, and stall signals | pending | critical | [OPS-01]            | [apps/core, apps/omni-console, database, configs, docs]                                            | autonomous     | false                   | null | null                 |
| OPS-03 | Manual EOD Parquet Data Health scan                                | pending | high     | [DATA-04, QUERY-06] | [apps/query-service, apps/omni-console, configs, docs]                                             | autonomous     | true                    | null | null                 |
| OPS-04 | Operator-first fixed dashboard shell                               | pending | high     | [OPS-02]            | [apps/omni-console, apps/core, apps/query-service, docs]                                           | autonomous     | false                   | null | null                 |
