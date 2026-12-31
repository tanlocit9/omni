# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id      | title                                                       | status     | priority | depends_on          | owned_modules                                                                       | execution_mode | requires_owner_decision | pr                                        | last_verified_commit                     |
| ------- | ----------------------------------------------------------- | ---------- | -------- | ------------------- | ----------------------------------------------------------------------------------- | -------------- | ----------------------- | ----------------------------------------- | ---------------------------------------- |
| DATA-01 | Manifest models, identity rules, and py_common abstractions | superseded | critical | [CORE-05]           | [libs/py-common, configs, docs/contracts]                                           | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/12 | fd23482d2bb764b145ad2a199d45553c85ea39e8 |
| DATA-02 | First Ingestor READY manifest and failure safety            | superseded | critical | [DATA-01, PROTO-02] | [apps/ingestor, libs/py-common, configs]                                            | autonomous     | false                   | null                                      | null                                     |
| DATA-03 | Java read-only manifest client and first Analyzer migration | superseded | high     | [DATA-02, CORE-06]  | [apps/core, apps/analyzer, libs/py-common]                                          | autonomous     | false                   | null                                      | null                                     |
| DATA-04 | Normalize Parquet date contracts and safe versioned rewrite | completed  | critical | [CORE-05]           | [libs/py-common, apps/ingestor, apps/analyzer, apps/query-service]                  | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/16 | ab2cc3cb0044c87d2b61a6736652c6fd4cfb2124 |
| DATA-05 | Automatic EOD metadata reconciliation                       | superseded | high     | [DATA-01, QUERY-06] | [apps/core, apps/analyzer, libs/py-common, docs/contracts, docs/architecture/flows] | autonomous     | false                   | https://github.com/tanlocit9/omni/pull/16 | ad90a491022d6cdd0265850e549db01562e66696 |
