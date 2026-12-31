# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                      | status               | priority | depends_on | owned_modules                   | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------ | -------------------- | -------- | ---------- | ------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| IND-01 | Indicators replay parity and baseline      | in_progress          | high     | []         | [apps/analyzer, apps/core]      | approval_required | true                    | null | null                 |
| IND-02 | Indicators same-symbol backfill efficiency | pending              | high     | [IND-01]   | [apps/analyzer, libs/py-common] | approval_required | true                    | null | null                 |
| IND-03 | Version-aware Query Service cache          | verification_pending | high     | []         | [apps/query-service]            | approval_required | true                    | null | null                 |
