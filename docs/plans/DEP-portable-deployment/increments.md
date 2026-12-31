# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                                         | status               | priority | depends_on         | owned_modules                                                                                                          | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------------------------- | -------------------- | -------- | ------------------ | ---------------------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| DEP-01 | Image hardening and configuration contracts                   | superseded           | high     | [CORE-05]          | [docker-compose, apps/core, apps/analyzer, apps/ingestor]                                                              | autonomous        | false                   | null | null                 |
| DEP-02 | Compose profiles and centralized object storage compatibility | superseded           | high     | [GUARD-02, DEP-01] | [docker-compose, configs, libs/py-common]                                                                              | approval_required | true                    | null | null                 |
| DEP-03 | Backup/restore rehearsal and immutable image publication      | superseded           | medium   | [DEP-02]           | [docker-compose, .github, docs]                                                                                        | manual            | true                    | null | null                 |
| DEP-04 | Track B single-host Docker stack                              | verification_pending | high     | []                 | [docker-compose, apps/core, apps/analyzer, apps/ingestor, apps/query-service, apps/omni-console, configs/docker, docs] | manual            | false                   | null | null                 |
