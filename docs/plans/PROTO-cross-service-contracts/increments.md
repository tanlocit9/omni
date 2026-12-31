# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id       | title                                                              | status     | priority | depends_on          | owned_modules                                                        | execution_mode    | requires_owner_decision | pr                                       | last_verified_commit                     |
| -------- | ------------------------------------------------------------------ | ---------- | -------- | ------------------- | -------------------------------------------------------------------- | ----------------- | ----------------------- | ---------------------------------------- | ---------------------------------------- |
| PROTO-01 | Contracts project, Buf targets, and initial v1 schemas             | completed  | critical | [CORE-05]           | [contracts, apps/core, libs/py-common]                               | autonomous        | false                   | https://github.com/tanlocit9/omni/pull/9 | 8fc3e830944ca721d5d429dad9e4cdffb81a70e2 |
| PROTO-02 | Generated Java/Python adapters and golden fixtures                 | superseded | critical | [PROTO-01, CORE-07] | [contracts, apps/core, libs/py-common, apps/analyzer, apps/ingestor] | autonomous        | false                   | null                                     | null                                     |
| PROTO-03 | Pilot dual-read migration, producer switch, and observation window | superseded | high     | [PROTO-02]          | [apps/core, apps/analyzer, apps/ingestor, configs]                   | approval_required | true                    | null                                     | null                                     |
