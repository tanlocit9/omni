# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                  | status     | priority | depends_on            | owned_modules                                                  | execution_mode | requires_owner_decision | pr                                        | last_verified_commit                     |
| ----- | ------------------------------------------------------ | ---------- | -------- | --------------------- | -------------------------------------------------------------- | -------------- | ----------------------- | ----------------------------------------- | ---------------------------------------- |
| P4-I1 | Dependency policies and shadow guard                   | completed  | critical | [P1-I2]               | [apps/core, configs, docs/contracts]                           | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/14 | 0d09cbe14719f83d2536573575795171eca6a168 |
| P4-I2 | Scheduler enforcement for the first analytical job     | completed  | critical | [P4-I1]               | [apps/core, apps/analyzer, configs]                            | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/14 | 0d09cbe14719f83d2536573575795171eca6a168 |
| P4-I3 | Dependency-aware outbox dispatch and terminal blocking | superseded | critical | [P1-I4, P4-I2, P7-I2] | [apps/core, database, docs/architecture/flows, docs/contracts] | autonomous     | false                   | null                                      | null                                     |
