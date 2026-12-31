# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id     | title                                       | status  | priority | depends_on         | owned_modules                                                                                               | execution_mode    | requires_owner_decision | pr   | last_verified_commit |
| ------ | ------------------------------------------- | ------- | -------- | ------------------ | ----------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------- | ---- | -------------------- |
| LOG-01 | Correlation contract and structured logging | pending | high     | [DAG-04, NOTIF-05] | [libs/contracts, apps/core, libs/py-common, apps/analyzer, apps/ingestor, apps/query-service, docs]         | approval_required | true                    | null | null                 |
| LOG-02 | HTTP and Console correlation propagation    | pending | high     | [LOG-01]           | [apps/core, libs/py-common, apps/analyzer, apps/query-service, apps/omni-console, docs]                     | approval_required | true                    | null | null                 |
| LOG-03 | Durable job and outbox correlation          | pending | high     | [LOG-02]           | [apps/core, database, docs/contracts, docs/architecture/flows]                                              | approval_required | true                    | null | null                 |
| LOG-04 | Kafka correlation propagation               | pending | high     | [LOG-03]           | [apps/core, libs/py-common, apps/analyzer, apps/ingestor, configs, docs/contracts, docs/architecture/flows] | approval_required | true                    | null | null                 |
| LOG-05 | Fluent Bit and VictoriaLogs deployment      | pending | medium   | [LOG-04]           | [docker-compose, configs, docs/operations, docs/architecture]                                               | approval_required | true                    | null | null                 |
