# WRK · Single-Instance Concurrent Workers and Writer Batching

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

## Writer review TODOs from DAG-10 — 2026-11-04

Before owner-approved WRK-04 activation, apply the
[DAG-10 writer checklist](../../references/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04):
model-aware signal coordinates, all-member preflight before the first canonical
mutation, bounded row/input/wire evidence, durable replay across copy/read-back/
registration/status failures, offset safety and stale-writer exclusion. Exercise
the resulting READY union and catalog timestamp/null semantics through Query.
The DAG-10 fixes do not implement batching, paging, durable recovery or a writer
service; WRK remains deferred and owner-gated. Earlier DAG-10 planning notes below
are historical for the source now described in that handoff.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

Identity/trace extension (plan only): retain canonical atomicWorkId and atomicAttemptId per intent, output and registration member. Preserve multi-work output provenance and reserve optional diagnostic traceContext/multiple links across batches; never replace member identity with a batch ID. Query-level trace snapshots will link actual input dataVersion to producer provenance. No tracing runtime or WRK activation is added.
See [identity and query tracing reservation](../DAG-dispatch-and-listings/design.md#end-to-end-work-identity-and-reserved-query-tracing).

Planned DAG-10 adds a metadata-registration topic and a Platform consumer accepting bounded arrays. Workers emit only after durable output writes; Platform owns PostgreSQL readiness and gates completion on registration plus status. Future writer reuses that array contract after compatible output batches, preserving every execution/work identity and intent offset boundary. This does not reactivate WRK or give writer/worker database access.
See [DAG-10 scope and acceptance](../DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog).

Sector Transition outcomes correction — 2026-10-30: Sector Transition now preserves sequential prediction/outcome identities and scans historical origins T as of work day D. Future writer receives the unchanged GLOBAL atomic work for D plus result rows keyed by their original T; work day is not the output row key. Read/merge/write checks are not distributed exclusion or a multi-object transaction. WRK remains deferred.
See [source, impact matrix and local handoff](../DAG-dispatch-and-listings/design.md#sector-transition-outcomes-as-of-correction--2026-10-30).

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Original DAG registration (superseded by current status above): DAG-08 and DAG-09 were
registered pending after completed DAG-07, with DAG-09.a/b/c internal checkpoints.
Reuse atomic work/execution envelope, accepted parameter snapshots, validation
and storage/status helpers. Result + work identity reaches writer through a
future durable operation intent; output writeKey and deterministic intentId stay
separate. Writer does not resolve graph or expand; actual handoff/offset loops
remain deferred WRK work. This is no implementation or readiness/version-safety PASS.
See [current handoff](../DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

## DAG-09 checkpoint and result-handoff alignment — 2026-10-28

DAG-09 is split into sequential internal checkpoints: DAG-09.a graph-driven expansion,
DAG-09.b shared ancestor work, DAG-09.c definition consolidation with history/offset/
migration/diagnostics/rollback evidence. These are not new registry IDs and do not
change DAG-09 status or activate WRK.

Future consumers send computed result plus unchanged atomic work identity to the
writer: JobType, typed workKey, businessDate, canonical effective parameters and
execution correlation. Add operation, logical output/row identity, deterministic
intentId and result or a validated durable logical candidate reference. Keep
physical paths out of business routing and retain execution attribution.

Writer validates the intent, derives output writeKey and buffers only compatible
operations; it does not resolve static graph or expand work. One work can emit
multiple operations/outputs; several works or JobTypes can share a writeKey.
Conflicting results under one intentId require explicit rejection/conflict handling.
All required outputs must be durable before individual terminal SUCCESS.

Current terminal-status commit loop is not the future durable-intent handoff loop.
Preserve source-after-intent and writer-after-output/status commit boundaries.
No implementation, new test/coverage PASS, version-binding solution or default
activation is claimed. See [DAG-09 checkpoints and handoff](../DAG-dispatch-and-listings/design.md#dag-09-checkpoints-and-writer-result-handoff--2026-10-28).

## DAG expansion reuse boundary — 2026-10-28

DAG-08 common atomic expansion precedes DAG-09 graph-driven ancestors/shared work and
definition consolidation. Definitions remain configuration; full cron/definition
removal is outside scope. DAG-08/DAG-09 pending and WRK/writer deferred.

Reuse DAG-08 execution/work envelope, businessDate, resolved parameter snapshots,
validation/canonicalization fixtures and logical output references. Reuse current
py-common storage/path builders, JobStatusPublisher and Kafka lifecycle.
Java SafeWriteIntent supplies mechanics semantics, not a Python writer service.

Work dedup, logical output writeKey and operation intentId remain distinct.
Symbols/dates and SYNC_SIGNALS/EVALUATE_SIGNALS can mutate the same strategy/
timeframe/exchange history. JobType selects policy but is not a sufficient buffer/
exclusion key. One work may emit several operations/outputs; equal keys do not
prove batch compatibility. Preserve ordering/transition/notification semantics.

Current consume_job_records requires acknowledged terminal status before commit;
do not reuse unchanged for compute-to-intent handoff. Preserve two offset boundaries:
source after durable intent acknowledgement (or authoritative error), writer after
outputs plus per-child terminal status. RAM admission is not durable handoff/SUCCESS.
intentId remains immutable execution/operation/logical row-output/schema-model
identity; exact envelope/hash still to freeze. No writer or concurrency activation.
Version binding remains unresolved separately; signal batching and ancestor dedup
do not solve EOD/indicator approved-version or metadata/bytes races.
See [DAG reuse matrix](../DAG-dispatch-and-listings/design.md#writer-reuse-and-separation).

## Current scheduling override — 2026-10-07

This plan is retained design/historical evidence, deferred under [TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md). It is not an automatic next phase. The canonical registry preserves implementation/evidence states but requires owner reactivation. Delivery/dependency wording below is historical proposal context, not authorization to start. Correctness/offset/provider risks remain separately eligible focused fixes; do not require a full logging rollout before data-loss remediation.

Status: Deferred supporting design. The [increment registry](../registry.md) owns scheduling. The full WRK sequence retains LOG-05 and OPS-01 dependencies and requires owner reactivation. The December 6 Ingestor baseline below records a bounded change already merged.

### December 6 Ingestor concurrency baseline

[PR #41](https://github.com/tanlocit9/omni/pull/41), merged as `1358256`,
gives one Ingestor process two sequential consumer loops that overlap with
each other. One consumes Symbols; the other serializes EOD and Intraday EOD.
Both retain the `omni-ingestor-sync-jobs` group and partition-specific commit
after terminal acknowledgment. A failed loop cancels its sibling and the
existing supervisor restarts the cleaned-up session. The topology is scoped to
one replica. It has no new worker pool, topic, group, or writer service.

Focused local tests demonstrated Symbols progress while price work waits,
failure propagation, sibling cancellation and no command commit before the
terminal acknowledgment. The Ingestor routing module measured 96.03% line /
95.45% branch coverage in the focused run. The DAG registered-chain fixture
also passed with disposable Kafka, PostgreSQL and MinIO. Its fixture uses the
same two-consumer topology and verifies chain completion; the focused worker
test verifies overlap. Capture separate Symbols and price cohorts in the
future OPS-01/WRK-01 baseline; offset and lag observations keep topic/partition
identity despite the shared group. WRK-01/WRK-02 remain pending for broader
rebalance/replay evidence, measured capacity, provider and object-write safety,
and owner reactivation. The main-head [CI run](https://github.com/tanlocit9/omni/actions/runs/47560925107)
failed at affected formatting before its Java/Python jobs.

### Indicator runtime pilot

Analyzer has an opt-in width of 1–4 through `INDICATOR_KAFKA_CONCURRENCY`;
the default is 1. For a single Analyzer instance, the concurrent path fetches a
bounded batch and groups enrolled `VERSIONED` commands by the handler's
canonical output path. Same-file records remain ordered and the existing
PostgreSQL/MinIO completion and lineage checks apply. Batches containing legacy
or unclassifiable commands retain sequential execution and per-record commits.

Concurrent batches advance Kafka offsets only after the whole fetched batch
has acknowledged terminal results. A failed acknowledgment may replay successful
siblings. A rebalance or shutdown stops admission, drains started handlers and
leaves the affected batch uncommitted. The configuration adds no Kafka topic,
group or payload field. The production change is limited to Analyzer and shared
Kafka helpers. Platform's change is a test entry point. Ingestor keeps its
existing worker loops, and Query Service and Console continue to read the same
READY data. The pilot uses existing dataset ownership, PostgreSQL schema,
MinIO paths and Analyzer environment loading.

Run `nx run platform:test-indicator-runtime` for a disposable run that exercises
the real Analyzer worker and checks simultaneous work on four distinct Indicator
files through committed PostgreSQL READY. The runtime pilot is a bounded source
slice of WRK-02. The broader WRK gates still apply to rollout, replica
increases, representative capacity, broker failure and writer batching.

## Goal

Drain the large daily/EOD Kafka fan-out with bounded concurrent processing while keeping command offsets, per-child terminal status, MinIO writes, parent aggregation, and signal notifications correct. Share the Python writer interface across eligible producers without making the parent execution ID a write lock.

## Outcome

One Ingestor instance, one Analyzer instance, and **one independent Python writer service instance** support explicitly configured, bounded in-flight work. Analyzer computes signal candidates concurrently and hands compatible results to a dedicated Kafka write-intent topic. The writer service uses shared `py-common` Kafka, status, and storage abstractions, buffers by logical `writeKey`, applies ordered transitions to one in-memory history snapshot, and performs a bounded physical write batch. Each child receives its own authoritative status after output succeeds. Kafka is the durable handoff; the writer's bounded in-memory batch is working state, not another persistent queue. Redis is unnecessary while writer replicas remain at one.

## Eligibility and implementation increments

- **WRK-01 — offset safety and capacity baseline:** After LOG-05 and completed OPS-01, extend the truthful stage baseline with offset-safety evidence and complete representative cohorts by topic/group/job type and stage (provider, compute, lock wait, storage, status, Platform aggregation). Explicitly disable auto-commit on affected Python command consumers. Commit only the contiguous completed prefix per Kafka partition after successful output and terminal-status publication. Define processing failure, status-publish failure, retry/backoff, shutdown, and rebalance behavior before allowing parallel work. WRK consumes OPS-01 evidence; it must not recreate competing stage semantics or treat legacy `RUNNING` rows as active processing.
- **WRK-02 — policy and independent-output concurrency:** Implement a code-owned job-type policy with `writeMode` (`SINGLE` or `BATCH`), a logical `writeKey` resolver, compatible operation type, and safe concurrency defaults. Keep dependency eligibility separate from writer ownership and retain mutable job parameters in `configJson`. Snapshot resolved routing fields in command payloads via coordinated Java producer/Python consumer updates. Introduce bounded per-service/per-job admission and explicit provider/storage budgets; pilot only jobs with independent output objects. Default concurrency to one until an override is measured and verified.
- **WRK-03 — Platform bulk status application:** Keep the existing one-status-per-child Kafka payload. Make `JobStatusConsumer` consume bounded batches of records and add `JobService.applyStatuses` that validates each child against persisted execution/work identity, applies changed child rows, groups by persisted parent ID, then locks and aggregates each affected parent once per partition-scoped ordered sub-batch. Sort parent lock acquisition deterministically; preserve duplicate terminal records as successful idempotent no-ops, reject non-terminal regressions according to the documented transition policy, and preserve exactly one parent terminal transition/notification plus standalone execution handling. Classify undecodable payloads, malformed identities, unknown executions, mismatched work identities, and unsupported statuses or metadata as typed non-retryable failures rather than successful returns. Process each partition sub-batch in one database transaction; acknowledge only that partition's contiguous successfully applied prefix after its transaction commits. A failure rolls back that partition sub-batch, identifies and reports the failing record, pauses admission for that partition immediately, and alerts an operator; never process or commit past the failing offset, while independently committed sub-batches from unrelated partitions may continue. The consumer owns pause/resume through partition assignment callbacks: revocation clears only local assignment state, reassignment or restart retries the still-uncommitted record once and re-pauses on the same typed failure. Recovery requires an authenticated, audited operator decision: deploy a compatibility/data correction and retry, or explicitly discard the immutable record by committing exactly its next offset with source coordinates, safe error code, actor, reason, and timestamp recorded before resuming. This narrow break-glass discard is never automatic and cannot advance over more than the reviewed failing record. Valid rows from any previously committed prefix and duplicate terminal transitions remain idempotent on replay. A durable DLT envelope, retention, payload-preserving replay tooling, and repository-wide poison-record policy are deferred to [technical debt 010](../../technical-debt/010-kafka-poison-record-and-dead-letter-policy.md) and are not a WRK-03 completion gate. Benchmark database write count, parent-lock time, status lag and notification equivalence against the single-record path.
- **WRK-04 — independent Python signal writer service:** Add a separate Nx service (proposed `apps/dataset-writer`) using shared `py-common` Kafka/status/MinIO abstractions. Analyzer emits an immutable, validated signal write intent to a new Kafka topic keyed by logical `strategy + timeframe + exchange`; writer consumes the topic in one group and is the only mutator of that signal history/current projection. `SYNC_SIGNALS` submits a computed candidate, while `EVALUATE_SIGNALS` submits a typed evaluation operation that the writer executes under the same key; only mutually compatible upserts share one physical write batch. Apply transitions against the evolving in-memory snapshot in queue order so `previousSignal`, `signalChanged`, revision, `newSignalDate`, current projection and notifications keep their current semantics. If that cannot be proved, retain single-operation writes for affected signal paths until resolved. Flush on count, wait time or bounded-memory pressure based on baseline evidence.

The write-intent topic is a durable transport boundary, not a second database. The writer still publishes individual child status records; Platform batches their consumption and database application, so the status wire payload remains unchanged. The Analyzer command offset may advance only after Kafka acknowledges the validated intent; if compute fails before intent publication, publish its authoritative failure status before committing. If source Kafka and intent Kafka are one cluster, evaluate a transactional consume-produce offset handoff; otherwise use at-least-once with deterministic intent identity and idempotent replay. The writer holds its own intent offsets until MinIO publication and per-child terminal-status publication complete. Its RAM buffer is disposable after restart.

## Processing and commit contract

1. Decode a source command with `executionId`, `parentExecutionId`, work identity, resolved routing and LOG correlation headers. For `BATCH` output, emit a versioned, validated write intent carrying logical dataset/partition identity, operation, deterministic `intentId`, candidate/reference, execution identity and diagnostic headers. Derive `intentId` from immutable operation identity such as `executionId + operation + logical row/output identity + schema/model version`; the exact canonical serialization and hash/version belong to the write-intent contract. Preserve `correlationId` and `requestId` only as diagnostic traceability values: they must never become ownership, idempotency or deduplication keys. Do not put physical MinIO paths into business payloads. Writer derives the canonical path and rejects unsupported mode/key/operation combinations.
2. Analyzer admits compute only within bounded global/job limits; writer admits intents within its own storage and per-key limits. A physical batch may contain children from different parents; it cannot combine incompatible operations or unrelated logical outputs. Both `SYNC_SIGNALS` and `EVALUATE_SIGNALS` for one history key must pass through the same writer service.
3. Track two offset boundaries: source command is safe after an acknowledged durable intent (or a completed error status), while writer intent is safe only after its MinIO outputs and terminal status publication. Keep per-record topic/partition/offset and execution identity through both boundaries; commit only a contiguous completed prefix per partition. Apply deterministic idempotent upserts to survive duplicate intent publication and writer replay. If storage succeeds but status publication fails, do not mark the intent complete.
4. Publish status per child only after all outputs belonging to that child have been validated and written. Preserve Platform's authoritative parent aggregation and avoid publishing a parent terminal status from the writer.
5. On both consumers, commit only the contiguous completed offset prefix for each partition. Pause admission under backpressure; on shutdown or partition revocation stop admission and drain within a bounded deadline, otherwise leave unfinished offsets uncommitted. Acknowledgment of an in-memory batch never commits a writer intent.
6. WRK-03 addresses the known full-child scan and parent lock per status: split each poll into ordered partition sub-batches, apply each sub-batch in one database transaction, group changed children by persisted parent, and aggregate each parent once within that transaction. Acknowledge only each partition's contiguous committed prefix. Do not process or acknowledge later same-partition offsets after a typed non-retryable failure; pause that partition while unrelated partition sub-batches continue independently. Recovery either corrects compatibility/data and retries or uses authenticated, audited break-glass discard of exactly the reviewed failing offset before resuming. Measure lock wait, status lag and any remaining bottleneck.

The implementation must account for Kafka keys that currently identify a symbol while signal history is keyed by strategy/timeframe/exchange. Same-key routing on an existing topic alone does not serialize writers across different topics. V1 enforces shared-object serialization inside one dataset-writer process; increasing writer replicas is outside this plan.

## Job policy pilot matrix

| Job family                                                               | V1 policy                                           | Concurrency boundary                                                                         |
| ------------------------------------------------------------------------ | --------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Stock price EOD, intraday EOD, indicators, symbol features               | `SINGLE` write per command                          | Different logical objects may run concurrently; one writer per object, provider limits apply |
| Signal calculation                                                       | `BATCH` for compatible history upserts after WRK-04 | Concurrent compute, one ordered writer per shared history key                                |
| Signal outcome evaluation                                                | `SINGLE` operation through signal writer            | Serialize against signal upserts on the same history key                                     |
| Symbol snapshots, sector features, backtest, Sector Transition, metadata | `SINGLE` initially                                  | Keep one writer for each shared output; no speculative batching                              |

All throughput and batch sizes are deployment overrides, not fixed numerical promises. Review the exact producer/handler/path mapping before finalizing the registry.

## Dataset Outputs

No new analytical dataset output. Existing EOD, feature, signal history/current-signal, Sector Wave, and Sector Transition path ownership remains authoritative. For the signal history/current-signal paths, ownership of physical writes moves from Analyzer handlers to the dataset-writer service. Signal batching must preserve row identity, Parquet schema, existing read-back validation, immutable publication where used, and READY-last behavior. Physical bucket/path values are derived by the owning storage layer, not carried as business routing fields in Kafka.

## Metadata Outputs

No dataset metadata output. Preserve current manifests, `dataVersion`, lineage, and readiness semantics. A child is not terminal-successful merely because its result entered a batch.

## Algorithm Feature Outputs

No direct algorithm feature output.

## Algorithms Unlocked

No new algorithm. Existing daily/EOD, signal, sector and outcome work gains bounded throughput without changing analytical decisions.

## Contract Impact

| Area                              | Planned impact                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Kafka/service-to-service protobuf | Active command transport is JSON; add documented `writeMode`, logical `writeKey`, and operation compatibility fields where needed and define a versioned JSON write-intent topic/schema for the new service. The intent contract includes deterministic `intentId`; LOG `correlationId`/`requestId` remain diagnostic only. Inspect the active Proto3 foundation before changing it; do not assume a deferred migration is active. Java producers, Analyzer, writer, shared models, fixtures, topic config and canonical Kafka docs change together. Preserve LOG diagnostic headers. Durable DLT/replay policy remains deferred to technical debt 010. |
| Object-storage JSON manifests     | No schema change; retain validation and READY-last publication.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Storage paths/dataset ownership   | No path migration; dataset-writer becomes the sole physical writer for selected signal history/current-signal paths, using existing canonical path builders.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Public Java/Python APIs           | New internal job-type policy, shared typed write-intent validation in `py-common`, and independent Python writer service; migrate affected producers/handlers together.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Configuration/environment         | Add bounded per-service concurrency, per-job overrides, per-key buffer cap, count/time flush triggers, processing/shutdown limits, and explicit commit policy with safe defaults.                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

## Out of scope and High Availability notes

No Redis lease, distributed lock, multiple Analyzer/Ingestor/writer replicas, cross-instance write ownership, dedicated Rust writer, provider-rate-limit bypass, historical command replay, or ad hoc rewrites of `RUNNING` rows. The [High Availability Notes](../../operations/003-high-availability-notes.md) define the separate multi-instance promotion gate, including stale-writer protection after rebalance.

## Verification

The opt-in `nx run platform:test-indicator-benchmark` target uses the existing
DAG disposable Kafka, PostgreSQL and MinIO fixture. It warms four Indicator
files and then repeats the same symbol/date workload at widths 1, 2 and 4.
It records submit-to-EOD-READY, Indicator cohort processing and
submit-to-goal-terminal timings in
`apps/core/build/reports/indicator-benchmark.json`. A same-file case injects a
failure before one day's write and verifies that retry preserves the other day
and exact EOD lineage.

December 6 local fixture observation, two measured runs per width:

| Width | Mean submit → EOD READY | Mean Indicator cohort | Mean goal | Goal reduction vs width 1 |
| ----- | ----------------------: | --------------------: | --------: | ------------------------: |
| 1     |                  2.34 s |                2.11 s |    4.75 s |                        0% |
| 2     |                  2.24 s |                1.86 s |    4.42 s |                      6.8% |
| 4     |                  2.31 s |                1.82 s |    4.39 s |                      7.5% |

The same-file fixture observed at most one active handler. The accepted first
day's Parquet row hash and EOD lineage survived the failed second day and retry.

The benchmark stages a bounded batch after EOD release and groups by output path.
Its timing describes this controlled fixture. The separate runtime pilot uses its
own bounded fetch loop when enabled. Rollout, broker failure and representative
capacity evidence remain governed by WRK-01 and WRK-02.

No tests, lint, build, format, load test, or runtime checks were run for this planning change. Inspect the exact Nx targets and obtain approval for a concrete command list as required by the [implementation plan standard](../../governance/001-implementation-plan-standard.md) before executing checks.

Implementation verification must cover Platform batch listener and `applyStatuses` with partition-scoped transaction/acknowledgment behavior, deterministic parent-lock ordering, duplicate-terminal no-ops, typed invalid-status failures, cross-parent and cross-partition polls, rollback without acknowledgment, partial replay and notification exactly-once transitions; affected-partition pause, assignment/revocation/restart behavior, authenticated audited resume, and continued unrelated-partition progress; shared Kafka factory manual commits; source command to write-intent acknowledgment/commit boundary; writer-intent to MinIO/status/commit boundary; deterministic `intentId` replay while preserving diagnostic `correlationId`/`requestId`; intent schema, key and header propagation; producer/consumer routing contract and legacy-record handling; per-partition out-of-order completion; failures between compute, MinIO, status and commit; restart/rebalance/shutdown; bounded in-flight and memory; same-key exclusion and incompatible-operation separation; exact signal history/current projection, `signalChanged` and notification regression; Platform parent aggregation; provider and MinIO limits; representative before/after job mix with lag, counts, duration percentiles, failures, resource use and drain time. Use applicable approved `contracts`, `py-common`, `platform`, `ingestor`, and `analyzer` Nx targets, graph impact/change detection and exact-head CI. Durable DLT envelope, retention, and general replay-platform verification remain outside WRK unless technical debt 010 is separately promoted; WRK-03 still verifies its narrow authenticated partition-resume procedure.

## Acceptance Criteria

- WRK-01 starts from completed OPS-01 stage semantics/baseline, adds offset-safety and comparable capacity evidence, and proves no affected command offset advances before output and terminal status, or an explicitly durable handoff.
- WRK-02 demonstrates bounded concurrent progress for different objects without concurrent writers to one object, with provider/storage budgets enforced.
- WRK-03 applies partition-scoped ordered groups of individual status records in one transaction per partition sub-batch, with at most one parent aggregation per affected parent per group, and preserves standalone statuses. Duplicate terminal records are successful idempotent no-ops; undecodable or identity/contract-invalid records are typed failures that roll back and pause only their partition. No offset after a failure is processed or acknowledged, and unrelated partitions continue. Tests verify retry after compatibility/data correction and authenticated audited break-glass discard of exactly one reviewed failing offset without advancing over later records. Duplicate/replayed records do not duplicate terminal notifications. A repository-wide DLT/replay platform is not required for completion.
- WRK-04 runs the independent Python dataset-writer as the only selected signal-history mutator and shows fewer physical writes for eligible shared-history cohorts while preserving exact decisions, projections, statuses and notifications. No child reports success on handoff or before physical write.
- Restart, rebalance, replay and shutdown tests preserve data and complete or replay unfinished work; no unbounded buffer or task creation occurs.
- Before/after evidence is comparable by job mix and reports Kafka lag, terminal throughput, p50/p95/p99 stage durations, failures, writer contention, MinIO/CPU/memory use and parent aggregation latency.
- All canonical contract/flow/data docs, repository guidance and CI evidence are synchronized before marking an increment complete.

## Repository Guidance Updates

At implementation, review and update `AGENTS.md`, `CLAUDE.md`, `.roo/rules/`, `docs/README.md`, `docs/architecture/flows/001-job-execution.md`, `docs/architecture/flows/003-indicator-signal.md`, `docs/contracts/001-kafka-contracts.md`, `docs/contracts/002-data-lake.md`, the new writer service README, and relevant existing service READMEs wherever their described workflow changes. This planning-only edit changes no active runtime workflow or coding rule.

## Field/DTO Inventory and Bounded Delivery — 2026-10-07

Design inventory, not a claim that fields are missing from source or already implemented. [Cross-plan register](../../references/002-planned-field-dto-impact.md) defines ADD/REUSE/SEMANTIC/DERIVED/UNRESOLVED and LOW/MEDIUM/HIGH impact. Exact names/types/nullability/defaults/transport must be reconciled with source before code or migration. Existing statuses, dependencies and owner gates remain unchanged.

| Surface                         | Field/DTO change                                                                                                                                      | Impact and behavior                                                                                                                    |
| ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Command routing                 | writeMode SINGLE/BATCH, logical writeKey snapshot; reuse configJson/executionId/parentExecutionId/work identity                                       | HIGH Java/Python contract; write ownership is distinct from dependency readiness. Exact routing types/defaults remain a contract gate. |
| Versioned write-intent DTO      | intentId, operation, logical dataset/partition/output identity, candidate/reference, execution identity, schema/model version; diagnostics in headers | HIGH new durable handoff and sole-writer ownership; exact envelope/hash/version unresolved. No physical object routing path.           |
| Platform internal API           | JobService.applyStatuses; bounded partition-scoped sub-batch and typed validation/recovery result (shape unresolved)                                  | HIGH transaction/offset behavior; status wire remains one message per child.                                                           |
| Commit/concurrency/batch policy | Explicit commit ownership, limits, drain deadlines, flush count/time/memory                                                                           | HIGH runtime behavior; serial offset safety, parallel admission and writer cutover must not be combined.                               |

Small tasks after reactivation: serial offset ownership/failure/rebalance proof → comparable baseline → bounded independent-object pilot → bulk status transaction/pause/recovery → write-intent contract → one sole-writer cutover. Preserve two commit boundaries and single-writer invariants. A focused data-loss fix may be separately promoted without full LOG/WRK rollout.

## Proposal for same-symbol backfills

The [request diagnostics](../../../database/diagnostics/requests/README.md) show eight generations
per EOD and Indicators output. The partition already includes the symbol. Start by measuring
Platform handoff before changing the writer. BFL remains on hold. This proposal does not
activate batching, additional consumers or a storage migration.

```mermaid
flowchart LR
  A[Daily work] --> B[One merge per day] --> C[Daily proof]
  D[Compatible days] --> E[Bounded range compute] --> F[Versioned merge] --> G[Verify every daily row] --> H[Daily proofs]
  H -. optional retry .-> D
```

Group contiguous trading days only when dataset, complete partition, parameters, versions,
write base and compatible input lineage agree. Start with at most eight days and cap bytes
before mutation. Split on holes, different owners or unresolved dependencies. Preserve one
atomic work ID, attempt and result per day. Never detach a shared attempt on one owner's cancel.
Indicators require approved lookback inputs for each date. Retain prior rows outside the range.

Preflight every member before writing. Freeze the base under admission and reject stale writers.
Verify the immutable version and exact rows before registration. Publish READY last for each
proven member. Persist the batch-to-attempt mapping and replay idempotently across write,
registration, status and offset failures. Retry only unresolved days after checking persisted proof.
Owner review of the multi-member protocol, worker contracts, size limits and recovery tests
precedes activation. Validate Query reads and unchanged history against daily execution.
