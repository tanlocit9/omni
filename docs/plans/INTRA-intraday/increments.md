# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id       | title                                                     | status               | priority | depends_on           | owned_modules                                                                    | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| -------- | --------------------------------------------------------- | -------------------- | -------- | -------------------- | -------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| INTRA-01 | Post-close intraday ingestion contracts and normalization | verification_pending | medium   | []                   | [apps/core, apps/ingestor, libs/py-common, configs, docs]                        | approval_required | true                    | null | null                 |
| INTRA-02 | Intraday bars, reusable features, and manifests           | superseded           | medium   | [INTRA-01]           | [apps/analyzer, libs/py-common]                                                  | autonomous        | false                   | null | null                 |
| INTRA-03 | Sector aggregation and lineage publication                | superseded           | medium   | [INTRA-02, CORE-06]  | [apps/analyzer, libs/py-common]                                                  | autonomous        | false                   | null | null                 |
| INTRA-04 | Intraday-confirmed daily signal                           | pending              | high     | [INTRA-01, NOTIF-04] | [apps/analyzer, apps/core, docs]                                                 | approval_required | true                    | null | null                 |
| INTRA-05 | VCI health metrics and basic visibility                   | superseded           | critical | [INTRA-01]           | [apps/ingestor, apps/core, apps/query-service, apps/omni-console, configs, docs] | autonomous        | false                   | null | null                 |
