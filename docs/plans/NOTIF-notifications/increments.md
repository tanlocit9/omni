# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                             | status               | priority | depends_on     | owned_modules                                                     | execution_mode | requires_owner_decision | pr   | last_verified_commit |
| ----- | ----------------------------------------------------------------- | -------------------- | -------- | -------------- | ----------------------------------------------------------------- | -------------- | ----------------------- | ---- | -------------------- |
| P8-I1 | Operational and generic Telegram notification formats             | verification_pending | critical | [P1-I4]        | [apps/core, configs, docs/plans]                                  | autonomous     | false                   | null | null                 |
| P8-I2 | Immediate and digest signal notification formats                  | verification_pending | critical | [P8-I1]        | [apps/core, configs, docs/plans]                                  | autonomous     | false                   | null | null                 |
| P8-I3 | Telegram delivery safety, retries, idempotency, and rollout       | superseded           | critical | [P8-I1, P8-I2] | [apps/core, configs, docs/architecture/flows]                     | autonomous     | false                   | null | null                 |
| P8-I4 | Equal-vote confirmed trend, symbol query, and notification choice | pending              | critical | [P8-I2]        | [apps/analyzer, apps/core, apps/query-service, apps/omni-console] | autonomous     | false                   | null | null                 |
| P8-I5 | Notification Outbox and Durable Delivery                          | verification_pending | critical | [P8-I1, P8-I2] | [apps/core, configs, database, docs]                              | autonomous     | false                   | null | null                 |
