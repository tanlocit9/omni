# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id      | title                                                           | status               | priority | depends_on         | owned_modules                                                       | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------- | --------------------------------------------------------------- | -------------------- | -------- | ------------------ | ------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| TICK-01 | VCI realtime capability discovery and evidence                  | blocked              | critical | []                 | [docs/plans, docs/contracts, docs/architecture/flows]               | approval_required | true                    | null | null                 |
| TICK-02 | Strict MarketTick contract, identity, replay, and logical paths | verification_pending | critical | []                 | [libs/py-common, configs, docs/contracts, docs/architecture/flows]  | approval_required | true                    | null | null                 |
| TICK-03 | Provider-independent archive, rebuild, bars, and reconciliation | verification_pending | critical | [TICK-02]          | [libs/py-common, configs, docs/contracts, docs/architecture/flows]  | approval_required | true                    | null | null                 |
| TICK-04 | VCI live collector control, archive, and operational runtime    | blocked              | critical | [TICK-01, TICK-03] | [apps/core, apps/ingestor, libs/py-common, configs, database, docs] | approval_required | true                    | null | null                 |
