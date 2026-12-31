# Plan catalog

Reserve each key here before allocating increment IDs. See the [roadmap](../ROADMAP.md), [backlog](../BACKLOG.md) and [generated registry](registry.md). Lifecycle describes the plan boundary. Individual registered statuses live in the owning plan’s `increments.md`.

Use the catalog key for the plan and `KEY-NN` for each increment. See the [historical lookup](../archive/reviews/plan-key-migration.md) to locate earlier evidence.

| key   | plan                                                                                                                     | owner                                     | lifecycle         |
| ----- | ------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------- | ----------------- |
| API   | [Shared API Contract and Unified OpenAPI](API-shared-openapi/README.md)                                                  | Shared contracts                          | deferred          |
| BFL   | [Reusable Date-Range Job Backfill](BFL-backfill-ux/README.md)                                                            | Platform and Console                      | on hold           |
| CORE  | [Backend/Core Stabilization Implementation Plan](CORE-backend-stabilization/README.md)                                   | Platform                                  | established       |
| CORR  | [Cross-Service Observability Correlation Implementation Plan](../archive/plans/CORR-observability-correlation/README.md) | Historical                                | archived          |
| CTK   | [ContractKit Adoption for Omni](CTK-contractkit/README.md)                                                               | Shared contracts                          | deferred          |
| DAG   | [Static Graph & DispatchPlanner](DAG-dispatch-and-listings/README.md)                                                    | Platform                                  | active            |
| DASH  | [Dataset-Component Market Dashboard Implementation Plan](../archive/plans/DASH-market-dashboard/README.md)               | Historical                                | archived          |
| DATA  | [Dataset Metadata Manifest Implementation Plan](DATA-dataset-readiness/README.md)                                        | Shared data                               | established       |
| DEP   | [Portable Docker Deployment Implementation Plan](DEP-portable-deployment/README.md)                                      | Operations                                | active            |
| GPR   | [Job Dependency Guard Implementation Progress](../archive/plans/GPR-dependency-guard-progress/README.md)                 | Historical                                | archived          |
| GUARD | [Job Dependency Guard Implementation Plan](GUARD-job-dependencies/README.md)                                             | Platform                                  | established       |
| IND   | [Indicators Correctness, Scale and Query](IND-indicators/README.md)                                                      | Analyzer and Query Service                | active            |
| INTRA | [Intraday End-of-Day Sync — INTRA-01](INTRA-intraday/README.md)                                                          | Ingestor and Analyzer                     | deferred          |
| LOG   | [MVP Polyglot Correlation and Sync Failure Logging](LOG-polyglot-logging/README.md)                                      | Operations                                | deferred          |
| META  | [Global Dataset Metadata Refactor](../archive/plans/META-global-dataset-metadata/README.md)                              | Historical                                | archived          |
| MSI   | [Market Structure and Entry Intelligence](MSI-market-structure/README.md)                                                | Analyzer with Platform, Query and Console | unscheduled pilot |
| NEXT  | [Omni — Next Phase Implementation Plan](../archive/plans/NEXT-next-phase/README.md)                                      | Historical                                | archived          |
| NOTIF | [Telegram Multi-Channel Notification Implementation Plan](NOTIF-notifications/README.md)                                 | Platform                                  | active            |
| OBX   | [Dependency-Aware Outbox Dispatch](../archive/plans/OBX-dependency-outbox/README.md)                                     | Historical                                | archived          |
| OPS   | [Operator Trust Console](OPS-operator-trust/README.md)                                                                   | Platform and Console                      | active            |
| PHASE | [Consolidated Numbered Implementation Phases](../archive/plans/PHASE-numbered-roadmap/README.md)                         | Historical                                | archived          |
| POLY  | [Polycheck Adoption for Omni](POLY-polycheck/README.md)                                                                  | Developer tooling                         | deferred          |
| PROTO | [Cross-Service Proto3 Contracts Implementation Plan](PROTO-cross-service-contracts/README.md)                            | Shared contracts                          | established       |
| QUERY | [Omni Metadata, Dataset Explorer, Parquet Viewer, and Dashboard Execution Plan](QUERY-console-and-query/README.md)       | Query Service and Console                 | established       |
| TICK  | [Realtime Per-Tick Market Data Implementation Plan](TICK-realtime/README.md)                                             | Ingestor and Platform                     | deferred          |
| VIEW  | [Internal Tools / Parquet Viewer Plan — Compatibility Pointer](../archive/plans/VIEW-parquet-viewer/README.md)           | Historical                                | archived          |
| WRK   | [Single-Instance Concurrent Workers and Writer Batching](WRK-worker-throughput/README.md)                                | Platform and Python workers               | deferred          |
