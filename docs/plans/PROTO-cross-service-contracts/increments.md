# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                              | status     | priority | depends_on     | owned_modules                                                        | execution_mode    | requires_owner_decision | pr                                       | last_verified_commit                     |
| ----- | ------------------------------------------------------------------ | ---------- | -------- | -------------- | -------------------------------------------------------------------- | ----------------- | ----------------------- | ---------------------------------------- | ---------------------------------------- |
| P2-I1 | Contracts project, Buf targets, and initial v1 schemas             | completed  | critical | [P1-I2]        | [contracts, apps/core, libs/py-common]                               | autonomous        | false                   | https://github.com/tanlocit9/omni/pull/9 | 8fc3e830944ca721d5d429dad9e4cdffb81a70e2 |
| P2-I2 | Generated Java/Python adapters and golden fixtures                 | superseded | critical | [P2-I1, P1-I4] | [contracts, apps/core, libs/py-common, apps/analyzer, apps/ingestor] | autonomous        | false                   | null                                     | null                                     |
| P2-I3 | Pilot dual-read migration, producer switch, and observation window | superseded | high     | [P2-I2]        | [apps/core, apps/analyzer, apps/ingestor, configs]                   | approval_required | true                    | null                                     | null                                     |
