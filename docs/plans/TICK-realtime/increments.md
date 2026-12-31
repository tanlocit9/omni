# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                                           | status               | priority | depends_on       | owned_modules                                                       | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | --------------------------------------------------------------- | -------------------- | -------- | ---------------- | ------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| P10-I0 | VCI realtime capability discovery and evidence                  | blocked              | critical | []               | [docs/plans, docs/contracts, docs/architecture/flows]               | approval_required | true                    | null | null                 |
| P10-I1 | Strict MarketTick contract, identity, replay, and logical paths | verification_pending | critical | []               | [libs/py-common, configs, docs/contracts, docs/architecture/flows]  | approval_required | true                    | null | null                 |
| P10-I2 | Provider-independent archive, rebuild, bars, and reconciliation | verification_pending | critical | [P10-I1]         | [libs/py-common, configs, docs/contracts, docs/architecture/flows]  | approval_required | true                    | null | null                 |
| P10-I3 | VCI live collector control, archive, and operational runtime    | blocked              | critical | [P10-I0, P10-I2] | [apps/core, apps/ingestor, libs/py-common, configs, database, docs] | approval_required | true                    | null | null                 |
