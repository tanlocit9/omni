# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                         | status               | priority | depends_on     | owned_modules                                                                                                          | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ----- | ------------------------------------------------------------- | -------------------- | -------- | -------------- | ---------------------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| P5-I1 | Image hardening and configuration contracts                   | superseded           | high     | [P1-I2]        | [docker-compose, apps/core, apps/analyzer, apps/ingestor]                                                              | autonomous        | false                   | null | null                 |
| P5-I2 | Compose profiles and centralized object storage compatibility | superseded           | high     | [P4-I2, P5-I1] | [docker-compose, configs, libs/py-common]                                                                              | approval_required | true                    | null | null                 |
| P5-I3 | Backup/restore rehearsal and immutable image publication      | superseded           | medium   | [P5-I2]        | [docker-compose, .github, docs]                                                                                        | manual            | true                    | null | null                 |
| P5-I4 | Track B single-host Docker stack                              | verification_pending | high     | []             | [docker-compose, apps/core, apps/analyzer, apps/ingestor, apps/query-service, apps/omni-console, configs/docker, docs] | manual            | false                   | null | null                 |
