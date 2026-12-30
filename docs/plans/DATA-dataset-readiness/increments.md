# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                       | status     | priority | depends_on     | owned_modules                                                                       | execution_mode | requires_owner_decision | pr                                        | last_verified_commit                     |
| ----- | ----------------------------------------------------------- | ---------- | -------- | -------------- | ----------------------------------------------------------------------------------- | -------------- | ----------------------- | ----------------------------------------- | ---------------------------------------- |
| P3-I1 | Manifest models, identity rules, and py_common abstractions | superseded | critical | [P1-I2]        | [libs/py-common, configs, docs/contracts]                                           | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/12 | fd23482d2bb764b145ad2a199d45553c85ea39e8 |
| P3-I2 | First Ingestor READY manifest and failure safety            | superseded | critical | [P3-I1, P2-I2] | [apps/ingestor, libs/py-common, configs]                                            | autonomous     | false                   | null                                      | null                                     |
| P3-I3 | Java read-only manifest client and first Analyzer migration | superseded | high     | [P3-I2, P1-I3] | [apps/core, apps/analyzer, libs/py-common]                                          | autonomous     | false                   | null                                      | null                                     |
| P3-I4 | Normalize Parquet date contracts and safe versioned rewrite | completed  | critical | [P1-I2]        | [libs/py-common, apps/ingestor, apps/analyzer, apps/query-service]                  | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/16 | ab2cc3cb0044c87d2b61a6736652c6fd4cfb2124 |
| P3-I5 | Automatic EOD metadata reconciliation                       | superseded | high     | [P3-I1, P7-I2] | [apps/core, apps/analyzer, libs/py-common, docs/contracts, docs/architecture/flows] | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/16 | ad90a491022d6cdd0265850e549db01562e66696 |
