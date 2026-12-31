# Database

[V28 listing metadata](../../database/migrations/V28__create_reviewed_listing_timeline.sql)
stores reviewed closed and current listing evidence under one Platform security
identity. Its four tables store security identity, listing identity, import
events and dated facts. Each event retains its source, digest and unique positive
revision. The importer serializes writers with a PostgreSQL transaction advisory
lock. The resolver uses half-open coverage and revision intervals, with revision
zero representing the empty timeline before any event.
V28 creates `security_listing` and `security_listing_exchange_code_idx` directly.
Reapplying after a draft V28 rollback requires the schema and Flyway history to
be at V27. The manual drop script only removes listing objects.
Platform is the writer for all four tables. The Ingestor publisher supplies
normalized VSDC observations and reviewed evidence through the
[batch topic](001-kafka-contracts.md#topic-import-listings).
VSDC current venue/status observations, transfer effective dates, and confirmed
session boundaries each retain their own evidence. The planned DAG-12 branch will
use confirmed coverage for the requested business date.
`symbols.is_active` still serves the existing catalog consumers. DAG-12 uses the
reviewed timeline for listing eligibility, and replay of the `SYNC_SYMBOLS`
projection cannot reopen a confirmed listing period.
Retire `symbols.is_active` and `meta_json.listedDate` only after their remaining
scheduled, sector and catalog consumers and writers have migrated. Follow the
[field cleanup in DAG](../plans/DAG-dispatch-and-listings/design.md#listing-field-cleanup).

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

November 19 policy source adds `dispatchDataPolicy` in the existing one-child
atomic attempt parent execution metadata. Only guarded never-dispatched EOD
promotion may set REFRESH; publish/replay reads it without changing sealed outbox
intent or frozen lineage. No migration/table change is required. See
[policy and verification boundary](../references/013-backfill-attempt-and-data-policy.md).
Focused local policy checks pass 6/6, including PostgreSQL lock/rollback and
frozen-base regressions; full DAG-10 acceptance remains open.

[V27](../../database/migrations/V27__modulith_jpa_event_publications.sql) adds
event_publication and event_publication_archive for the existing Spring Modulith
2.0.1 JPA registry. Active/archive fields include status, completion attempts and
timestamps, and serialized_event uses TEXT. Flyway owns these tables; Hibernate
DDL updates are not used. Strict full-Platform validation and a retained V26 -> V27
upgrade pass locally; see [source and evidence](../references/020-i10-postgres-only-cutover.md).
No DAG-10 contract, registration, work identity or physical baseline row is rewritten.

V26 also records immutable output_work_ready_history for actual VERSIONED work
promotions and exposes output_work_ready_attempt_catalog for exact frozen-attempt
reads after a refresh. It preserves latest/current discovery and creates no history
from registration/SUCCESS alone. See [the approved correction](../references/019-i10-review-20261111.md).

V26 now also includes immutable output_completion_rejections for [terminal VERSIONED
completion audit](../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11).
The owner authorized extending local unapplied V26 after READ ONLY history showed V25.
Raw payloads are bounded at 256 KiB and deduplicated by event ID/SHA-256; audit is not
accepted registration/READY. Apply a forward migration if another environment has
already applied an older V26; no live repair/migration is performed here.

[Unified DAG-10 completion](../references/018-i10-worker-completion.md) reuses current
registration/status/READY tables in one transaction; no new migration is added.
outputCompletion remains structured server-owned execution metadata after status updates.

DAG-10 [V26 physical storage coordinates](../../database/migrations/V26__versioned_output_storage.sql)
adds completion storage_policy, immutable output_storage_write_bases and monotonic
output_storage_heads with an immutable historical baseline coordinate. Defaults are
CANONICAL; no prior ledger/migration is rewritten. The authenticated physical pin
rechecks writer fence, readiness revision and promotion gaps without inventing READY.
See [migration/operations boundary](../references/017-i10-versioned-storage.md).

Closed-owner maintenance uses existing work-slot locks and outbox/execution fields
without a migration. Proven never-dispatched ownerless work becomes
FAILED/REQUEST_CLOSED; other commands remain for review. No terminal request or
READY history is rewritten. See [eligibility, atomic updates and focused PostgreSQL evidence](../references/012-i10-closed-owner-reconciliation.md).

Graph lifecycle follow-up (2026-11-06): new atomic children persist PENDING with
null started_at; worker receipts establish RUNNING. Request owners remain
PREPARED/admissible until every member settles, then finalize SUCCESS/FAILED.
Existing terminal request states stay immutable; no migration or historical
state reset is introduced. See [settlement evidence and API fields](../references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

Current DAG-10 migration packaging (2026-11-04): V19-V23 separate registration,
completion/timeout, READY projection, historical baseline and work/row readiness.
Install the complete sequence from a reconciled V18 baseline before current runtime.
See [local cleanup and SQL verification boundaries](../references/007-p14-i10-work-identity.md#migration-stages-and-local-v18-reconciliation--2026-11-04).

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

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

DAG diagnostic source update: Platform and Console share the v2 request/attempt
read projection via authenticated GETs. No new tables or DB mutation; SQL and API
apply explicit page/window/time limits. MVCC pages are separate snapshots, counts
are sample-only and READY/worker timing remain unknown. See
[API/SQL handoff](../../database/diagnostics/p14/v2/README.md).

DAG-10 trace preparation only: meta_json.workIdentity/workExpansion.atomicWorkId map to canonical atomicWorkId; atomicAttemptId reuses existing graph attempt identity. Reserve optional structured meta_json.traceContext without assuming current stringifying merges preserve objects. Query Service query_id/data_versions are separate SQLite state; future per-query trace/provenance storage needs its own explicit extension, not a claimed existing Platform column.
See [identity and query tracing reservation](../plans/DAG-dispatch-and-listings/design.md#end-to-end-work-identity-and-reserved-query-tracing).

Historical planning baseline (2026-10-30; superseded by the current source handoff above): DAG-10 adds a Platform-owned registration inbox, output version/work-date coverage and completion correlation through forward migrations. A new Kafka array consumer performs bounded transactional upserts; workers never connect directly. PostgreSQL becomes readiness authority only after backfill, shadow comparison and reader cutover. No DAG-10 tables or migrations exist from this plan update.
See [DAG-10 scope and acceptance](../plans/DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog).

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: DAG-08 inventories current accepted-work/membership snapshots before forward additions. DAG-09.b plans unique acquisition and durable shared request/dependency ownership; DAG-09.c retains historical definition FKs, offsets, frozen-path/fingerprint compatibility and V15 strict outbox identity.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

PostgreSQL stores Platform-owned operational state. It is not the analytical data lake; market and analytical datasets live in MinIO/S3 as Parquet files.

Flyway migrations under [`database/migrations`](../../database/migrations) are the source of truth for active Platform schema. Reference or older schema material may exist under [`database/refs`](../../database/refs), but it should not be treated as the active migration chain.

## Domain Relationship Map

```mermaid
erDiagram
  JOB_DEFINITIONS ||--o{ JOB_EXECUTION_HISTORIES : creates
  JOB_DEFINITIONS ||--o{ JOB_RUNS : targets
  JOB_RUNS ||--|{ JOB_RUN_STEPS : freezes
  JOB_RUN_STEPS ||--o{ JOB_RUN_STEP_PREDECESSORS : dependent
  JOB_RUN_STEPS ||--o{ JOB_RUN_STEP_PREDECESSORS : upstream
  JOB_RUN_STEPS |o--o{ JOB_EXECUTION_HISTORIES : optional_run_link
  JOB_RUN_STEPS ||--o| JOB_RUN_STEP_PREPARATIONS : closes
  JOB_EXECUTION_HISTORIES ||--o| JOB_RUN_STEP_PREPARATIONS : root_membership
  JOB_EXECUTION_HISTORIES ||--o{ JOB_EXECUTION_HISTORIES : parent_child
  SECTORS ||--o{ SYMBOLS : classifies

  JOB_DEFINITIONS {
    uuid id
    string job_type
    string schedule
    json config
    boolean enabled
  }

  JOB_EXECUTION_HISTORIES {
    uuid id
    uuid job_definition_id
    uuid parent_execution_id
    string status
    timestamptz started_at
    timestamptz completed_at
  }

  JOB_RUNS {
    uuid id
    uuid target_definition_id
    string mode
    string state
    string scope_type
    string scope_key
    date business_date
    string path_fingerprint
  }

  JOB_RUN_STEPS {
    uuid job_run_id
    int step_index
    uuid job_definition_id
    string scope_type
    string scope_key
    date business_date
  }

  JOB_RUN_STEP_PREDECESSORS {
    uuid job_run_id
    int step_index
    int predecessor_index
  }

  JOB_RUN_STEP_PREPARATIONS {
    uuid job_run_id
    int step_index
    uuid parent_execution_id
    int child_count
    int message_count
    timestamptz closed_at
  }

  SYMBOLS {
    uuid id
    string exchange
    string code
    string symbol_key
    uuid sector_id
  }

  SECTORS {
    uuid id
    string code
    string name
    integer level
  }
```

## Important Domains

The diagram describes the schema after V14. Historical `manual_job_triggers`
belongs to V8 through V13 only; see [deferred manual job triggers](#deferred-manual-job-triggers)
for its removal and rollback boundary.

### JobRun dispatch snapshot and admission (DAG-04)

The integrated coordinator reads bounded explicit run IDs using a read-only
REPEATABLE READ snapshot, with separate execution/outbox aggregates to prevent
overcounting. The admission store reads exact run/step/definition/scope/date
candidates, locks run and transitive roots/children before the message using
SKIP LOCKED, and rereads closed membership on the same transaction connection.
It preserves the existing fenced claim; publish renewal requires a still-live
owner/token. Fallback is paginated and retains the same linked-run barrier.
No schema/index/trigger/status change is introduced. Actual PostgreSQL tests and
bounded source-query EXPLAIN pass locally; SQL has no invented numeric coverage
and this is not production-scale benchmark evidence. See
[DAG-04 completion](../plans/DAG-dispatch-and-listings/design.md#dag-04c-integrated-admission-and-completion--2026-10-24).

DAG-07 V15 validates historical parent-FK/payload-child aliases and normalizes
their FK to the actual work execution transactionally before strict readers start.
Invalid identities or projected unique collisions abort without data changes.
The identity trigger prevents incompatible writers from recreating aliases.
NULL-JobRun admission locks the actual work row FOR UPDATE SKIP LOCKED before
approved-input updates; busy work is skipped without attempts, preserving
JobService.applyStatus child-before-parent lock ordering. Retained cutover requires
the [inventory, backup, quiescence and recovery procedure](../operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07). Snapshot run order is
restored to the rotated discovery page before planning. See
[DAG-04 review repair](../plans/DAG-dispatch-and-listings/design.md#dag-04-review-regressions--2026-10-25).

### Read-only scheduler diagnostic pack (DAG-05)

[Versioned SQL and operator instructions](../../database/diagnostics/p14/v1/README.md)
observe explicit bounded run-step windows and paginated legacy outbox identity
states in read-only transactions. Separate aggregates prevent fan-out overcounting;
unknown/malformed/conflicting evidence does not authorize cleanup or admission.
No migration/index/extension, retention or runtime writer is changed. The metric
dictionary is an DAG-06 handoff; [measured DAG-05 query/pool evidence](../../database/diagnostics/p14/v1/benchmark-results.md)
is local/disposable, with no production latency or retained migration claim.

DAG-05 adds a versioned [operator read contract](../../database/diagnostics/p14/v1/read-model.md)
inside the same bounded SELECT envelope: frozen path/run/step progress, backlog,
unknown/wait reasons and collection clocks. An incomplete window suppresses the
operator run list; missing worker/READY/throughput evidence stays null with reasons.
It adds no schema, stored statistics, runtime writer or data-cleanup operation.

### JobRun persistence foundation (DAG-03.b)

[`V12__create_job_runs_and_frozen_steps.sql`](../../database/migrations/V12__create_job_runs_and_frozen_steps.sql)
adds `job_runs` request/lifecycle identity, frozen `job_run_steps` and their
`job_run_step_predecessors`. The snapshot is an immutable instance of the static
path, including effective scope and business date for every step. It is not a
mutable topology definition. `JobRunRepository` persists and reloads these instances;
its DAG-03.c preparation caller is gated off by default.

Creation atomically moves transaction-local PREPARING to PREPARED; incomplete
transactions cannot commit. Request identity and sealed membership cannot be
rewritten/deleted with ordinary DML. Lifecycle/failure reason are separate mutable
fields. Referenced job definitions are protected from deletion; history retention
and purge are not implemented. Idempotency is unique per mode/actor/key; changed
metadata/path fails rather than reshaping an existing run. BACKFILL is reserved.

Execution history adds nullable `job_run_id` and `job_run_step_index`. Existing
rows/writers retain NULL links. Linked execution definitions and parent/child run
ownership are enforced by composite foreign keys. Execution and parent IDs retain
their current meanings. DAG-03.b introduced no legacy history rewrite or manual-table drop; DAG-03.d V14 separately removes deferred manual audit below.

Apply V12 before running the updated history entity mapping; allow a normal DDL
lock window for adding indexes/foreign keys. Roll back application code while
retaining the additive schema. Do not modify applied migrations or delete run
history as a rollback shortcut. No production deployment is claimed. Source/tests
are present; current verification evidence belongs to
[DAG](../plans/DAG-dispatch-and-listings/design.md#dag-03b-persistence-foundation--2026-10-18).

DAG-03.c adds [V13](../../database/migrations/V13__seal_job_run_execution_membership.sql):
`job_run_step_preparations` records each closed root/child/message membership.
Versioned root/work uniqueness, count validation and deferred closure checks protect
atomic preparation. Closed execution/outbox membership cannot be appended, deleted
or rebound; status/retry/claim progress stays mutable. Legacy NULL links and optional
V12 links are retained. Apply V13 before enabling any preparation caller; retain
the additive schema on rollback. The flag remains false until completion barriers
are proved in DAG-04. DAG-03.c did not remove manual audit; DAG-03.d V14 does so separately. See
[DAG-03.c evidence](../plans/DAG-dispatch-and-listings/design.md#dag-03c-bounded-preparation--2026-10-18).

The execution guard validates versioned parent run/step membership before allowing
NULL-linked legacy rows: omitting a child's JobRun link cannot append or rebind it
under a prepared parent. Independent legacy parents remain compatible.

DAG-03.c lock-safety repair source now bypasses run locks on progress-only UPDATEs in
both execution and outbox guards, using complete NULL-safe identity comparison.
Structural/mixed-identity changes retain membership checks and sorted run locks.
[The repair plan](../plans/DAG-dispatch-and-listings/design.md#dag-03c-lock-safety-repair-plan--2026-10-19)
records an actual old-code deadlock reproduction and the repaired five-check local
PASS on 2026-10-20, including 28 focused PostgreSQL tests. SQL coverage is an
executed criterion matrix, not a numeric JaCoCo claim. Keep preparation disabled;
no retained-environment migration was run.

### Job definitions

| Field          | Value                                                                                                                                                                                      |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Migration      | [`database/migrations/V1__create_job_definitions_table.sql`](../../database/migrations/V1__create_job_definitions_table.sql)                                                               |
| Owner          | Platform scheduler module                                                                                                                                                                  |
| Purpose        | Stores configured jobs, schedules, and job-specific config.                                                                                                                                |
| Related source | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/JobDefinition.java`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/JobDefinition.java) |
| Related flow   | [Job execution](../architecture/flows/001-job-execution.md)                                                                                                                                |

### Job execution history

| Field          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Migrations     | [`V2__create_job_execution_histories_table.sql`](../../database/migrations/V2__create_job_execution_histories_table.sql), [`V9__backfill_execution_work_identity.sql`](../../database/migrations/V9__backfill_execution_work_identity.sql), [`V11__dependency_aware_scheduler_outbox.sql`](../../database/migrations/V11__dependency_aware_scheduler_outbox.sql), [`V12__create_job_runs_and_frozen_steps.sql`](../../database/migrations/V12__create_job_runs_and_frozen_steps.sql), [`V13__seal_job_run_execution_membership.sql`](../../database/migrations/V13__seal_job_run_execution_membership.sql) |
| Owner          | Platform scheduler module                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Purpose        | Tracks parent and child executions, worker status, metrics, and errors.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| Related source | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/JobExecutionHistory.java`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/JobExecutionHistory.java)                                                                                                                                                                                                                                                                                                                                                                                                     |
| Related flow   | [Job execution](../architecture/flows/001-job-execution.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |

Child rows store canonical execution identity in `meta_json.workType` and
`meta_json.workKey`. V9 is a schema-only cutover: it never deletes or rewrites
operational records, refuses to run while pending scheduler outbox work exists,
and requires operators to clear all execution history manually before deployment.
After those preconditions pass, it replaces symbol-key indexes with canonical
work-identity/offset indexes. Domain payloads may still contain `symbolKey`; it is
not used for execution lookup. V11 adds terminal `BLOCKED` execution semantics for
terminal dependency decisions. `BLOCKED` is not a worker failure and must not be
rewritten to `FAILED`.

[Planned OPS-01 timing](../plans/OPS-operator-trust/design.md#ops-01-timing-metadata-design)
uses the existing execution JSONB for worker and Platform timing. Dispatch proof
continues to come from the scheduler outbox. The current `started_at` column
serves compatibility during the [planned cutover](../plans/OPS-operator-trust/design.md#retire-legacy-execution-startedat).
The column drop follows reader/writer migration and a recovery rehearsal.
Current child `RUNNING` and
`started_at` may originate in preparation. Stage readers return `UNKNOWN` when
an authoritative processing timestamp is absent.

### Scheduler outbox

| Field      | Value                                                                                                                                                                                                                                                                                                                                      |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Migrations | [`V6__create_scheduler_outbox.sql`](../../database/migrations/V6__create_scheduler_outbox.sql), [`V11__dependency_aware_scheduler_outbox.sql`](../../database/migrations/V11__dependency_aware_scheduler_outbox.sql), [`V13__seal_job_run_execution_membership.sql`](../../database/migrations/V13__seal_job_run_execution_membership.sql) |
| Owner      | Platform scheduler module                                                                                                                                                                                                                                                                                                                  |
| Purpose    | Commits immutable execution/message intent before dependency evaluation, then supports fenced READY claims, retryable WAITING, and terminal BLOCKED disposition.                                                                                                                                                                           |

`PENDING` rows are over-fetched as unclaimed candidates. PostgreSQL readiness
and exact run/work eligibility are evaluated without holding a database transaction. Only a
still-PENDING row can then be atomically claimed; this transition increments the
delivery attempt and installs a lease/fencing token. WAITING updates bounded
`dependency_reason` and `available_at` without incrementing attempts. BLOCKED is
terminal, clears claim fields, transitions the execution to terminal `BLOCKED`,
and is excluded from all pending candidate and claim predicates. Existing
PENDING/PUBLISHED rows and audit history are preserved by the additive migration.
OPS-02 plans read-only aggregate visibility over publishable, dependency-waiting,
claimed, and future-retry backlog, including recent publish rate and a guarded drain
estimate for the eligible snapshot. That estimate does not mutate outbox state and does
not predict worker completion.

The reproducible disposable-database harness is
[`database/tests/p1_i4_work_identity_migration.sql`](../../database/tests/p1_i4_work_identity_migration.sql).
It runs V9 twice against empty execution history, verifies both canonical indexes,
and uses PostgreSQL `dblink` to prove that remaining execution history or pending
outbox work aborts the migration. This evidence does not target or modify
production.

### Notification outbox

| Field          | Value                                                                                                                                                                                                                      |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Migration      | [`database/migrations/V10__create_notification_outbox.sql`](../../database/migrations/V10__create_notification_outbox.sql)                                                                                                 |
| Owner          | Platform notifications module                                                                                                                                                                                              |
| Purpose        | Durable, idempotent provider-delivery state with leased claims, fencing, bounded retries, and visible `SENT`/`DEAD` outcomes.                                                                                              |
| Related source | [`apps/core/src/main/java/com/omni/platform/modules/notifications/entities/NotificationOutboxMessage.java`](../../apps/core/src/main/java/com/omni/platform/modules/notifications/entities/NotificationOutboxMessage.java) |
| Related plan   | [Notification outbox](../plans/NOTIF-notifications/references/notification-outbox.md)                                                                                                                                      |

The payload is a versioned typed notification request. Provider credentials, API
credentials, and concrete chat identifiers are resolved from configuration only at
dispatch and are never stored in either notification table. The separate
`notification_provider_rate_limits` row serializes provider permits across Platform
instances. `DEAD` rows are visible terminal records and are not replayed automatically.

### Symbols

November 18 symbol projection amendment: topic-upsert-symbols only upserts the
persisted Parquet records. A missing code does not set is_active=false; provider
snapshot absence is not authoritative delisting evidence. No Symbols schema or
migration change accompanies this behavior. Existing inactive flags are not
repaired merely by deploying the source change.

### Deferred manual job triggers

[V8](../../database/migrations/V8__create_manual_job_triggers.sql) historically
created `manual_job_triggers`. Owner decision in DAG-03.d defers manual job triggering
and request audit under [TD-017](../technical-debt/017-manual-request-rejection-audit.md).
[V14](../../database/migrations/V14__drop_deferred_manual_job_triggers.sql) drops only
that table, without CASCADE or historical-data migration. Runtime entity/repository
and manual-trigger allow-list are removed; catalog/execution reads stay available.
Stop old application readers before applying V14 and back up audit history if
needed: application rollback alone cannot restore it. No retained-environment
migration is claimed. JobRun V12/V13 and execution/outbox history are unchanged.

### Symbols

| Field          | Value                                                                                                                                                                        |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Migration      | [`database/migrations/V3__create_symbols_table.sql`](../../database/migrations/V3__create_symbols_table.sql)                                                                 |
| Owner          | Platform scheduler/domain projection                                                                                                                                         |
| Purpose        | Stores Platform query/projection state for tradable symbols.                                                                                                                 |
| Related source | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/Symbol.java`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/Symbol.java) |
| Upsert topic   | [`topic-upsert-symbols`](001-kafka-contracts.md#topic-upsert-symbols)                                                                                                        |

The Platform projection records `listedDate` and `sectorLv1Code` through
`sectorLv4Code` in `meta_json`. The symbol-upsert payload and execution metadata
continue to carry their existing fields.

For existing rows, the [projection cleanup](../../database/maintenance/remove-retired-symbol-projection-keys.sql)
removes `companyName`, `sectorTaxonomy`, `sectorLevel`, `sourceSectorCode` and
`classificationUpdatedAt` from the top level of `symbols.meta_json`. This is a
separate data migration outside Flyway startup. Run it only after old Platform
symbol writers have been upgraded or stopped. Export the affected metadata first
if it is needed for rollback. The cleanup can be repeated without changing rows
that lack the retired keys.

### Sectors

| Field          | Value                                                                                                                                                                        |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Migration      | [`database/migrations/V4__create_sectors_table.sql`](../../database/migrations/V4__create_sectors_table.sql)                                                                 |
| Owner          | Platform scheduler/domain projection                                                                                                                                         |
| Purpose        | Stores sector classification state used by symbol metadata and sector-wave jobs.                                                                                             |
| Related source | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/Sector.java`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/Sector.java) |
| Upsert topic   | [`topic-upsert-sectors`](001-kafka-contracts.md#topic-upsert-sectors)                                                                                                        |

## Planned Data Health memory cache

Owner decision (2026-10-07): Query Service owns a bounded process-local cache of manual EOD scan runs/results and provenance. Data Health adds no PostgreSQL table, SQLite store, Redis, disk persistence, or analytical EOD copy. Exact dataset/partition/dataVersion/scope/rule/evidence keys, TTL, entry/byte/finding limits, in-flight deduplication, explicit refresh, and restart behavior are defined in [OPS](../plans/OPS-operator-trust/design.md#data-health-in-memory-cache).

Cache loss or restart requires another manual scan; it is not durable audit history and is not shared across processes or replicas. Platform operational-stage persistence remains separate. Calendar/lifecycle evidence still requires approval or explicit narrowing of classifications.

## Boundary Rules

- Platform owns migrations and PostgreSQL state.
- Ingestor and Analyzer should communicate operational results through Kafka, not direct writes to Platform tables.
- Analytical datasets belong in the Parquet data lake, not in Platform transactional tables.
- Schema changes require migrations, Platform code updates, tests, and documentation updates when domain meaning changes.

## Adding a Migration

1. Inspect the highest active version in [`database/migrations`](../../database/migrations).
2. Add the next file using `V<N>__<description>.sql`.
3. Keep changes domain-focused and reversible by future migrations.
4. Update Platform entities/repositories/services as needed.
5. Update this document if the migration adds or changes an important domain.
6. Verify through the relevant Nx target, usually Platform build/tests.
7. For data-changing migrations, add a disposable-database harness when no Nx
   database target exists; record that exception and never substitute production
   execution for migration tests.

## Empty legacy tracker retirement - 2026-11-05

V24\_\_retire_empty_blocked_jobs.sql retires blocked_jobs and its table-owned indexes.
The migration takes an exclusive lock, refuses retained rows, then uses DROP TABLE
RESTRICT. V7 and existing Flyway history are unchanged. Platform removes the unused
BlockedJob entity/repository/tracker; scheduler_outbox_messages and execution
history remain the active WAITING/BLOCKED evidence. No live migration is executed
as part of the source cleanup. See [TD-013](../technical-debt/013-legacy-dependency-guard-residue.md).

## Scoped Indicators backfill requests - 2026-11-05

V25\_\_enable_backfill_graph_requests.sql extends the atomic_work_requests mode
constraint with BACKFILL. Existing membership, attempts, runs and output READY
tables remain authoritative. It is a forward-only constraint change, with no
retained-environment execution by the agent. See [API and migration prerequisites](../references/009-indicators-backfill.md).
