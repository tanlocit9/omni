# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                     | status               | priority | depends_on     | owned_modules                                                                    | execution_mode | requires_owner_decision | pr   | last_verified_commit |
| ----- | --------------------------------------------------------- | -------------------- | -------- | -------------- | -------------------------------------------------------------------------------- | -------------- | ----------------------- | ---- | -------------------- |
| P9-I1 | Post-close intraday ingestion contracts and normalization | verification_pending | medium   | []             | [apps/core, apps/ingestor, libs/py-common, configs, docs]                        | autonomous     | false                   | null | null                 |
| P9-I2 | Intraday bars, reusable features, and manifests           | superseded           | medium   | [P9-I1]        | [apps/analyzer, libs/py-common]                                                  | autonomous     | false                   | null | null                 |
| P9-I3 | Sector aggregation and lineage publication                | superseded           | medium   | [P9-I2, P1-I3] | [apps/analyzer, libs/py-common]                                                  | autonomous     | false                   | null | null                 |
| P9-I4 | Intraday-confirmed daily signal                           | pending              | high     | [P9-I1, P8-I4] | [apps/analyzer, apps/core, docs]                                                 | autonomous     | false                   | null | null                 |
| P9-I5 | VCI health metrics and basic visibility                   | superseded           | critical | [P9-I1]        | [apps/ingestor, apps/core, apps/query-service, apps/omni-console, configs, docs] | autonomous     | false                   | null | null                 |
