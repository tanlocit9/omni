# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                       | status  | priority | depends_on      | owned_modules                                                                                               | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------- | ------- | -------- | --------------- | ----------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| P11-I1 | Correlation contract and structured logging | pending | high     | [P14-I4, P8-I5] | [libs/contracts, apps/core, libs/py-common, apps/analyzer, apps/ingestor, apps/query-service, docs]         | approval_required | true                    | null | null                 |
| P11-I2 | HTTP and Console correlation propagation    | pending | high     | [P11-I1]        | [apps/core, libs/py-common, apps/analyzer, apps/query-service, apps/omni-console, docs]                     | approval_required | true                    | null | null                 |
| P11-I3 | Durable job and outbox correlation          | pending | high     | [P11-I2]        | [apps/core, database, docs/contracts, docs/architecture/flows]                                              | approval_required | true                    | null | null                 |
| P11-I4 | Kafka correlation propagation               | pending | high     | [P11-I3]        | [apps/core, libs/py-common, apps/analyzer, apps/ingestor, configs, docs/contracts, docs/architecture/flows] | approval_required | true                    | null | null                 |
| P11-I5 | Fluent Bit and VictoriaLogs deployment      | pending | medium   | [P11-I4]        | [docker-compose, configs, docs/operations, docs/architecture]                                               | approval_required | true                    | null | null                 |
