# Omni Documentation

December 11 draft: [Plan 031](plans/031-market-waves-and-technical-setups.md) proposes structure-first entry research,
with optional wave context. Earlier wave-first descriptions are historical proposal
context, not the amended order. No scheduling or runtime change; owner review pending.

## I10 completion - November 24

[Owner-verified I10 completion](reference/019-i10-review-20261111.md#november-24-owner-verified-completion)
records parent PASS 28/28 for the approved PostgreSQL-only session scope, explicit
owner review and reconciled coverage/graph/document evidence. Earlier dated
in_progress checkpoints remain historical. TD-020 continuous-operation/12-hour
activation and TD-018 watchdog deferrals remain; no deployment or new retained
operation is claimed.

## Retained operations - November 20

[Physical baseline maintenance](reference/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance)
verified all 2,748 EOD/Indicators/Signals containers, including the earlier 56
missing catalog heads. Logical proofs remain unchanged by pinning. The separate
[original BANKS recovery](reference/020-i10-postgres-only-cutover.md#november-20-original-banks-request-recovery)
passes 355/355 work attempts through 22 exact symbol requests with shared upstreams;
original terminal history remains. I10 remains in_progress and TD-020 schedules/
recovery stay deferred.

## Current entry points - November 19

Use the [root README](../README.md) for setup, service ports, host versus Docker
composition and the current data authority. Service-specific guides:
[Platform](../apps/core/README.md), [Ingestor](../apps/ingestor/README.md),
[Analyzer](../apps/analyzer/README.md), [Query Service](../apps/query-service/README.md),
[Console](../apps/omni-console/README.md), [py-common](../libs/py-common/README.md)
and [contracts](../libs/contracts/README.md).

The current operator entry point is **Work Operations > New backfill**:
GET /api/v1/jobs/backfills/goals lists SYNC_SYMBOLS, SYNC_INDICATORS and SYNC_SIGNALS
when eligible active canonical targets exist. POST creates bounded requests through
normal graph admission; generic trigger routes remain retired. Use the
[Console/Postman guide](../apps/omni-console/README.md#create-a-goal-request-in-console---november-19),
[goal API](reference/009-indicators-backfill.md) and
[dataPolicy contract](reference/013-backfill-attempt-and-data-policy.md).

This index distinguishes current contracts, dated implementation evidence and
approved future work. PostgreSQL-only readiness and session-based deferrals below
supersede older manifest-default and continuous-operation blocker descriptions.
README reconciliation changes documentation only; it does not promote I10,
run verification, migrate data or activate a schedule/deployment.

Session-based I10 operations (November 18): [TD-020](technical-debt/020-session-runtime-operations.md)
defers continuous rollout/recovery qualification and 12-hour reconciliation
activation. Affected-scope proof/byte and write-safety checks remain mandatory;
see the [current session scope](technical-debt/020-session-runtime-operations.md).
The 56-partition checklist predates the [November 20 physical baseline verification](reference/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance).

Current I10 authority: [020 - PostgreSQL-only defaults, JPA schema and legacy retirement](reference/020-i10-postgres-only-cutover.md).
The owner retired JSON/shadow comparison; exact PostgreSQL proofs, byte validation
and no-fallback evidence remain required. I10 remains in_progress.

Current [I10 review and acceptance gates](reference/019-i10-review-20261111.md)
separate verified local corrections from retained rollout and full acceptance.

I10 [terminal replay audit](reference/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11)
is owner-approved in unapplied V26 source; local E2E passes 14/14. Retained rollout
and full I10 acceptance remain open.

November 11: automatic execution expiry is [deferred to TD-018](technical-debt/018-execution-watchdog-observation.md)
and disabled during owner observation. Completion/READY safety remains required.

I10 [unified worker completion](reference/018-i10-worker-completion.md) combines
terminal status and output evidence for new commands; local verification is in progress.

I10 physical safety: [versioned storage, fenced legacy baselines and paired rollout](reference/017-i10-versioned-storage.md).
Owner approved this scope; implementation/local verification is in progress. No
retained bucket, migration or reader activation is implied.

I10 closure objective: [backfill through Signals](reference/016-i10-signals-backfill-closure.md).
API extension and regressions are in progress; physical writer safety and complete
acceptance remain open. Existing dated evidence below is not a Signals E2E pass.

I10 request discovery: [bounded polling API](reference/014-atomic-request-polling.md)
and [delivery review](reference/015-i10-review-20261108.md). I10 remains in_progress;
local regression evidence does not authorize global cutover.

Backfill request policy: [automatic sharing and EOD data policy](reference/013-backfill-attempt-and-data-policy.md).
November 19 focused local checks pass 6/6; full shared-component coverage and
worker E2E remain open. Earlier E2E results cover the former flags contract. Sharing remains
IN_FLIGHT_ONLY with live owners; full I10 coverage/cutover remains open.

I10 closed-owner checkpoint: [safe settlement, reuse and execution/output
diagnostics](reference/012-i10-closed-owner-reconciliation.md). Source/regressions
have focused PostgreSQL evidence; I10 remains in_progress.

I10 delivery checkpoints (2026-11-07): [commit scopes, verification limits and
unresolved runtime blockers](reference/011-i10-delivery-checkpoints.md). The owner
requested no per-checkpoint verification rerun; I10 remains in_progress.

Indicators-only backfill (2026-11-05): [API, force semantics, paired rollout and
verification](reference/009-indicators-backfill.md). Scoped enrollment remains
default-off; this does not complete P14-I10 or the general Plan 028 rollout.

Current I10 guard follow-up: [exact dated dependencies, frozen worker reads and
regression matrix](reference/008-p14-i10-dispatch-guard.md). I10 remains in_progress.

Owner scoped-data amendment (2026-11-03): READY covers exact registered work rows
already present in canonical Parquet, not the whole file. Additive workScope and
row-based versions preserve unrelated days/symbols; new enrollment does not require
whole-file snapshots. Frozen approvals remain provenance, separate from perpetual
freshness. See the current identity handoff for compatibility and cutover gates.

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. The I10 migration sequence and the private work lookup
are documented in the [current identity handoff](reference/007-p14-i10-work-identity.md). I10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

I10 READY integration (updated 2026-11-03 UTC+7): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](reference/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and P12 remain deferred.

I10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](reference/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](reference/003-p14-main-source-reconciliation.md). I10 remains planned/pending; I11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
I10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or P12 writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

[P14 whole-scope review, SQL and Console Work Operations](../database/diagnostics/p14/v2/README.md)
adds source findings and authenticated read-only request/attempt inspection.
The later [scheduled-coverage repair](plans/030-static-graph-dispatch-planner.md#i9-scheduled-coverage-correction--2026-10-30)
has a bounded local regression PASS. The later
[I9 acceptance report](../database/diagnostics/p14/v2/i9-verification-20261031.md)
records the earlier checks and historical gaps; use the current closure above for I8/I9 acceptance. Activation remains separately gated.

Historical I10 planning baseline (superseded by the current handoff above): metadata registration arrays on a new topic, Platform-owned PostgreSQL readiness, reconciliation and execution watchdog. I8/I9 are locally completed; current manifest runtime and deferred P12 writer are unchanged.
See [I10 scope and acceptance](plans/030-static-graph-dispatch-planner.md#p14-i10--output-metadata-registration-and-execution-watchdog).

Historical P14 source delivery (2026-10-30): **I8/I9 verification_pending**.
I9.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and I8 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](plans/030-static-graph-dispatch-planner.md#i9-full-source-delivery-and-review-handoff--2026-10-30).

Original P14 continuation plan (superseded by current status above): I8 unifies expansion, then I9.a/b/c
compose graph, share ancestor work and consolidate definitions. I7 has recorded
local completion; no current reverify blocker is inherited from the historical
cloud download failure. See [current handoff](plans/030-static-graph-dispatch-planner.md#current-i8i9-handoff--2026-10-29)
and the [canonical registry](plans/roadmap/implementation-increments.md#increment-registry).

This directory is the documentation entry point for Omni. It is designed to help a new developer understand the system without reading implementation-level code first. Use the [numbered documentation registry](INDEX.md) for complete non-ADR coverage, classifications, roadmap mappings, and related-document links.

Versioned [scheduler diagnostic SQL and observation dictionary](../database/diagnostics/p14/v1/README.md)
and [measured local benchmark](../database/diagnostics/p14/v1/benchmark-results.md)
are owned by completed Plan 030 I5; they do not change admission or authorize I7 cleanup.
The additive [I5 bounded operator read contract](../database/diagnostics/p14/v1/read-model.md)
hands frozen run/path/step observations and uncertainty/freshness rules to Plan 029;
it introduces no application endpoint or UI.

## Start Here

CI selection, dependency locking, integration/report scope and required-check
semantics are documented in [CI Quality Gate](development/004-ci-quality-gate.md).

1. [Numbered documentation registry](INDEX.md) — folder-local references and matching `NNN-` filename prefixes for every non-ADR content document under `docs/`.
2. [Architecture decision registry](adr/README.md) — stable `ADR-NNN` references and roadmap mappings for architecture decisions.
3. [System overview](architecture/001-system-overview.md) — service boundaries, infrastructure, and ownership.
4. [Where to change](development/001-where-to-change.md) — which project/file area to start from for common changes.
5. [Kafka contracts](data/001-kafka-contracts.md) — canonical topic/message map.
6. [Data lake](data/002-data-lake.md) — canonical Parquet dataset/path ownership.
7. [Job execution](flows/001-job-execution.md) — scheduler/worker execution flow; [P14 end-to-end with tickets and Mermaid](flows/007-p14-end-to-end.md) follows preparation through work READY to Query/Console.
8. [Implementation plan standard](governance/001-implementation-plan-standard.md) — mandatory plan/outcome/feature/contract/agent-guidance format.
9. [Pre-roadmap capability baseline](plans/roadmap/pre-roadmap-capability-baseline.md) — working platform capabilities inherited by Phase 0.
10. [Metadata → Omni Console → Dashboard execution plan](plans/008-omni-metadata-console-dashboard-execution-plan.md) — current focused milestone-gated execution order.
11. [Codex control and tooling plan](development/003-codex-control-and-tooling.md) — proposed skills, MCP integrations, guardrails, and rollout order.
12. [Canonical roadmap](plans/roadmap/README.md) — compact phase view, increment ordering, and links to canonical status/dependencies.
13. [Root release notes](../ReleaseNotes.md) — concise historical implementation, verification, deferral, and owner-decision evidence.
14. [Phase 7 Console job operations](plans/008-omni-metadata-console-dashboard-execution-plan.md) — Platform-owned job catalog/status and the Omni Console Jobs tab; operator triggers are deferred under TD-017.
15. [Phase 3 dataset manifests](plans/003-dataset-metadata-manifest.md) — canonical manifests and verification-pending automatic EOD metadata reconciliation.
16. [Cloudflare-first low-cost deployment decision](deployment/002-cloudflare-low-cost-deployment.md) — zero-cost, demo, and minimal-VPS profiles with readiness blockers.
17. [P1-I4 execution identity hard cutover](deployment/001-p1-i4-hard-cutover.md) — coordinated drain, manual history cleanup, deploy, verification, and rollback procedure.
18. [Realtime tick foundation](flows/006-realtime-tick-foundation.md) — strict contract plus finite archive/rebuild/bars/reconciliation; VCI provider discovery and live runtime are deferred and owner-gated; historical blocked states remain.
19. [Concurrent workers and writer batching](plans/027-concurrent-workers-and-writer-batching.md) — deferred Phase 12 design; owner reactivation and the Phase 13 measurement gate are required.
20. [Operator Trust Console](plans/029-operator-trust-console.md) — owner-approved Phase 13 plan for truthful Job Operations, manual EOD Data Health, and the fixed Job Operations → Data Health → Market Review order.
21. [Static Graph & DispatchPlanner](plans/030-static-graph-dispatch-planner.md) — Milestone 1 epic: I1 topology, I2 static handoff, I3 JobRun preparation, I4 guarded admission, consolidated I5 diagnostics/read handoff and I7 legacy cleanup; locally completed I8 unified expansion and I9 graph/shared-work/definition consolidation; I10 completed for the approved PostgreSQL-only session scope; former I6 is superseded into I5.

## Planning Map

[Migration plans](migrations/README.md) track retained-state transitions and
cutover independently of implementation increments. Follow the
[migration plan standard](governance/002-migration-plan-standard.md) and use the
[numbered template](governance/003-migration-plan-template.md). MIG-001 (MinIO to
RustFS), MIG-002 (Spring Boot 4.1) and MIG-003 (Kafka broker upgrade) are proposed
and unscheduled. [pgJDBC assessment](migrations/002-spring-boot-4-1-upgrade.md#independent-pgjdbc-security-assessment)
is an independent security maintenance priority; no runtime change is authorized.

[Indicators Correctness, Scale and Query](plans/032-indicators-correctness-scale-and-query.md)
defines approval-gated replay and cache increments that can run in parallel.
Backfill optimization follows replay. Multi-replica verification is tracked
in [TD-011](technical-debt/011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale).

[Market Waves and Technical Setups](plans/031-market-waves-and-technical-setups.md)
is an unscheduled research proposal that starts with offline market structure,
then entry setups and evaluation. Market Wave remains optional context. Its
[existing plan coverage](plans/031-market-waves-and-technical-setups.md#existing-plan-coverage-and-remaining-work)
maps the work to Plans 007, 030 and 032.

Use the [delivery identifier convention](governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans)
to distinguish workstream IDs, numbered documents and historical records.

Use planning documents in this order:

1. [Canonical roadmap](plans/roadmap/README.md) for the compact phase view and [increment registry](plans/roadmap/implementation-increments.md) for current status, dependencies, and execution order; use [ReleaseNotes.md](../ReleaseNotes.md) for historical evidence and the [pre-roadmap baseline](plans/roadmap/pre-roadmap-capability-baseline.md) for inherited features.
2. A focused or supporting execution plan under `docs/plans/` when the roadmap delegates a bounded delivery sequence.
3. The numbered order in `docs/plans/` for phase-local design, implementation, progress, and verification detail; these plans do not override roadmap status or sequencing.
4. A technical-debt document under `docs/technical-debt/` for a deferred, explicitly scoped follow-up; it is not independently scheduled unless linked from an active increment.

Compatibility indexes and superseded plans remain only as navigation aids and must point to their canonical owner.

### Roadmap Supporting Plans

- [Backend/Core Stabilization](plans/001-backend-core-stabilization.md) — Phase 1 detail.
- [Cross-Service Proto3 Contracts](plans/002-cross-service-protobuf-contracts.md) — Phase 2 detail.
- [Dataset Metadata Manifest](plans/003-dataset-metadata-manifest.md) — Phase 3 detail, including the former detailed plan.
- [Parquet Date Normalization](plans/004-parquet-date-normalization-increment.md) — Phase 3 increment record.
- [Job Dependency Guard](plans/005-job-dependency-guard.md) — Phase 4 detail, including the former detailed plan.
- [Job Dependency Guard Progress](plans/006-job-dependency-guard-progress.md) — Phase 4 historical progress record.
- [Portable Docker Deployment](plans/007-portable-docker-deployment.md#track-b-single-host-docker) — Track B single-host stack and operation instructions.
- [Omni Metadata and Console Execution Plan](plans/008-omni-metadata-console-dashboard-execution-plan.md) — deferred Phase 6 execution record.
- [Dataset-Component Market Dashboard](plans/009-dataset-component-market-dashboard.md) — deferred Phase 6 dashboard debt.
- [Telegram Multi-Channel](plans/010-telegram-multi-channel.md) — Phase 8 routing detail.
- [Telegram Notification Format Modernization](plans/011-telegram-notification-format-modernization.md) — Phase 8 presentation detail.
- [Confirmed Trend Equals MVP](plans/012-confirmed-trend-equals-mvp.md) — Phase 8 combined-signal detail.
- [Intraday EOD](plans/013-intraday-eod.md) — active bounded P9-I1 VCI normalized-trade implementation for HOSE/HNX/UPCOM; later bars/features remain deferred.
- [Realtime Per-Tick](plans/014-realtime-per-tick.md) — bounded Phase 10 contract and finite archive/rebuild evidence plus the blocked VCI provider evidence matrix and historical live-collector proposal, now deferred under TD-011.
- [Polyglot Correlation and Structured Logging](plans/024-polyglot-correlation-structured-logging.md) — deferred Phase 11 design; historical dependencies are retained, owner reactivation is required.
- [Concurrent Workers and Writer Batching](plans/027-concurrent-workers-and-writer-batching.md) — deferred Phase 12 detail; capacity work requires measured baseline and owner reactivation.
- [Operator Trust Console](plans/029-operator-trust-console.md) — Phase 13 UI owner; JobRun-specific graph presentation consumes P14-I5 evidence and read-model handoff.
- [Static Graph & DispatchPlanner](plans/030-static-graph-dispatch-planner.md) — P14-I1 topology, I2 static contract, I3 durable JobRun preparation, I4 guarded outbox admission, consolidated I5 diagnostics/read handoff and I7 legacy cleanup, followed by locally completed I8 expansion and I9 graph/shared-work/definition consolidation, with I10 completed for the approved PostgreSQL-only session scope. [I11/I12](plans/030-static-graph-dispatch-planner.md#eod-listing-history-follow-up) plan listing history and covered EOD backfill.

### Proposed, Historical, and Compatibility Plans

- [Cross-Service Observability Correlation](plans/015-cross-service-observability-correlation.md) — superseded historical design; Plan 024 and Phase 11 are canonical.
- [Shared API Contract and Unified OpenAPI](plans/016-shared-api-contract-and-unified-openapi.md) — deferred developer-platform debt.
- [Global Dataset Metadata Refactor](plans/017-global-dataset-metadata-refactor.md) — implemented historical migration plan.
- [Omni Console / Parquet Viewer](plans/018-internal-tools-parquet-viewer.md) — Phase 6 compatibility pointer with the former detailed pointer merged in.
- [Consolidated Numbered Implementation Phases](plans/019-consolidated-numbered-implementation-phases.md) — compatibility roadmap index.
- [Next Phase Implementation Plan](plans/020-next-phase-implementation-plan.md) — superseded compatibility document.
- [Notification Outbox and Durable Delivery](plans/022-notification-outbox.md) — active P8-I5 supporting detail for separate scheduler/notification outboxes and durable Telegram delivery; canonical scheduling remains in the roadmap registry.
- [Polycheck Adoption for Omni](plans/025-polycheck-adoption.md) — deferred generic repository-readiness CLI adoption with Nx as the first adapter.
- [ContractKit Adoption for Omni](plans/026-contractkit-adoption.md) — deferred generic contract-lifecycle adoption with Buf as the Protobuf engine and Karapace optional.
- [Reusable Date-Range Job Backfill](plans/028-reusable-date-range-backfill.md) — REVIEW REQUIRED / ON HOLD. Topology discovery can reuse P14-I1; future dated runtime preparation must reuse the accepted I2 path contract, I3 JobRun boundary and I4 guarded admission. No backfill rollout or persisted dependency graph is approved.

### References and Technical Debt

- [Planned Field and DTO Impact Inventory](reference/002-planned-field-dto-impact.md) — field/DTO ownership, impact, behavior changes and bounded delivery tasks; candidate names remain explicit.

- [Algorithm Feature Catalog](reference/001-algorithm-feature-catalog.md)
- [P3-I5 Metadata Reconciliation Technical Debt](technical-debt/001-p3-i5-metadata-reconciliation.md)
- [Telegram Notification Deduplication Technical Debt](technical-debt/002-telegram-notification-deduplication.md) — retained cooldown-specific follow-ups; active durable delivery is P8-I5.
- [Temporary System Operator UUID Technical Debt](technical-debt/003-system-operator-uuid.md)
- [Post-MVP Roadmap Work](technical-debt/004-post-mvp-roadmap-work.md) — deferred scope that must not block the active MVP, including production logging hardening.
- [Python Kafka Worker Throughput and Offset Safety](technical-debt/009-python-kafka-worker-throughput-and-offset-safety.md) — open offset-safety debt plus deferred capacity work; confirmed correctness fixes can be promoted separately.
- [Java Static Analysis and Sonar Quality Gate](technical-debt/015-java-static-analysis-and-sonar-quality-gate.md) — confirmed Java warning inventory and missing repository-declared Sonar tooling; no Sonar pass is claimed.
- [Cloudflare-first low-cost deployment decision](deployment/002-cloudflare-low-cost-deployment.md)

## Canonical Documents

| Topic                     | Canonical document                                                                               | Source of truth                                    |
| ------------------------- | ------------------------------------------------------------------------------------------------ | -------------------------------------------------- |
| Documentation inventory   | [Numbered documentation registry](INDEX.md)                                                      | Markdown files under `docs/`                       |
| System boundaries         | [architecture/001-system-overview.md](architecture/001-system-overview.md)                       | `apps/` and `libs/`                                |
| Developer navigation      | [development/001-where-to-change.md](development/001-where-to-change.md)                         | Current project layout                             |
| Kafka topics/contracts    | [data/001-kafka-contracts.md](data/001-kafka-contracts.md)                                       | topic config + `libs/contracts/proto`              |
| Parquet datasets/paths    | [data/002-data-lake.md](data/002-data-lake.md)                                                   | `configs/shared/s3-paths.yaml` + PostgreSQL proofs |
| Database domains          | [data/003-database.md](data/003-database.md)                                                     | `database/migrations`                              |
| Architecture decisions    | [ADR registry](adr/README.md)                                                                    | Numbered accepted ADR files                        |
| Implementation-plan rules | [governance/001-implementation-plan-standard.md](governance/001-implementation-plan-standard.md) | Repository planning policy                         |

## Documentation Rules

JobRun planner activation/rollback and lease/configuration safety are described in
[deployment/004-job-run-admission-rollout.md](deployment/004-job-run-admission-rollout.md).

- Prefer Mermaid diagrams/tables over long prose.
- Keep one canonical document per concept.
- Do not duplicate Kafka topic or S3 path details outside canonical data docs.
- Flow changes update the matching numbered document under `flows/`.
- Kafka/contract changes update `data/001-kafka-contracts.md` and the canonical proto definitions.
- Storage/manifest changes update `data/002-data-lake.md`.
- Service responsibility changes update the related service README.
- Every implementation plan follows `governance/001-implementation-plan-standard.md`.
- Every migration plan follows `governance/002-migration-plan-standard.md`;
  its lifecycle and retained-operation authorization are independent of roadmap status.
- Register every non-ADR content document under `docs/` in `INDEX.md`; keep architecture decisions in `adr/README.md`.
- Restart numbering at `001` in each subject folder, match registry entries to their `NNN-` filename prefixes, and never reuse assigned numbers within a folder.
- Architecture/contract/workflow changes must review `AGENTS.md`, `CLAUDE.md` and the relevant shared skills so coding-agent guidance stays aligned with the codebase.

## Technical-debt priority and review

[Reviewed debt index](technical-debt/README.md) distinguishes correctness, measured performance, historical closure and deferred features. [Mermaid priority source](technical-debt/priority-order.md) shows conditional priority lanes. [TD-011](technical-debt/011-deferred-observability-capacity-and-realtime.md) records P10/P11/P12 follow-up deferral. [TD-012](technical-debt/012-static-dag-dispatch-planner.md) retains Plan 030 deferred extensions. [TD-013](technical-debt/013-legacy-dependency-guard-residue.md) keeps optional guard cleanup outside P14. [TD-014](technical-debt/014-dependency-aware-dispatch-verification-residue.md) preserves superseded P4-I3 evidence; P14-I4 owns final integrated safety proof. [TD-015](technical-debt/015-java-static-analysis-and-sonar-quality-gate.md) records Java quality/tooling debt. [TD-017](technical-debt/017-manual-request-rejection-audit.md) records owner-accepted deferral of operator job triggering and rejected-request audit for current I3.d. Source-local TODOs do not change runtime behavior.

Standalone Markdown diagrams share the roadmap's visual style: [roadmap.md](plans/roadmap/roadmap.md) and [priority-order.md](technical-debt/priority-order.md).
