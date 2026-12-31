# Omni — Consolidated Implementation Roadmap

> Frozen at the PR #50 integration baseline. See the current [roadmap](../../ROADMAP.md) and [generated registry](../../plans/registry.md).

December 11 draft: [Plan 031](../../plans/MSI-market-structure/README.md) proposes structure-first entry research,
with optional wave context. Earlier wave-first descriptions are historical proposal
context, not the amended order. No scheduling or runtime change; owner review pending.
[Migration plans](../../migrations/README.md) are an independent registry of
owner-gated retained-state transitions. They are not selectable increments and
do not change this roadmap's ordering or completion status.

[P14-I11 and P14-I12](../../plans/DAG-dispatch-and-listings/design.md#eod-listing-history-follow-up)
are sequenced. I11 is `verification_pending` with one-click VSDC sync,
a Platform importer and a dated resolver. I12 remains `pending` and covers Platform EOD backfill
expansion and admission for eligible VERSIONED merge bases. See the
[implementation work items](../../plans/DAG-dispatch-and-listings/design.md#listing-history-work-items).

## I10 completed - November 24

[P14-I10 completion](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion)
records parent PASS 28/28, reconciled graph/source/test/coverage and explicit owner
review. Verifier ID is optional; the attestation remains bound to the exact gate.
P14-I9 is completed and I10 acceptance is satisfied for the approved PostgreSQL-only
session scope. TD-020/TD-018 and unrelated runtime/deployment gates remain deferred.
Earlier dated in_progress checkpoints below retain their historical results.

## Current operational navigation - November 19

P14-I10 remains **in_progress**, with unchanged registry dependencies. The bounded
goals API/Console already has source for SYNC_SYMBOLS, SYNC_INDICATORS and
SYNC_SIGNALS; this is separate from generic operator triggering deferred by TD-017.
The API uses one dataPolicy and automatic compatible in-flight sharing, not the
superseded rerun/force request flags.

Start with the [root guide](../../../README.md),
[Console workflow](../../../apps/omni-console/README.md),
[current policy/evidence](../../references/013-backfill-attempt-and-data-policy.md)
and [PostgreSQL-only authority](../../references/020-i10-postgres-only-cutover.md).
Full shared-component coverage, current worker E2E and acceptance remain distinct
from the focused policy gate. Continuous fleet qualification and 12-hour schedule
activation are deferred/nonblocking for session-based I10 under TD-020; per-scope
proof, byte, physical write-safety and recovery requirements remain.
Historical dated status/evidence below is not a second active schedule.

November 18 owner scope amendment: [TD-020](../../technical-debt/020-session-runtime-operations.md)
defers continuous fleet-wide rollout/recovery qualification and 12-hour
reconciliation activation while Omni runs by session. Affected-scope proof,
pinning/write safety and bounded recovery remain required; status is unchanged.
Earlier dated operational-blocker wording below is superseded by this decision.

November 18: [retained MBB Signals and reader/repair checkpoint](../../references/020-i10-postgres-only-cutover.md#november-18-retained-signals-and-readerrepair-checkpoint)
completes the approved HOSE metadata prerequisite and bounded analytical run.
Read-only reconciliation matches 59/59 partitions; only three are physically
pinned. Full rollout/recovery, 12-hour activation and owner review remain open;
I10 stays in_progress. Earlier pending-scope statements below are historical.

November 17: [PostgreSQL-only Signals/repair E2E passes](../../references/020-i10-postgres-only-cutover.md#november-17-postgresql-only-e2e-and-retained-scope)
on disposable infrastructure. Optional symbolKey is approved/verified; retained
HOSE Symbols prerequisite scope awaits approval before MBB Signals dispatch;
complete inventory, rollout/recovery, reconciliation and owner acceptance remain open.

Latest November 16 owner amendment: [PostgreSQL-only reader defaults, V27 JPA and
legacy JSON retirement](../../references/020-i10-postgres-only-cutover.md).
The scoped retained no-JSON probe and bounded 9/9 gate pass; complete I10 inventory, rollout/recovery,
reconciliation and owner acceptance remain open. I10 stays in_progress.

I10 approved November 16 pilot: [three retained physical baselines pinned](../../references/019-i10-review-20261111.md#november-16-approved-retained-pilot),
with original bytes/history preserved. Legacy manifest parity fails; no authority
switch or Signals dispatch follows. Full inventory/cutover/reconciliation and
owner acceptance remain open; status remains in_progress.

I10 November 16: [fresh main review and retained observations](../../references/019-i10-review-20261111.md#november-16-main-reconciliation-and-fresh-preflight)
supersede the older preflight. V26/versioning are present; inventory pinning,
reader cutover and owner acceptance remain open. Status remains in_progress.

I10 discovery: [polling API](../../references/014-atomic-request-polling.md) and
[delivery review](../../references/015-i10-review-20261108.md). Status and dependencies
remain unchanged; this is not increment acceptance or global cutover.

Backfill policy: [automatic sharing and EOD data policy](../../references/013-backfill-attempt-and-data-policy.md).
Sharing remains IN_FLIGHT_ONLY. November 19 focused local policy checks pass 6/6;
whole-component coverage and current worker E2E remain open. Older worker E2E
results cover the former flags contract. Full I10 gates remain open.

I10 closed-owner checkpoint: [safe settlement and attempt/output diagnostics](../../references/012-i10-closed-owner-reconciliation.md).
Focused PostgreSQL regressions pass; I10 remains in_progress.

I10 delivery (2026-11-07): [bounded checkpoints and unresolved runtime blockers](../../references/011-i10-delivery-checkpoints.md).
The owner requested no per-checkpoint verification rerun. I10 remains in_progress;
delivery commits do not establish acceptance or coordinated cutover.

Indicators backfill follow-up (2026-11-05): [bounded API and operational
requirements](../../references/009-indicators-backfill.md). No schedule or increment
status change; P14-I10 remains in_progress and backfill admission defaults off.

I10 guard follow-up (2026-11-04): [exact-day admission and frozen-input regression
matrix](../../references/008-p14-i10-dispatch-guard.md). P14-I10 remains in_progress;
local E2E evidence does not close contracts, coverage or coordinated cutover gates.

Owner scoped-data amendment (2026-11-03): READY covers exact registered work rows
already present in canonical Parquet, not the whole file. Additive workScope and
row-based versions preserve unrelated days/symbols; new enrollment does not require
whole-file snapshots. Frozen approvals remain provenance, separate from perpetual
freshness. See the current identity handoff for compatibility and cutover gates.

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. The I10 migration sequence and the private work lookup
are documented in the [current identity handoff](../../references/007-p14-i10-work-identity.md). I10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

I10 READY integration (updated 2026-11-03 UTC+7): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and P12 remain deferred.

I10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../../references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../references/003-p14-main-source-reconciliation.md). I10 remains planned/pending; I11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
I10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or P12 writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

I9 worker coverage follow-up (2026-11-01) closes the three named Analyzer gaps
(indicator/Sector Wave 100% line/branch, signals 98.88%/95.83%). See the
[executed tests and source binding](../../../database/diagnostics/p14/v2/i9-verification-20261031.md#worker-coverage-completion--2026-11-01).
I8/I9 remain verification_pending; current coverage is not activation evidence.
Follow-up gate `P14-I9-worker-coverage-20261101` PASS (18/18), with renewed
Platform/shared suites, worker workflows and build.

I9 expanded verification (2026-10-31) records current-source acceptance, coverage,
schema preservation and real-worker evidence in a
[separate report](../../../database/diagnostics/p14/v2/i9-verification-20261031.md).
Local `P14-I9` gate PASS (17/17); I8 prerequisite and whole-worker gaps stay explicit.
I8/I9 remain verification_pending; earlier source-only handoffs below are historical.

Historical planning baseline (2026-10-30), superseded by the current I10 handoff above: output metadata registration through a new topic/Platform array consumer, PostgreSQL readiness, 12-hour reconciliation and a 2-minute/30-minute execution watchdog. I8/I9 remain verification_pending. Future writer reuses the registration contract; P12 stays deferred.
See [I10 scope and acceptance](../../plans/DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog).

Historical P14 source delivery (2026-10-30): **I8/I9 verification_pending**.
I9.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and I8 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Original planned P14 handoff (superseded by current status above): I7 is locally completed; I8 common
expansion is pending, followed by pending I9.a graph composition, I9.b shared
ancestor work and I9.c definition consolidation. The canonical dependency chain
is I7 -> I8 -> I9; checkpoint suffixes are not independent increments. Definition
configuration remains; writer stays deferred. Pending is not a readiness promotion.
See [registry](../../plans/registry.md#increment-registry) and
[Plan 030](../../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

Current I7 checkpoint — 2026-10-28: isolated local verification against c20d9cb
completed under `P14-I7-reverify-20261028`. V15 and strict-work identity changes
are separate from future expansion plans and worker/readiness follow-ups. The verified commit keeps I5/I6
separate; later consolidation remains outside that commit. Preparation and cron behavior are unchanged. Retained deployment
requires the [V15 cutover procedure](../../operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07).

Status: Canonical autonomous-delivery roadmap

Application name: Omni Console

Primary repository: tanlocit9/omni

Planning baseline: main

Default integration branch: main

Current increment status and dependencies are canonical in [`implementation-increments.md`](../../plans/registry.md). Durable historical evidence and reconciliation decisions are recorded in the root [`ReleaseNotes.md`](../../../ReleaseNotes.md).

## Objective

This roadmap moves Omni from a working single-node data pipeline toward a contract-driven, observable, portable platform with safe scheduling, typed integration contracts, versioned datasets, dependency enforcement, portable deployment, Omni Console, safe operator job controls, notification routing, intraday processing, realtime ingestion, cross-service correlation with structured logging, and an operator-trust landing experience that shows truthful pipeline stages, EOD data health, and a small fixed market review.

Roadmap delivery starts from canonical status and dependencies, implements one bounded increment, reconciles its cross-service blast radius, proves attributable test coverage, records approved verification evidence, and updates the roadmap without overstating source, CI, deployment, provider, or production state. Pull requests, commits, and CI remain traceability unless an increment declares them as explicit delivery gates.

## Canonical hierarchy

```text
Pre-roadmap capability baseline (historical; not scheduled)
└── Roadmap
    └── Milestone
        └── Epic / numbered plan
            └── Story / canonical increment
                └── Task
```

A milestone groups outcomes that should be delivered in one product/architecture horizon. A numbered implementation plan is an epic and may contain several independently deliverable stories. A story is registered as a canonical increment and is the smallest independently scheduled, reviewable, and verifiable delivery unit. A task is an implementation step inside one story and is not independently scheduled. Historical phase and increment IDs remain stable mappings; introducing milestones and epics does not renumber P0–P13, alter evidence, or promote status.

## Epic and Story Status Catalog

This table makes the roadmap hierarchy visible in one place. Status values are copied from the canonical [increment registry](../../plans/registry.md); that registry remains authoritative for exact titles, dependencies, ownership, execution mode, evidence, and selection eligibility.

| Milestone / group                       | Epic                                              | Supporting plan                                                                                                                      | Stories by current canonical status                                                                     | Epic scheduling summary                                                                                                                                                                                      |
| --------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Historical foundation                   | P0 — Immediate correctness                        | [Plan 001](../../plans/CORE-backend-stabilization/README.md)                                                                         | `completed`: P0-I1, P0-I2                                                                               | Completed historical foundation.                                                                                                                                                                             |
| Group A — Control-plane safety          | P1 — Core safety and execution identity           | [Plan 001](../../plans/CORE-backend-stabilization/README.md)                                                                         | `completed`: P1-I0, P1-I1, P1-I2, P1-I4; `verification_pending`: P1-I3                                  | Active evidence remains for P1-I3 only.                                                                                                                                                                      |
| Group B — Contracts and data            | P2 — Cross-service Proto3 contracts               | [Plan 002](../../plans/PROTO-cross-service-contracts/README.md)                                                                      | `completed`: P2-I1; `superseded`: P2-I2, P2-I3                                                          | Foundation retained; superseded migration is not selectable.                                                                                                                                                 |
| Group B — Contracts and data            | P3 — Dataset manifests and date contracts         | [Plan 003](../../plans/DATA-dataset-readiness/README.md)                                                                             | `completed`: P3-I4; `superseded`: P3-I1, P3-I2, P3-I3, P3-I5                                            | Implemented source/evidence is retained without reopening superseded stories.                                                                                                                                |
| Milestone 1 — Safe scheduler operations | P4 — Job dependency guard                         | [Plan 005](../../plans/GUARD-job-dependencies/README.md), [Plan 023](../plans/OBX-dependency-outbox/README.md)                       | `completed`: P4-I1, P4-I2; `superseded`: P4-I3                                                          | P14-I4 completes final dispatcher safety; TD-014 is closed, P4-I3 remains superseded.                                                                                                                        |
| Group C — Portable operations           | P5 — Portable deployment                          | [Plan 007](../../plans/DEP-portable-deployment/design.md#track-b-single-host-docker)                                                 | `verification_pending`: P5-I4. `superseded`: P5-I1, P5-I2, P5-I3                                        | Track B apps and local monitoring share the existing Omni Compose project. Cloud deployment and writer work remain separate.                                                                                 |
| Group C — Product foundation            | P6 — Console and query expansion                  | [Plan 008](../../plans/QUERY-console-and-query/README.md)                                                                            | `superseded`: P6-I1, P6-I2, P6-I3, P6-I4                                                                | Existing source may be reused; former schedule is not active.                                                                                                                                                |
| Group C — Operator controls             | P7 — Job operations                               | [Plan 008](../../plans/QUERY-console-and-query/README.md)                                                                            | `completed`: P7-I1, P7-I2, P7-I3                                                                        | Completed basic job catalog, trigger, and visibility capability.                                                                                                                                             |
| Active MVP                              | P8 — Notification routing and signal presentation | [Plan 010](../../plans/NOTIF-notifications/README.md), [Plan 022](../../plans/NOTIF-notifications/references/notification-outbox.md) | `verification_pending`: P8-I1, P8-I2, P8-I5; `pending`: P8-I4; `superseded`: P8-I3                      | P8-I4 source/evidence retained but paused to release apps/core ownership for P14.                                                                                                                            |
| Active MVP                              | P9 — Intraday EOD and confirmation                | [Plan 013](../../plans/INTRA-intraday/README.md), [Plan 021](../../plans/INTRA-intraday/references/intraday-confirmed-rules.md)      | `verification_pending`: P9-I1; `pending`: P9-I4; `superseded`: P9-I2, P9-I3, P9-I5                      | P9-I1 has merged VCI cap and provenance fixes. P9-I4 still waits on its prerequisites and authoritative intraday evidence.                                                                                   |
| Deferred owner-gated                    | P10 — Realtime foundation/runtime                 | [Plan 014](../../plans/TICK-realtime/README.md)                                                                                      | `verification_pending`: P10-I1, P10-I2; `blocked`: P10-I0, P10-I3                                       | Evidence retained; provider/runtime activation remains owner-gated.                                                                                                                                          |
| Deferred owner-gated                    | P11 — Cross-service observability                 | [Plan 024](../../plans/LOG-polyglot-logging/README.md)                                                                               | `pending`: P11-I1, P11-I2, P11-I3, P11-I4, P11-I5                                                       | Deferred under TD-011; not autonomously selectable.                                                                                                                                                          |
| Deferred owner-gated                    | P12 — Worker throughput and writer batching       | [Plan 027](../../plans/WRK-worker-throughput/README.md)                                                                              | `pending`: P12-I1, P12-I2, P12-I3, P12-I4                                                               | Ingestor's two-loop baseline is merged. Full P12 requires owner reactivation and the P13-I1 measurement gate.                                                                                                |
| Milestone 1 — Operator trust            | P13 — Operator Trust Console                      | [Plan 029](../../plans/OPS-operator-trust/README.md)                                                                                 | `pending`: P13-I1, P13-I2, P13-I3, P13-I4                                                               | Basic operations/shell remain active; P13-I3 retains its owner-decision gate.                                                                                                                                |
| Milestone 1 — Scheduler topology        | P14 — Static Graph & DispatchPlanner              | [Plan 030](../../plans/DAG-dispatch-and-listings/README.md)                                                                          | `completed`: P14-I1–I5/I7/I8/I9/I10; I6 superseded. `verification_pending`: P14-I11. `pending`: P14-I12 | I2 static contract; I3 JobRun preparation; I4 guarded admission; I5 diagnostics/read-model handoff; I7 legacy cleanup; I8 expansion; I9 graph/shared-work/consolidation; I10 metadata registration/watchdog. |

Rules for reading the catalog:

- A mixed-status epic does not have one synthetic completion status; each story retains its own canonical status.
- `pending` does not imply `ready`. Dependencies, execution mode, owner decisions, and module conflicts still apply.
- `verification_pending` means source exists but required impact, coverage, checks, or runtime evidence remains incomplete.
- `superseded`, `blocked`, approval-required, manual, and deferred work is not autonomously selectable.
- Tasks inside a story are review units only and do not receive independent roadmap status.

## Inherited Pre-Roadmap Platform

Phase 0 starts from an existing working platform, not a greenfield repository. The inherited baseline already includes:

- an Nx monorepo with Platform/Core, Ingestor, and Analyzer services plus shared Python infrastructure;
- PostgreSQL-backed job definitions and execution history, cron scheduling, parent/child aggregation, Kafka job/status flows, and basic Telegram delivery;
- provider-backed symbol and EOD ingestion with normalized Parquet persistence and symbol/sector projections;
- indicator calculation, signal generation/history, forward evaluation, and signal notifications;
- Sector Wave symbol/sector features, ranking, rotation backtests, and an early Sector Transition research track;
- MinIO/S3-compatible Parquet datasets with shared topic and logical-path configuration;
- local Docker/Compose assets for the service and infrastructure stack.

This baseline describes capability presence only. It does not imply the later correctness, claim/outbox safety, Proto3 migration, deterministic manifests, dependency enforcement, portability, Console, or higher-frequency acceptance criteria were already complete. See the [pre-roadmap capability baseline](../../references/pre-roadmap-capability-baseline.md) for boundaries and canonical source links.

## Current source baseline

| Area                | Current verified source state                                                                                                                                                                                                                                                                                                                                                      | Roadmap implication                                                                                                             |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Scheduler due query | [`JobDefinitionRepository.findJobsDue()`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/repositories/JobDefinitionRepository.java) applies the active predicate to both due conditions with deterministic ordering, and repository coverage is present.                                                                                                     | P0-I1 is completed with merged source and successful CI evidence.                                                               |
| Scheduler claiming  | Claim fields, PostgreSQL `SKIP LOCKED` acquisition, atomic execution/outbox preparation, fenced release, stable publish retry identity, and Testcontainers concurrency coverage are implemented and CI-verified in PR #8.                                                                                                                                                          | P1-I2 is completed; its autonomous direct dependents are ready.                                                                 |
| Dependency metadata | [`JobDefinitionConfig`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/constants/JobDefinitionConfig.java) seeds dependency metadata; existing guard/dispatch source is reusable baseline.                                                                                                                                                                   | P14-I3 owns JobRun preparation/migration; P14-I4 owns final integrated guard/fencing/runtime evidence.                          |
| Sector execution    | P1-I3 seeds one canonical-universe analysis writer and one outcome writer for shared Sector Transition outputs; Platform/Analyzer checks, graph review, commit, and exact-head CI pass on draft PR #16, but the PR is owned by P3-I4 rather than increment-specific.                                                                                                               | P1-I3 remains `verification_pending` and does not yet unblock manifest-dependent sector publication work.                       |
| Contracts           | The [`contracts`](../../../libs/contracts) Nx project owns versioned common/job Proto3 schemas under `libs/contracts/proto`. P1-I4 completed the active JSON execution/status hard cutover to required `workType`/`workKey`; P2-I2/P2-I3 were later superseded by the MVP audit.                                                                                                   | Preserve the completed hard-cutover evidence; do not reactivate the superseded Proto3 migration without a new owner decision.   |
| Dataset manifests   | [`py_common`](../../../libs/py-common/py_common) implements canonical JSON manifests, deterministic lineage-inclusive identity, immutable version manifests, READY-last pointers, and shared compatibility fixtures. The unfinished P3-I1/P3-I2/P3-I3 sequence is superseded; completed P3-I4 evidence remains intact.                                                             | Treat the implemented manifest foundation as current source capability while keeping superseded roadmap work in technical debt. |
| Notifications       | Typed Telegram rendering, signal presentation, bounded strategy filtering, and the separate durable notification outbox source are present. P8-I1, P8-I2, and P8-I5 have fresh local Platform test/build evidence but still lack complete increment-specific impact/coverage and applicable runtime evidence; PR/CI are traceability unless an increment explicitly requires them. | Follow the active Phase 8 evidence order; source presence and local checks do not make these increments completed.              |
| Web app             | [`apps/omni-console`](../../../apps/omni-console) and [`apps/query-service`](../../../apps/query-service) contain the focused V1 source, including P8-I4 strategy-aware exact-symbol signal history. P6-I1 through P6-I4 are superseded as scheduling items.                                                                                                                       | Preserve existing source; do not reactivate deferred Console/query expansion without owner approval.                            |
| Deployment          | Dockerfiles and Compose files exist.                                                                                                                                                                                                                                                                                                                                               | Harden existing assets instead of creating production deployment assumptions.                                                   |

## Roadmap at a glance

See the standalone [roadmap diagram](../../plans/registry.md) for the Mermaid view of roadmap phases and selected cross-phase relationships. The diagram is navigational; increment-level status, dependencies, ownership, and execution eligibility remain canonical in [`implementation-increments.md`](../../plans/registry.md).

The separate [technical-debt priority diagram](../../technical-debt/priority-order.md) visualizes debt priority and activation relationships. In both diagrams, color describes evidence state rather than urgency; P0–P3 labels in the debt diagram describe risk priority.

| Active execution order                                  | Status summary                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| P14-I2 → P14-I3 → P14-I4; then P13-I1 → P13-I2 → P13-I4 | I1–I3 completed after the 2026-10-24 acceptance reconciliation: gate PASS 7/7, 357 Platform tests / 59 suites, 32 critical components above 80% line/branch and consistent documentation. Preparation remains false, all 32 cron identities remain, and operator triggering stays deferred under TD-017. I4 is now completed on its own 8/8 local gate (413 tests, attributable coverage and transferred TD-014 proof); I5 is completed with measured local evidence; I7 is locally completed; former I6 is merged into I5. I4 owns final admission/TD-014 safety, I5 measured diagnostics and graph-specific read-model handoff. [Completion and remaining work](../../plans/DAG-dispatch-and-listings/design.md#dag-02dag-03-completion-and-remaining-dag-work--2026-10-24). |
| P11 logging rollout                                     | Deferred to TD-011; owner reactivation required.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| P13-I1 → P13-I2 → P13-I4; P13-I3 separately             | Owner-approved operator-trust scope; P13-I1 requires completed P14-I4/P7-I3, while P13-I3 uses Query Service memory cache; calendar evidence or explicit classification narrowing remains an owner decision and does not block the shell.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| P12 throughput and writer expansion                     | Deferred to TD-009/TD-011; baseline and owner promotion required.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |

Proto3 owns cross-service messages; JSON owns persisted dataset manifests. Superseded, blocked, deferred, and approval-required work is not autonomously selectable.

## Canonical Files by Group

- **Inherited baseline:** [Pre-roadmap capability baseline](../../references/pre-roadmap-capability-baseline.md)
- **Group A — Control-plane safety:** [Phase 0 — Immediate correctness hotfixes](../../plans/CORE-backend-stabilization/README.md), [Phase 1 — Backend/Core stabilization](../../plans/CORE-backend-stabilization/README.md)
- **Group B — Deterministic contracts and data:** [Phase 2 — Cross-service Proto3 contracts](../../plans/PROTO-cross-service-contracts/README.md), [Phase 3 — Dataset manifests and version lineage](../../plans/DATA-dataset-readiness/README.md), [Phase 4 — Job dependency guard](../../plans/GUARD-job-dependencies/README.md)
- **Group C — Portable operations and product:** [Phase 5 — Portable containers and centralized object storage](../../plans/DEP-portable-deployment/README.md), [Phase 6 — Omni Console and server-side query](../../plans/QUERY-console-and-query/README.md), [Phase 7 — Omni Console job operations](../../plans/QUERY-console-and-query/README.md), [Phase 8 — Multi-channel notification routing](../../plans/NOTIF-notifications/README.md)
- **Group D — Higher-frequency market data:** [Phase 9 — Intraday EOD](../../plans/INTRA-intraday/README.md), [Phase 10 — Realtime per tick](../../plans/TICK-realtime/README.md)
- **Group E — Cross-service observability:** [Phase 11 — Cross-service observability](../../plans/LOG-polyglot-logging/README.md)
- **Group F — Worker throughput:** [Phase 12 — Python worker throughput and dataset writer](../../plans/WRK-worker-throughput/README.md)
- **Group G — Operator trust:** [Phase 13 — Job Operations, EOD Data Health, and fixed Console order](../../plans/OPS-operator-trust/README.md)
- **Milestone 1 scheduler topology epic:** [Phase 14 — Static Graph & DispatchPlanner](../../plans/DAG-dispatch-and-listings/README.md)

### Execution and Governance

1. [Numbered architecture decision registry](../../adr/README.md)
2. [Dependency-ordered implementation increments](../../plans/registry.md)
3. [Automation rules](../../governance/automation-rules.md)
4. [Cross-phase rules and definition of done](../../governance/cross-phase-rules.md)
5. [Root release notes and historical evidence](../../../ReleaseNotes.md)
6. [Increment template](../../governance/templates/increment.md)
7. [Daily report template](../../governance/templates/daily-report.md)

## Current focused execution plan

P14-I1–I5 are locally completed. The [former I6 eight-check gate](../../plans/DAG-dispatch-and-listings/design.md#dag-06-bounded-read-model-completion--2026-10-25)
records 434 tests / 66 suites, nine I6 contract cases, eight diagnostics, 31 critical
Java components above 80% line/applicable branch and refreshed measured artifacts.
I5 hands a bounded SQL contract to Plan 029; no runtime endpoint/UI is introduced.
I7 is locally completed; retained migration/data changes
remain separate gates. [P13-I1.a daily/EOD design](../../plans/OPS-operator-trust/design.md#ops-01-timing-metadata-design)
is closed. P13-I1 remains pending, with P13-I1.b implementation next. Telegram and
intraday timing are deferred from the first slice. Preparation stays false and
all 32 cron identities remain.

The active MVP remains the existing daily/EOD pipeline, usable Telegram operational and signal notifications, and basic Phase 7 operator controls. Follow the compact execution-order table above and the exact exit conditions in [`implementation-increments.md`](../../plans/registry.md). The owner additionally approved bounded Phase 13 operator-trust scope on 2026-10-06 and the Plan 030 Static Graph & DispatchPlanner epic on 2026-10-08. P14-I1/P14-I2 provide shared topology and a static definition-path handoff. I3 prepares durable JobRuns while retaining FIFO/guard behavior; I4 owns guarded planner admission. Basic Phase 13 operations do not wait for I5 graph presentation; P13-I1 retains its explicit I4/P7-I3 dependencies.

P9-I5 provider health, arbitrary SQL expansion, broad Dataset Explorer polish, customizable dashboards, automatic Data Health scanning/repair, capacity changes, and multi-provider expansion remain deferred in [`docs/technical-debt/004-post-mvp-roadmap-work.md`](../../technical-debt/004-post-mvp-roadmap-work.md). Phase 13 promotes only truthful Job Operations, manual read-only EOD Data Health, and a small fixed Market Review. Existing source and historical evidence remain valid, but other deferred increments are not eligible for automation.

## Supporting plan inventory

[Plan 032 — Indicators Correctness, Scale and Query](../../plans/IND-indicators/README.md)
tracks replay parity in progress and query cache verification pending.
P15-I2 same-symbol backfill follows P15-I1. Horizontal scale is deferred in
[TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale).
New delivery uses [workstream IDs](../../governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans).
Plan 031 uses `MSI-*` for checkpoints, and new shared system increments use
`SYS-*` when approved. Existing roadmap IDs retain their status, dependencies
and evidence. Closed plans remain at their numbered paths for reference.

[Plan 031 — Market Waves and Technical Setups](../../plans/MSI-market-structure/README.md)
proposes offline point-in-time structure, then entry setups and evaluation.
Market Wave research is optional context. See the
[existing plan coverage and remaining work](../../plans/MSI-market-structure/design.md#existing-plan-coverage-and-remaining-work).
The [local evidence and remaining gates](../../plans/MSI-market-structure/verification.md#local-evidence-and-remaining-gates)
track fixture verification and the historical input gate.
The proposal remains owner-gated and unscheduled.

| Document                                                                                                                                                                              | Classification                          | Canonical owner                                                                                                 |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| [`docs/plans/CORE-backend-stabilization/README.md`](../../plans/CORE-backend-stabilization/README.md)                                                                                 | Supporting detail                       | Phase 1 increments in [`implementation-increments.md`](../../plans/registry.md)                                 |
| [`docs/plans/PROTO-cross-service-contracts/README.md`](../../plans/PROTO-cross-service-contracts/README.md)                                                                           | Supporting detail                       | Phase 2 increments                                                                                              |
| [`docs/plans/DATA-dataset-readiness/README.md`](../../plans/DATA-dataset-readiness/README.md)                                                                                         | Consolidated supporting detail          | Phase 3 increments                                                                                              |
| [`docs/plans/DATA-dataset-readiness/references/parquet-date-normalization-increment.md`](../../plans/DATA-dataset-readiness/references/parquet-date-normalization-increment.md)       | Increment record                        | P3-I4 date normalization evidence and scope                                                                     |
| [`docs/plans/GUARD-job-dependencies/README.md`](../../plans/GUARD-job-dependencies/README.md)                                                                                         | Consolidated supporting detail          | Phase 4 increments                                                                                              |
| [`docs/archive/plans/GPR-dependency-guard-progress/README.md`](../plans/GPR-dependency-guard-progress/README.md)                                                                      | Historical progress record              | Phase 4 implementation history                                                                                  |
| [`docs/plans/DEP-portable-deployment/README.md`](../../plans/DEP-portable-deployment/README.md)                                                                                       | Deferred technical debt                 | Phase 5 increments                                                                                              |
| [`docs/plans/QUERY-console-and-query/README.md`](../../plans/QUERY-console-and-query/README.md)                                                                                       | Deferred technical-debt record          | Phase 6 metadata, explorer, viewer, and dashboard sequence                                                      |
| [`docs/archive/plans/DASH-market-dashboard/README.md`](../plans/DASH-market-dashboard/README.md)                                                                                      | Deferred technical debt                 | P6-I4 superseded; bounded Market Review is P13 scope                                                            |
| [`docs/plans/NOTIF-notifications/README.md`](../../plans/NOTIF-notifications/README.md)                                                                                               | Supporting detail                       | Phase 8 routing increments                                                                                      |
| [`docs/plans/NOTIF-notifications/references/telegram-notification-format-modernization.md`](../../plans/NOTIF-notifications/references/telegram-notification-format-modernization.md) | Scheduled Phase 8 detail                | P8-I1/P8-I2 formats; P8-I3 historical; P8-I5 durable delivery is detailed by plan 022                           |
| [`docs/plans/NOTIF-notifications/references/confirmed-trend-equals-mvp.md`](../../plans/NOTIF-notifications/references/confirmed-trend-equals-mvp.md)                                 | Scheduled P8-I4 MVP detail              | Equal-vote combined signal, symbol query, and Telegram strategy selection                                       |
| [`docs/plans/INTRA-intraday/README.md`](../../plans/INTRA-intraday/README.md)                                                                                                         | Active bounded P9-I1 detail             | VCI normalized trades for HOSE/HNX/UPCOM; later bars/sector increments deferred                                 |
| [`docs/plans/INTRA-intraday/references/intraday-confirmed-rules.md`](../../plans/INTRA-intraday/references/intraday-confirmed-rules.md)                                               | Active bounded P9-I4 detail             | Exact-date intraday confirmation/suppression for the existing confirmed daily signal                            |
| [`docs/plans/TICK-realtime/README.md`](../../plans/TICK-realtime/README.md)                                                                                                           | Deferred Phase 10 design                | P10-I1/P10-I2 evidence plus blocked VCI discovery and live collector/control runtime                            |
| [`docs/archive/plans/CORR-observability-correlation/README.md`](../plans/CORR-observability-correlation/README.md)                                                                    | Superseded historical design            | Replaced by Plan 024 and Phase 11; do not schedule                                                              |
| [`docs/plans/API-shared-openapi/README.md`](../../plans/API-shared-openapi/README.md)                                                                                                 | Deferred technical debt                 | Not roadmap-scheduled                                                                                           |
| [`docs/archive/plans/META-global-dataset-metadata/README.md`](../plans/META-global-dataset-metadata/README.md)                                                                        | Implemented historical plan             | Phase 3 metadata migration history                                                                              |
| [`docs/archive/plans/VIEW-parquet-viewer/README.md`](../plans/VIEW-parquet-viewer/README.md)                                                                                          | Compatibility pointer                   | Canonical execution is the focused Omni Console plan                                                            |
| [`docs/archive/plans/PHASE-numbered-roadmap/README.md`](../plans/PHASE-numbered-roadmap/README.md)                                                                                    | Compatibility roadmap index             | This roadmap; navigation only                                                                                   |
| [`docs/archive/plans/NEXT-next-phase/README.md`](../plans/NEXT-next-phase/README.md)                                                                                                  | Superseded compatibility document       | This roadmap; do not update status or schedule from it                                                          |
| [`docs/plans/NOTIF-notifications/references/notification-outbox.md`](../../plans/NOTIF-notifications/references/notification-outbox.md)                                               | Active P8-I5 supporting detail          | Canonical registry owns status, dependencies, and execution order                                               |
| [`docs/archive/plans/OBX-dependency-outbox/README.md`](../plans/OBX-dependency-outbox/README.md)                                                                                      | Superseded P4-I3 design/history         | Canonical registry owns status, dependencies, readiness, and execution order                                    |
| [`docs/plans/LOG-polyglot-logging/README.md`](../../plans/LOG-polyglot-logging/README.md)                                                                                             | Deferred Phase 11 supporting plan       | P11-I1 through P11-I5; canonical registry owns status and execution order                                       |
| [`docs/plans/WRK-worker-throughput/README.md`](../../plans/WRK-worker-throughput/README.md)                                                                                           | Deferred Phase 12 supporting plan       | P12-I1 through P12-I4; owner reactivation and measured baseline required                                        |
| [`docs/plans/OPS-operator-trust/README.md`](../../plans/OPS-operator-trust/README.md)                                                                                                 | Phase 13 supporting implementation plan | P13-I1 through P13-I4; basic operations retain explicit dependencies; JobRun graph presentation consumes P14-I5 |
| [`docs/plans/DAG-dispatch-and-listings/README.md`](../../plans/DAG-dispatch-and-listings/README.md)                                                                                   | Active Milestone 1 epic                 | P14-I1 through P14-I12; canonical registry owns story status, dependencies, and order                           |
| [`docs/references/001-algorithm-feature-catalog.md`](../../references/001-algorithm-feature-catalog.md)                                                                               | Supporting reference                    | Phase 9 and Phase 10 feature naming                                                                             |

## Deferred follow-ups

Owner decision (2026-10-07): P10/P11/P12 and wider Console/provider/deployment expansion are technical-debt backlog, not automatic next work. Retain historical IDs, evidence and design dependencies; reactivate only a bounded slice with a measured trigger. See [technical-debt priority index](../../technical-debt/README.md), [Mermaid priority source](../../technical-debt/priority-order.md), and [TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md). A confirmed correctness/security issue can be promoted ahead of feature expansion.

## Selection summary

Follow the [canonical Plan 030 sequence](../../plans/DAG-dispatch-and-listings/design.md#canonical-revised-delivery-sequence--2026-10-15) and its [2026-10-24 completion reconciliation](../../plans/DAG-dispatch-and-listings/design.md#dag-02dag-03-completion-and-remaining-dag-work--2026-10-24): I1 topology, I2 static DAG contract/handoff, and I3 durable JobRun preparation are completed. I4 is completed with integrated guarded dispatch and the final TD-014 matrix. I5 is completed with measured local evidence; I7 is locally completed; former I6 is merged into I5. Preparation remains disabled and all 32 cron identities remain until the owner entry-target/shared-upstream rollout review. Earlier backlog-only checks/attestation are historical, not verification of revised scope. Runtime state is PostgreSQL-first; no authoritative RAM binding cache is planned. Existing guard retains dataset readiness/version authority; TD-014 final dispatcher safety proof belongs to I4. P13-I1 follows I4/P7-I3; graph-specific Plan 029 presentation consumes the I5 handoff.

Automation must not select superseded, blocked, deferred, approval-required, or manual work until the canonical registry and owner decisions make it eligible.

## Codex execution entry point

Use [`automation-rules.md`](../../governance/automation-rules.md) as the detailed operating protocol. Every run must produce a report matching [`templates/daily-report.md`](../../governance/templates/daily-report.md), update canonical increment metadata when current status changes, and append a concise entry to [`ReleaseNotes.md`](../../../ReleaseNotes.md) only for durable implementation, verification, release, deferral, or owner-policy milestones.

## Field/DTO impact and task boundaries — 2026-10-07

[Cross-plan field/DTO inventory](../../references/002-planned-field-dto-impact.md) records change kinds and bounded delivery. Plan 030 follows I1–I7: topology, static contract, JobRun preparation, guarded planner integration, diagnostics, operations handoff and legacy outbox cleanup. Plan 029 owns UI delivery. Historical evidence does not close revised acceptance; deferred P10/P11/P12 and proposed Plan 028 remain outside automatic selection.
