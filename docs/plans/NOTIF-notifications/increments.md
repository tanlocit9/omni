# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id       | title                                                             | status               | priority | depends_on           | owned_modules                                                     | execution_mode | requires_owner_decision | pr   | last_verified_commit |
| -------- | ----------------------------------------------------------------- | -------------------- | -------- | -------------------- | ----------------------------------------------------------------- | -------------- | ----------------------- | ---- | -------------------- |
| NOTIF-01 | Operational and generic Telegram notification formats             | verification_pending | critical | [CORE-07]            | [apps/core, configs, docs/plans]                                  | autonomous     | false                   | null | null                 |
| NOTIF-02 | Immediate and digest signal notification formats                  | verification_pending | critical | [NOTIF-01]           | [apps/core, configs, docs/plans]                                  | autonomous     | false                   | null | null                 |
| NOTIF-03 | Telegram delivery safety, retries, idempotency, and rollout       | superseded           | critical | [NOTIF-01, NOTIF-02] | [apps/core, configs, docs/architecture/flows]                     | autonomous     | false                   | null | null                 |
| NOTIF-04 | Equal-vote confirmed trend, symbol query, and notification choice | pending              | critical | [NOTIF-02]           | [apps/analyzer, apps/core, apps/query-service, apps/omni-console] | autonomous     | false                   | null | null                 |
| NOTIF-05 | Notification Outbox and Durable Delivery                          | verification_pending | critical | [NOTIF-01, NOTIF-02] | [apps/core, configs, database, docs]                              | autonomous     | false                   | null | null                 |
