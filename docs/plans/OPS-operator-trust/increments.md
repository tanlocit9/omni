# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                                              | status  | priority | depends_on      | owned_modules                                                                                      | execution_mode | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------------------------------ | ------- | -------- | --------------- | -------------------------------------------------------------------------------------------------- | -------------- | ----------------------- | ---- | -------------------- |
| P13-I1 | Truthful execution stage model and baseline instrumentation        | pending | critical | [P14-I4, P7-I3] | [apps/core, apps/analyzer, apps/ingestor, libs/py-common, libs/contracts, database, configs, docs] | autonomous     | false                   | null | null                 |
| P13-I2 | Job Operations dashboard, daily throughput, lag, and stall signals | pending | critical | [P13-I1]        | [apps/core, apps/omni-console, database, configs, docs]                                            | autonomous     | false                   | null | null                 |
| P13-I3 | Manual EOD Parquet Data Health scan                                | pending | high     | [P3-I4, P7-I2]  | [apps/query-service, apps/omni-console, configs, docs]                                             | autonomous     | true                    | null | null                 |
| P13-I4 | Operator-first fixed dashboard shell                               | pending | high     | [P13-I2]        | [apps/omni-console, apps/core, apps/query-service, docs]                                           | autonomous     | false                   | null | null                 |
