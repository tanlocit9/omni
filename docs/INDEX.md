# Numbered Documentation Registry

Numbered plan paths remain stable when a plan is classified as historical.
See the [delivery identifier convention](governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans)
for checkpoint and increment IDs.

December 11 draft: [Plan 031](plans/031-market-waves-and-technical-setups.md) proposes structure-first entry research,
with optional wave context. Earlier wave-first descriptions are historical proposal
context, not the amended order. No scheduling or runtime change; owner review pending.

P14-I10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](reference/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

Session-based I10 operations (November 18): [TD-020](technical-debt/020-session-runtime-operations.md)
defers continuous rollout/recovery qualification and 12-hour reconciliation
activation. Affected-scope proof/byte and write-safety checks remain mandatory.
The 56-partition checklist predates the [November 20 physical baseline verification](reference/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance).

Current I10 authority: [020 - PostgreSQL-only readiness and JPA schema](reference/020-i10-postgres-only-cutover.md).

Current I10 review: [019 — review and acceptance gates](reference/019-i10-review-20261111.md).
Includes the frozen-attempt correction, local verification and retained preflight.

Current I10 replay amendment: [terminal completion audit in V26](reference/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11).
Local verification remains separate from retained rollout and increment completion.

Owner-deferred observation scope: [TD-018 execution watchdog](technical-debt/018-execution-watchdog-observation.md).
Automatic expiry is disabled; this changes the current I10 acceptance scope without closing I10.

Current protocol change: [unified worker completion](reference/018-i10-worker-completion.md),
owner-approved November 10; I10 remains in_progress.

Current physical-safety work: [I10 versioned storage](reference/017-i10-versioned-storage.md).
Owner-approved protocol; local verification in progress, no retained activation.

Current delivery boundary (2026-11-07): [I10 checkpoint series and unresolved
runtime blockers](reference/011-i10-delivery-checkpoints.md). No acceptance,
deployment or runtime recovery is inferred from the commits; I10 is in_progress.

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. The I10 migration sequence and the private work lookup
are documented in the [current identity handoff](reference/007-p14-i10-work-identity.md). I10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

I10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](reference/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and P12 remain deferred.

Current local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
I10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or P12 writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

[P14 review / v2 SQL and Console dashboard](../database/diagnostics/p14/v2/README.md)
are source artifacts outside the numbered docs registry; I8/I9 local acceptance is recorded above;
I10 implementation remains open. See the linked review for source findings and limits.

The [increment registry](plans/roadmap/implementation-increments.md) owns P14 delivery status.
See [I10 scope and acceptance](plans/030-static-graph-dispatch-planner.md#p14-i10--output-metadata-registration-and-execution-watchdog).

Historical October 30 source handoff: I8 and I9 were
`verification_pending`. Opt-in shared atomic JobRuns and reversible preset
consolidation are documented in the
[full handoff](plans/030-static-graph-dispatch-planner.md#i9-full-source-delivery-and-review-handoff--2026-10-30).
No new executed verification or default activation is claimed.

This registry covers every non-ADR content document under `docs/`. The navigation files `README.md` and `INDEX.md` are intentionally unnumbered. Each subject folder has an independent zero-padded sequence starting at `001`, and each content filename starts with its folder-local number, while architecture decisions retain their separate [`ADR-NNN` registry](adr/README.md).

## How to Use This Index

1. Use the folder-relative identifier, such as `data/001` or `plans/001`, and its matching `NNN-` filename prefix.
2. Use the [canonical roadmap](plans/roadmap/README.md) for schedule, increment status, dependencies, and completion evidence.
3. Treat supporting plans as design and verification detail; they do not override the roadmap.
4. Treat technical-debt records as deferred scope until a roadmap increment explicitly schedules them.
5. Follow links in the related-document column to find the governing contract, flow, plan, or decision.

## Canonical References

| No.              | Document                                                                                         | Classification                                                                                   | Roadmap mapping                                      | Related documents                                                                                                                                         |
| ---------------- | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------ | ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| architecture/001 | [System Overview](architecture/001-system-overview.md)                                           | Canonical architecture reference                                                                 | Pre-roadmap; Groups A-D                              | [ADR registry](adr/README.md), [roadmap](plans/roadmap/README.md)                                                                                         |
| data/001         | [Kafka Contracts](data/001-kafka-contracts.md)                                                   | Canonical contract reference                                                                     | Pre-roadmap; Group B / Phase 2; Groups C-D consumers | [ADR-002](adr/002-kafka-job-orchestration.md), [ADR-005](adr/005-shared-kafka-contracts.md), [Proto3 plan](plans/002-cross-service-protobuf-contracts.md) |
| data/002         | [Data Lake](data/002-data-lake.md)                                                               | Canonical dataset and storage reference                                                          | Pre-roadmap; Group B / Phase 3; Groups C-D consumers | [ADR-003](adr/003-parquet-analytical-storage.md), [metadata plan](plans/003-dataset-metadata-manifest.md)                                                 |
| data/003         | [Database](data/003-database.md)                                                                 | Canonical operational-schema reference                                                           | Pre-roadmap; Group A / Phases 0-1; Group B / Phase 4 | [Job execution](flows/001-job-execution.md), [ADR-007](adr/007-scheduler-claim-and-outbox-boundary.md)                                                    |
| reference/001    | [Algorithm Feature Catalog](reference/001-algorithm-feature-catalog.md)                          | Canonical analytical-feature index                                                               | Pre-roadmap; Groups B-D                              | [Data Lake](data/002-data-lake.md), [Indicator and Signal Flow](flows/003-indicator-signal.md), [Sector Wave Flow](flows/004-sector-wave.md)              |
| governance/001   | [Implementation Plan Standard](governance/001-implementation-plan-standard.md)                   | Canonical planning policy                                                                        | Groups A-D                                           | [roadmap](plans/roadmap/README.md), [documentation registry](README.md)                                                                                   |
| reference/002    | [Planned Field and DTO Impact Inventory](reference/002-planned-field-dto-impact.md)              | Design impact reference; not a schedule                                                          | Active/deferred reviewed plans                       | [Plan standard](governance/001-implementation-plan-standard.md), [increment registry](plans/roadmap/implementation-increments.md)                         |
| reference/003    | [P14 main source reconciliation](reference/003-p14-main-source-reconciliation.md)                | Historical source baseline                                                                       | P14                                                  | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/004    | [I10 registration checkpoint](reference/004-p14-i10-registration-checkpoint.md)                  | Source and verification handoff; not a schedule                                                  | P14-I10                                              | [Registry](plans/roadmap/implementation-increments.md)                                                                                                    |
| reference/005    | [I10 completion and watchdog continuation](reference/005-p14-i10-completion-watchdog-handoff.md) | Historical completion/watchdog checkpoint; current source in reference/006                       | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/006    | [Historical I10 READY integration](reference/006-p14-i10-ready-integration.md)                   | Snapshot/provider baseline and prior checks; current work identity in reference/007              | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/007    | [I10 canonical work identity](reference/007-p14-i10-work-identity.md)                            | Current work READY, graph lineage, V19-V23 migration stages, checks and compatibility boundaries | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/008    | [I10 downstream dispatch guard](reference/008-p14-i10-dispatch-guard.md)                         | Exact-day admission, frozen reads, source/test coverage and unresolved gate                      | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/009    | [Indicators sector/date backfill](reference/009-indicators-backfill.md)                          | Bounded API, EOD READY chain, force and operational window                                       | P14-I10 follow-up                                    | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/010    | [Runtime fixes](reference/010-runtime-fixes-20261107.md)                                         | Lifecycle, date-merge and weekend fixes; isolated commit not verified                            | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/011    | [I10 delivery checkpoints](reference/011-i10-delivery-checkpoints.md)                            | Bounded commit series, verification boundary and unresolved runtime blockers                     | P14-I10                                              | [Increment registry](plans/roadmap/implementation-increments.md)                                                                                          |
| reference/012    | [I10 closed-owner reconciliation](reference/012-i10-closed-owner-reconciliation.md)              | Never-dispatched settlement and attempt/output diagnostics; focused PostgreSQL evidence          | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/013    | [Backfill attempt/data policy](reference/013-backfill-attempt-and-data-policy.md)                | rerun versus refresh, compatibility and local worker E2E; full I10 gate open                     | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/014    | [Atomic request polling](reference/014-atomic-request-polling.md)                                | Bounded request discovery, status/job summaries, cursor and timing semantics                     | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/015    | [I10 review - 2026-11-08](reference/015-i10-review-20261108.md)                                  | Delivery checkpoints, review scope, executed evidence and remaining cutover gates                | P14-I10                                              | [Increment registry](plans/roadmap/implementation-increments.md)                                                                                          |
| reference/016    | [I10 Signals backfill closure](reference/016-i10-signals-backfill-closure.md)                    | Owner goal, Signals admission/strategy selection and acceptance evidence                         | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/017    | [I10 versioned storage](reference/017-i10-versioned-storage.md)                                  | Immutable backend coordinates, frozen merge bases, fenced historical pin and paired rollout      | P14-I10                                              | [ADR-008](adr/008-postgres-output-readiness.md)                                                                                                           |
| reference/018    | [I10 unified worker completion](reference/018-i10-worker-completion.md)                          | One terminal result and output evidence, transactional acceptance and legacy compatibility       | P14-I10                                              | [Kafka contracts](data/001-kafka-contracts.md), [I10 closure](reference/016-i10-signals-backfill-closure.md)                                              |
| reference/019    | [I10 review and acceptance gates](reference/019-i10-review-20261111.md)                          | Source review, retained pilot and dated acceptance evidence                                      | P14-I10                                              | [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                                                                    |
| reference/020    | [I10 PostgreSQL-only readiness and JPA schema](reference/020-i10-postgres-only-cutover.md)       | Owner-approved reader defaults, V27 and retirement of legacy JSON                                | P14-I10                                              | [ADR-008](adr/008-postgres-output-readiness.md), [Plan 030](plans/030-static-graph-dispatch-planner.md)                                                   |

## Migration Planning

| No. | Document | Classification | Roadmap mapping |
| --- | --- | --- | --- |
| governance/002 | [Migration Plan Standard](governance/002-migration-plan-standard.md) | Canonical migration governance | Cross-cutting; independent of delivery status |
| governance/003 | [Migration Plan Template](governance/003-migration-plan-template.md) | Reusable migration template | Cross-cutting |
| migrations/001 | [MIG-001 — MinIO to RustFS](migrations/001-minio-to-rustfs.md) | Proposed migration plan | Unscheduled, owner-gated; Plan 007 and P14-I10 context |
| migrations/002 | [MIG-002 — Spring Boot 4.1 Upgrade](migrations/002-spring-boot-4-1-upgrade.md) | Proposed migration plan; independent pgJDBC maintenance assessment | Unscheduled, owner-gated; Platform compatibility |
| migrations/003 | [MIG-003 — Kafka Broker Upgrade](migrations/003-kafka-broker-upgrade.md) | Proposed migration plan | Unscheduled, owner-gated; Plan 007 and orchestration |

See the [migration registry](migrations/README.md) for migration lifecycle and status.

## Flow References

| No.       | Document                                                                     | Classification                                                 | Roadmap mapping                                                            | Related documents                                                                                                                                                  |
| --------- | ---------------------------------------------------------------------------- | -------------------------------------------------------------- | -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| flows/001 | [Job Execution Flow](flows/001-job-execution.md)                             | Canonical control-plane flow                                   | Pre-roadmap; Group A / Phases 0-1; Group B / Phase 4; Group C / Phases 7-8 | [Database](data/003-database.md), [Kafka Contracts](data/001-kafka-contracts.md), [ADR-007](adr/007-scheduler-claim-and-outbox-boundary.md)                        |
| flows/002 | [Stock Sync Flow](flows/002-stock-sync.md)                                   | Canonical ingestion flow                                       | Pre-roadmap; Group D / Phases 9-10                                         | [Data Lake](data/002-data-lake.md), [Kafka Contracts](data/001-kafka-contracts.md)                                                                                 |
| flows/003 | [Indicator and Signal Flow](flows/003-indicator-signal.md)                   | Canonical analytics flow                                       | Pre-roadmap; Group D consumers                                             | [Data Lake](data/002-data-lake.md), [Kafka Contracts](data/001-kafka-contracts.md), [Feature Catalog](reference/001-algorithm-feature-catalog.md)                  |
| flows/004 | [Sector Wave Flow](flows/004-sector-wave.md)                                 | Canonical sector-analytics and deferred-research flow          | Pre-roadmap; future analytical scope                                       | [ADR-006](adr/006-sector-wave-precompute-model.md), [Data Lake](data/002-data-lake.md), [Feature Catalog](reference/001-algorithm-feature-catalog.md)              |
| flows/005 | [Intraday EOD Flow](flows/005-intraday-eod.md)                               | Canonical post-close ingestion flow                            | Group D / Phase 9 / P9-I1                                                  | [Data Lake](data/002-data-lake.md), [Kafka Contracts](data/001-kafka-contracts.md), [Intraday EOD plan](plans/013-intraday-eod.md)                                 |
| flows/006 | [Realtime Tick Foundation Flow](flows/006-realtime-tick-foundation.md)       | Provider-independent contract/archive/rebuild; no live runtime | Group D / Phase 10 / P10-I0-P10-I3                                         | [Kafka Contracts](data/001-kafka-contracts.md), [Data Lake](data/002-data-lake.md), [Realtime plan](plans/014-realtime-per-tick.md)                                |
| flows/007 | [P14 End-to-End Job, Work READY and Query Flow](flows/007-p14-end-to-end.md) | PostgreSQL session-scope execution flow and ticket mapping     | Milestone 1 / P14-I1-I10; deferred P12-I4 handoff                          | [Job execution](flows/001-job-execution.md), [current I10 handoff](reference/007-p14-i10-work-identity.md), [Plan 030](plans/030-static-graph-dispatch-planner.md) |

## Development and Operations Guides

| No.             | Document                                                                                          | Classification                              | Roadmap mapping                           | Related documents                                                                                                                                  |
| --------------- | ------------------------------------------------------------------------------------------------- | ------------------------------------------- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| development/001 | [Where to Change](development/001-where-to-change.md)                                             | Canonical developer navigation              | Groups A-D                                | [System Overview](architecture/001-system-overview.md), [documentation rules](README.md#documentation-rules)                                       |
| development/002 | [Manual Verification Handoff](development/002-manual-verification-handoff.md)                     | Verification procedure                      | Groups A-D                                | [roadmap automation rules](plans/roadmap/automation-rules.md), [implementation plan standard](governance/001-implementation-plan-standard.md)      |
| development/003 | [Codex Control and Tooling Plan](development/003-codex-control-and-tooling.md)                    | Proposed developer-tooling plan             | Cross-cutting; not roadmap-scheduled      | [roadmap automation rules](plans/roadmap/automation-rules.md), [Where to Change](development/001-where-to-change.md)                               |
| development/004 | [CI Quality Gate](development/004-ci-quality-gate.md)                                             | CI maintenance policy; verification pending | Cross-cutting; no increment status change | [Where to Change](development/001-where-to-change.md), [workflow](../.github/workflows/ci.yml)                                                     |
| Local prototype | [Backfill Calendar design review](development/backfill-calendar-review-prompt.md)                 | Review handoff and dated prototype evidence | Platform and Console                      | [Local setup](../database/diagnostics/backfill-calendar/README.md), [API](reference/009-indicators-backfill.md#backfill-calendar-prototype)        |
| deployment/001  | [P1-I4 Execution Identity Hard Cutover](deployment/001-p1-i4-hard-cutover.md)                     | Phase 1 deployment runbook                  | Group A / Phase 1 / P1-I4                 | [Backend/Core plan](plans/001-backend-core-stabilization.md), [Job Execution Flow](flows/001-job-execution.md)                                     |
| deployment/002  | [Cloudflare-First Low-Cost Deployment Decision](deployment/002-cloudflare-low-cost-deployment.md) | Proposed deployment decision                | Group C / Phase 5                         | [Portable deployment plan](plans/007-portable-docker-deployment.md), [ADR-003](adr/003-parquet-analytical-storage.md)                              |
| deployment/003  | [High Availability Notes](deployment/003-high-availability-notes.md)                              | Future deployment guidance                  | Cross-cutting worker runtime              | [Worker throughput debt](technical-debt/009-python-kafka-worker-throughput-and-offset-safety.md), [Job Execution Flow](flows/001-job-execution.md) |
| deployment/004  | [JobRun Admission Rollout and Rollback](deployment/004-job-run-admission-rollout.md)              | Platform operational runbook                | P14-I4                                    | [Plan 030](plans/030-static-graph-dispatch-planner.md), [ADR-007](adr/007-scheduler-claim-and-outbox-boundary.md)                                  |

## Roadmap Supporting Plans

Roadmap references include the [cross-phase rules](plans/roadmap/cross-phase-rules.md),
[pre-roadmap capability baseline](plans/roadmap/pre-roadmap-capability-baseline.md),
[increment template](plans/roadmap/templates/increment.md) and
[daily-report template](plans/roadmap/templates/daily-report.md).

| No.       | Document                                                                                              | Classification                               | Roadmap mapping                           |
| --------- | ----------------------------------------------------------------------------------------------------- | -------------------------------------------- | ----------------------------------------- |
| plans/001 | [Backend/Core Stabilization](plans/001-backend-core-stabilization.md)                                 | Supporting implementation plan               | Group A / Phase 1                         |
| plans/002 | [Cross-Service Proto3 Contracts](plans/002-cross-service-protobuf-contracts.md)                       | Supporting implementation plan               | Group B / Phase 2                         |
| plans/003 | [Dataset Metadata Manifest](plans/003-dataset-metadata-manifest.md)                                   | Consolidated implementation plan             | Group B / Phase 3                         |
| plans/004 | [Parquet Date Normalization](plans/004-parquet-date-normalization-increment.md)                       | Increment record                             | Group B / Phase 3                         |
| plans/005 | [Job Dependency Guard](plans/005-job-dependency-guard.md)                                             | Consolidated implementation plan             | Group B / Phase 4                         |
| plans/006 | [Job Dependency Guard Progress](plans/006-job-dependency-guard-progress.md)                           | Historical progress record                   | Group B / Phase 4                         |
| plans/007 | [Portable Docker Deployment](plans/007-portable-docker-deployment.md)                                 | Track B implementation and historical design | Group C / Phase 5                         |
| plans/008 | [Omni Metadata and Console Execution](plans/008-omni-metadata-console-dashboard-execution-plan.md)    | Deferred technical-debt record               | Group C / Phase 6                         |
| plans/009 | [Dataset-Component Market Dashboard](plans/009-dataset-component-market-dashboard.md)                 | Deferred technical debt                      | Group C / Phase 6                         |
| plans/010 | [Telegram Multi-Channel](plans/010-telegram-multi-channel.md)                                         | Supporting implementation plan               | Group C / Phase 8                         |
| plans/011 | [Telegram Notification Format Modernization](plans/011-telegram-notification-format-modernization.md) | Scheduled/deferred implementation            | Group C / Phase 8                         |
| plans/012 | [Confirmed Trend Equals MVP](plans/012-confirmed-trend-equals-mvp.md)                                 | P8-I4 MVP supporting detail                  | Group C / Phase 8                         |
| plans/013 | [Intraday EOD](plans/013-intraday-eod.md)                                                             | Active bounded P9-I1; verification pending   | Group D / Phase 9                         |
| plans/014 | [Realtime Per-Tick](plans/014-realtime-per-tick.md)                                                   | Deferred owner-gated design                  | Group D / Phase 10                        |
| plans/024 | [Polyglot Correlation and Structured Logging](plans/024-polyglot-correlation-structured-logging.md)   | Deferred owner-gated supporting plan         | Group E / Phase 11 / P11-I1-P11-I5        |
| plans/027 | [Concurrent Workers and Writer Batching](plans/027-concurrent-workers-and-writer-batching.md)         | Deferred owner-gated supporting plan         | Group F / Phase 12 / P12-I1-P12-I4        |
| plans/029 | [Operator Trust Console](plans/029-operator-trust-console.md)                                         | Active Phase 13 supporting plan              | Group G / Phase 13 / P13-I1-P13-I4        |
| plans/030 | [Static Graph & DispatchPlanner](plans/030-static-graph-dispatch-planner.md)                          | Active Milestone 1 epic                      | Phase 14 / P14-I1-P14-I12 (I6 superseded) |

## Proposed, Historical, and Compatibility Plans

| No.       | Document                                                                                                | Classification                          | Roadmap mapping                      |
| --------- | ------------------------------------------------------------------------------------------------------- | --------------------------------------- | ------------------------------------ |
| plans/031 | [Market Waves and Technical Setups](plans/031-market-waves-and-technical-setups.md)                     | Proposed research plan                  | Owner-gated and unscheduled          |
| plans/032 | [Indicators Correctness, Scale and Query](plans/032-indicators-correctness-scale-and-query.md)          | Approval-gated implementation plan      | P15-I1 through P15-I3                |
| plans/015 | [Cross-Service Observability Correlation](plans/015-cross-service-observability-correlation.md)         | Deferred technical debt                 | Groups A-D; not roadmap-scheduled    |
| plans/016 | [Shared API Contract and Unified OpenAPI](plans/016-shared-api-contract-and-unified-openapi.md)         | Deferred technical debt                 | Cross-cutting; not scheduled         |
| plans/017 | [Global Dataset Metadata Refactor](plans/017-global-dataset-metadata-refactor.md)                       | Implemented historical plan             | Group B / Phase 3 history            |
| plans/018 | [Internal Tools Parquet Viewer](plans/018-internal-tools-parquet-viewer.md)                             | Compatibility pointer                   | Group C / Phase 6                    |
| plans/019 | [Consolidated Numbered Implementation Phases](plans/019-consolidated-numbered-implementation-phases.md) | Compatibility roadmap index             | Historical Phases 0-10               |
| plans/020 | [Next Phase Implementation Plan](plans/020-next-phase-implementation-plan.md)                           | Superseded compatibility document       | Historical Phases 1-10               |
| plans/021 | [Intraday Confirmation for Confirmed Trend](plans/021-intraday-confirmed-rules.md)                      | Implementation-ready follow-up          | Phase 9 follow-up / Phase 8 signal   |
| plans/022 | [Notification Outbox and Durable Delivery](plans/022-notification-outbox.md)                            | Active P8-I5 supporting detail          | Group C / Phase 8 / P8-I5            |
| plans/025 | [Polycheck Adoption for Omni](plans/025-polycheck-adoption.md)                                          | Deferred developer-tooling plan         | Cross-cutting; not roadmap-scheduled |
| plans/026 | [ContractKit Adoption for Omni](plans/026-contractkit-adoption.md)                                      | Deferred developer-platform plan        | Cross-cutting; not roadmap-scheduled |
| plans/028 | [Reusable Date-Range Job Backfill](plans/028-reusable-date-range-backfill.md)                           | Proposed supporting implementation plan | Not roadmap-scheduled                |

## Technical Debt

| No.                | Document                                                                                                                   | Classification                            | Roadmap mapping                      | Related documents                                                                                                                                              |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| technical-debt/001 | [P3-I5 Metadata Reconciliation Technical Debt](technical-debt/001-p3-i5-metadata-reconciliation.md)                        | Superseded increment follow-up debt       | Group B / Phase 3 / P3-I5            | [Phase 3 roadmap](plans/003-dataset-metadata-manifest.md), [Data Lake](data/002-data-lake.md)                                                                  |
| technical-debt/002 | [Telegram Notification Deduplication Technical Debt](technical-debt/002-telegram-notification-deduplication.md)            | Retained cooldown follow-up debt          | Group C / Phase 8 after P8-I5        | [Notification Outbox plan](plans/022-notification-outbox.md), [format modernization plan](plans/011-telegram-notification-format-modernization.md)             |
| technical-debt/003 | [Temporary System Operator UUID Technical Debt](technical-debt/003-system-operator-uuid.md)                                | Deferred security/identity debt           | Group C / Phases 6-7 follow-up       | [Phase 6 roadmap](plans/008-omni-metadata-console-dashboard-execution-plan.md), [Phase 7 roadmap](plans/008-omni-metadata-console-dashboard-execution-plan.md) |
| technical-debt/004 | [Post-MVP Roadmap Work](technical-debt/004-post-mvp-roadmap-work.md)                                                       | Deferred post-MVP scope                   | Cross-cutting deferred work          | [Plan 024](plans/024-polyglot-correlation-structured-logging.md), [canonical roadmap](plans/roadmap/README.md)                                                 |
| technical-debt/005 | [Job Status Empty Output Semantics](technical-debt/005-job-status-empty-output-semantics.md)                               | Active semantic clarification debt        | Cross-cutting job execution          | [Job Execution Flow](flows/001-job-execution.md), [metadata reconciliation debt](technical-debt/001-p3-i5-metadata-reconciliation.md)                          |
| technical-debt/006 | [Job Status Transaction Silent Rollback](technical-debt/006-job-status-transaction-silent-rollback.md)                     | Resolved historical diagnosis             | Cross-cutting job execution          | [Job Execution Flow](flows/001-job-execution.md), [Notification Outbox plan](plans/022-notification-outbox.md)                                                 |
| technical-debt/007 | [Async Dependency Evaluation](technical-debt/007-async-dependency-evaluation.md)                                           | Implemented; verification debt remains    | Group B / Phase 4                    | [Phase 4 roadmap](plans/005-job-dependency-guard.md), [Job Execution Flow](flows/001-job-execution.md)                                                         |
| technical-debt/008 | [VCI Intraday Adapter vnstock 4.x Migration](technical-debt/008-vci-intraday-adapter-vnstock4-migration.md)                | Provider compatibility verification debt  | Group D / Phase 9 / P9-I1            | [Intraday EOD flow](flows/005-intraday-eod.md), [Plan 013](plans/013-intraday-eod.md)                                                                          |
| technical-debt/009 | [Python Kafka Worker Throughput and Offset Safety](technical-debt/009-python-kafka-worker-throughput-and-offset-safety.md) | Open safety / deferred capacity debt      | Group F / P12-I1-P12-I4              | [Plan 027](plans/027-concurrent-workers-and-writer-batching.md), [High Availability Notes](deployment/003-high-availability-notes.md)                          |
| technical-debt/010 | [Kafka Poison Record and Dead-Letter Policy](technical-debt/010-kafka-poison-record-and-dead-letter-policy.md)             | Deferred cross-service operational policy | Cross-cutting; not roadmap-scheduled | [Kafka Contracts](data/001-kafka-contracts.md), [Plan 027](plans/027-concurrent-workers-and-writer-batching.md)                                                |

| technical-debt/011 | [Deferred Observability, Capacity and Realtime](technical-debt/011-deferred-observability-capacity-and-realtime.md) | Deferred owner-gated follow-ups | P10/P11/P12 | [Priority index](technical-debt/README.md), [impact inventory](reference/002-planned-field-dto-impact.md) |
| technical-debt/012 | [Static DAG Dispatch Planner](technical-debt/012-static-dag-dispatch-planner.md) | Historical promoted design; deferred extensions retained | Active scope: P14-I1-P14-I5 and P14-I7; I6 merged into I5 | [Plan 030](plans/030-static-graph-dispatch-planner.md), [Plan 023](plans/023-dependency-aware-outbox-dispatch.md), [Plan 028](plans/028-reusable-date-range-backfill.md) |
| technical-debt/013 | [Legacy Dependency-Guard Residue](technical-debt/013-legacy-dependency-guard-residue.md) | Open cleanup / optional guard capability debt | Non-blocking P14; promote only from an activation trigger | [Plan 030](plans/030-static-graph-dispatch-planner.md), [Plan 006](plans/006-job-dependency-guard-progress.md), [TD-007](technical-debt/007-async-dependency-evaluation.md) |
| technical-debt/014 | [Dependency-Aware Dispatch Verification Residue](technical-debt/014-dependency-aware-dispatch-verification-residue.md) | Superseded P4-I3 evidence residue | Closed by final P14-I4 local evidence | [Plan 030](plans/030-static-graph-dispatch-planner.md), [Plan 023](plans/023-dependency-aware-outbox-dispatch.md), [increment registry](plans/roadmap/implementation-increments.md) |
| technical-debt/015 | [Java Static Analysis and Sonar Quality Gate](technical-debt/015-java-static-analysis-and-sonar-quality-gate.md) | Open Java code-quality/tooling debt | P2 conditional; no configured Sonar gate | [Platform project targets](../apps/core/project.json), [Platform Gradle configuration](../apps/core/build.gradle.kts), [technical-debt index](technical-debt/README.md) |
| technical-debt/016 | [Date-Range Readiness Projection](technical-debt/016-parquet-readiness-reconciliation.md) | Deferred range reconstruction | Separately owner-gated | [Debt index](technical-debt/README.md) |
| technical-debt/017 | [Deferred Manual Triggering and Request Audit](technical-debt/017-manual-request-rejection-audit.md) | Owner-accepted deferred audit gap | P14-I3.d / future operator audit | [Plan 030](plans/030-static-graph-dispatch-planner.md), [debt index](technical-debt/README.md) |
| technical-debt/018 | [Execution Watchdog Observation](technical-debt/018-execution-watchdog-observation.md) | Owner-deferred automatic expiry | P14-I10 nonblocking; observe before reactivation | [Plan 030](plans/030-static-graph-dispatch-planner.md), [debt index](technical-debt/README.md) |
| technical-debt/019 | [Historical Recalculation and Outcome Invalidation](technical-debt/019-historical-recalculation-and-outcome-invalidation.md) | Open correctness debt; static source evidence | P1 when historical inputs change; implementation not scheduled | [Plan 028](plans/028-reusable-date-range-backfill.md), [Plan 030](plans/030-static-graph-dispatch-planner.md), [debt index](technical-debt/README.md) |

## Roadmap View

| Roadmap scope                              | Primary registry entries                                                                                                               |
| ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| Pre-roadmap baseline                       | `architecture/001`; `data/001-003`; `reference/001`; `flows/001-004`                                                                   |
| Group A - Control-plane safety             | `data/003`; `flows/001`; `deployment/001`; `plans/001`, `plans/023`                                                                    |
| Group B - Deterministic contracts and data | `data/001-003`; `plans/002-004`, `plans/023`; `technical-debt/001`                                                                     |
| Group C - Portable operations and product  | `flows/001`; `deployment/002`; `plans/005-007`, `plans/010`, `plans/012`, `plans/021-022`; `technical-debt/002-003`                    |
| Group D - Higher-frequency market data     | `data/001-002`; `reference/001`; `flows/002-003`; `plans/008-009`, `plans/021`                                                         |
| Cross-cutting governance and tooling       | `governance/001-003`; `reference/002`; `development/001-004`; `plans/011`, `plans/024-026`; `technical-debt/005-007`, `technical-debt/010` |
| Group F - Worker throughput and writer     | `deployment/003`; `plans/027`; `technical-debt/009-010`                                                                                |
| Group G - Operator trust                   | `architecture/001`; `data/003`; `flows/001`; `plans/029`; retained source from `plans/008-009`                                         |
| Milestone 1 - Scheduler topology/planning  | `flows/001`; `development/001`; `plans/023`, `plans/028-030`; `technical-debt/012-014`, `technical-debt/017`                           |
| Historical compatibility                   | `plans/006`, `plans/013`                                                                                                               |

Migration planning (cross-cutting, independently authorized): `migrations/001-003`;
see the [migration registry](migrations/README.md). This mapping is not a schedule.

## Numbering Rules

- Maintain a separate sequence in every non-ADR subject folder; each sequence starts at `001`.
- Use the next number in that folder and prefix the filename with it, for example `plans/014-short-kebab-case-title.md`.
- Identify documents in this registry by folder and local number, for example `plans/014`; there is no global `DOC-NNN` sequence.
- Never reuse or renumber an assigned number within the same folder.
- Keep superseded documents registered and label their classification clearly.
- Add each new non-ADR content document under `docs/` to one subject registry and the roadmap view; leave navigation indexes unnumbered.
- Register architecture decisions in [`docs/adr/README.md`](adr/README.md), not here.
- A registry mapping records relevance; it does not establish implementation status or completion evidence.

## Technical-debt priority and review

[TD-019 - Historical Recalculation and Outcome Invalidation](technical-debt/019-historical-recalculation-and-outcome-invalidation.md)
records source-confirmed gaps after historical corrections; P1 conditional on
changed inputs, without changing current backfill APIs or increment completion.

[Reviewed debt index](technical-debt/README.md) distinguishes correctness, measured performance, historical closure and deferred features. [Mermaid priority source](technical-debt/priority-order.md) shows conditional priority lanes. [TD-011](technical-debt/011-deferred-observability-capacity-and-realtime.md) records P10/P11/P12 follow-up deferral; source-local TODOs link to the existing debt record and do not change runtime behavior.

Standalone Markdown diagrams: [roadmap.md](plans/roadmap/roadmap.md); debt priorities: [priority-order.md](technical-debt/priority-order.md).
