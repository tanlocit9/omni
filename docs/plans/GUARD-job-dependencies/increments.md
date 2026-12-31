# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id       | title                                                  | status     | priority | depends_on                    | owned_modules                                                  | execution_mode | requires_owner_decision | pr                                        | last_verified_commit                     |
| -------- | ------------------------------------------------------ | ---------- | -------- | ----------------------------- | -------------------------------------------------------------- | -------------- | ----------------------- | ----------------------------------------- | ---------------------------------------- |
| GUARD-01 | Dependency policies and shadow guard                   | completed  | critical | [CORE-05]                     | [apps/core, configs, docs/contracts]                           | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/14 | 0d09cbe14719f83d2536573575795171eca6a168 |
| GUARD-02 | Scheduler enforcement for the first analytical job     | completed  | critical | [GUARD-01]                    | [apps/core, apps/analyzer, configs]                            | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/14 | 0d09cbe14719f83d2536573575795171eca6a168 |
| GUARD-03 | Dependency-aware outbox dispatch and terminal blocking | superseded | critical | [CORE-07, GUARD-02, QUERY-06] | [apps/core, database, docs/architecture/flows, docs/contracts] | autonomous     | false                   | null                                      | null                                     |
