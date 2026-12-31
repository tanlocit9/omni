# ADR-008: Platform-owned PostgreSQL Output Readiness via Kafka

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

November 20 runtime evidence: [physical baseline maintenance](../references/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance)
verified 2,748/2,748 existing EOD/Indicators/Signals containers, preserving logical
proofs. Earlier three-head counts are dated pilot evidence. This changes no ADR
decision and does not establish fleet recovery, schedule activation or full DAG-10
acceptance. Business retry evidence remains separate from physical pinning.

November 18 owner scope amendment: [TD-020](../technical-debt/020-session-runtime-operations.md)
defers fleet-wide continuous rollout/recovery qualification and 12-hour
reconciliation activation while Omni runs by session. These are nonblocking for
current DAG-10; affected-scope proof/byte validation, write safety and bounded recovery
remain. This supersedes earlier broad operational requirements, not their evidence.

November 18 retained evidence: [MBB Signals and reader/repair checkpoint](../references/020-i10-postgres-only-cutover.md#november-18-retained-signals-and-readerrepair-checkpoint)
passes without JSON fallback. Read-only reconciliation matches 59 partitions;
only three have physical heads. This does not establish complete write safety,
global rollout/recovery, 12-hour activation or owner acceptance. DAG-10 is in_progress.

November 16 owner amendment: [PostgreSQL-only reader defaults and legacy retirement](../references/020-i10-postgres-only-cutover.md)
replace JSON/shadow parity with authoritative work/attempt/version, byte and
no-fallback verification. V27 supplies existing Modulith JPA tables. The local
retained three-partition probe passes after retiring the global JSON key;
full-inventory rollout, reconciliation/recovery and owner acceptance remain open.
Older dated manifest-default/cutover prerequisites below are historical where
they require retaining or comparing the retired JSON authority.

November 11 frozen-proof amendment: owner-approved V26 READY promotion history
allows exact VERSIONED attempt lookup after refresh. Only actual READY promotion
creates this immutable evidence; registration/SUCCESS alone remains insufficient.
Current discovery and mutable CANONICAL boundaries are preserved. See
[scope and evidence](../references/019-i10-review-20261111.md).

November 11 terminal-replay amendment: [validated terminal VERSIONED completion](../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11)
keeps the first accepted result. Same-output SUCCESS replay is a no-op; conflicting
SUCCESS or late FAILED output is durably audited before ACK. Malformed/foreign and
legacy records retain strict handling. This exception does not replace READY checks,
activate watchdogs or authorize accepting a different output version.

Owner amendment 2026-11-11: [TD-018](../technical-debt/018-execution-watchdog-observation.md)
defers automatic expiry/watchdog during observation; keep its flag false. Completion
evidence, terminal-state immutability and safe READY/reader cutover remain required.
Historical watchdog timing requirements below are not current DAG-10 completion gates.

Owner amendment (2026-11-10): [one worker completion](../references/018-i10-worker-completion.md)
carries terminal status and validated output evidence for newly declared work.
Platform commits registration, status and eligible READY together. This removes
the new-command cross-topic join, not the existing backlog/late-writer gates.

Owner-scoped operational exception (2026-11-05): [Indicators sector/date
backfill](../references/009-indicators-backfill.md) may explicitly enroll and promote
its accepted work while global realtime readiness flags remain off. It retains
registration plus SUCCESS, frozen inputs, private work readers and the exclusive
legacy-writer window. This does not authorize global reader cutover or waive the
coordinated rollout requirements below.

Owner scoped-data amendment (2026-11-03): READY covers exact registered work rows
already present in canonical Parquet, not the whole file. Additive workScope and
row-based versions preserve unrelated days/symbols; new enrollment does not require
whole-file snapshots. Frozen approvals remain provenance, separate from perpetual
freshness. See the current identity handoff for compatibility and cutover gates.

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. The DAG-10 migration sequence and the private work lookup
are documented in the [current identity handoff](../references/007-p14-i10-work-identity.md). DAG-10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

Owner amendment (2026-11-02): immutable output byte snapshots are approved inside
existing workers, with configured physical version addresses and canonical
logical dataVersion semantics. No new writer service or durable worker recovery
subsystem is approved; recovery is deferred. Snapshot source is opt-in;
this does not establish READY, activate a reader cutover, or prove storage-level
write exclusion. Durable Platform status/registration correlation remains in scope.

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

## Status

Accepted on 2026-10-30, as amended above. PostgreSQL is the readiness authority
for active readers. Legacy JSON and shadow modes are retired.
See [DAG-10 plan and acceptance](../plans/DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog).

## Context

Periodic global manifest discovery delays availability after atomic work completes.
Exact work/date coverage is easier to query as indexed operational rows. Direct
worker database writes would violate ADR-004 and couple analytical workers to the
Platform schema. The future writer needs the same registration boundary after
batching output writes, without becoming the owner of Platform database access.

## Decision

Owner physical-safety amendment (2026-11-09): approve an opt-in backend-version
coordinate, frozen accepted merge bases and exact-version readers at existing
logical paths. Timeout replacement is allowed only for two versioned contracts;
legacy uncertainty remains fenced. Historical pinning adds no work READY or
producer provenance. See [protocol and rollout](../references/017-i10-versioned-storage.md).
This records the approved design, not retained-environment cutover evidence.

Owner amendment (2026-11-02): historical baselines may retain NULL producer
provenance when unknown, without synthetic executions/attempts. They require
validated immutable bytes/schema/actual dates/lineage, unchanged generation fencing
and drained/resolved writer ownership. Registered READY pointers always take
precedence. See [source and operational limits](../references/006-p14-i10-ready-integration.md).

Producers write and validate Parquet. Newly declared work uses one worker
completion containing terminal status and validated output evidence. Platform
validates the declaration and commits SUCCESS, registration and eligible READY
transactionally. Older commands keep the registration/status streams and
correlation rules in the [compatibility contract](../references/018-i10-worker-completion.md).
Readers use authenticated PostgreSQL-backed APIs and exact approved work proofs.
Preserve schema/statistics, coverage, versions and lineage. Keep physical paths out
of business messages. A broker ACK does not establish READY.

Active SYNC_METADATA reconciles registered PostgreSQL outputs. TD-020 defers the
12-hour schedule, and TD-018 defers automatic watchdog expiry.

A future writer must preserve validated output evidence after durable physical batches. Atomic
work, output writeKey, intentId and registration identity remain separate. This
ADR does not authorize WRK implementation or activate concurrency.

## Consequences and compatibility

- This replaces JSON readiness authority under ADR-003 for active
  PostgreSQL-backed outputs. Analytical bytes remain in Parquet object storage.
- ADR-004 remains intact: Python services use Kafka/API, never direct Platform DB.
- Failure preserves the last validated READY pointer. No silent mixed DB/manifest
  authority or fallback to stale JSON is permitted after cutover.
- PostgreSQL/Kafka/MinIO are not one transaction. Idempotency, replay, pending
  completion and reconciliation must cover each durability gap.
- DB attempt fencing does not prevent a stale worker from changing mutable MinIO
  bytes. Exact-byte validation plus proven write exclusion/version addressability
  is a cutover gate; timeout or two stable scans cannot establish worker termination.
- Session operation requires matched services, affected-scope proof and byte
  validation, write safety and bounded recovery. The increment registry and
  dated evidence record implementation acceptance separately.

## Reserved identity and query-trace extension

Keep canonical atomicWorkId end to end and atomicAttemptId/executionId per attempt;
persist output-version provenance for all contributing works. Existing workIdentity
is a storage alias, not a new identity. Reserve optional diagnostic traceContext and
future durable queryId-level snapshots of actually read versions linked to producing
work/attempts. Trace/query context never changes work/output/version identity. Future
shared-work/batch spans need multiple links, not a substituted single request root.
This reserves contracts only: no tracing SDK, exporter, query schema or collector is
implemented or required to close DAG-10. See the DAG-10 plan for exact source-name mapping.
