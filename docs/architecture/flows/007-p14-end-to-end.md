# DAG End-to-End Job, Work READY and Query Flow

VERSIONED READY promotion records immutable work/output history in the same
transaction. Frozen dependency binding and worker proof GET select the exact
atomicAttemptId, even after a refresh advances current discovery. Unknown or
unpromoted attempts remain unavailable; accepted registration alone is not READY.
See [refresh-safe reads](../../references/017-i10-versioned-storage.md#frozen-attempts-across-refresh).

Unified completion first validates server identities and locks execution. Active
work follows registration/status/READY commit; terminal VERSIONED work follows
[same-output no-op or immutable rejection audit](../../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11)
before ACK, without re-entering READY promotion. Audit failure retains the Kafka
record for retry. Legacy/non-versioned handling is unchanged.

Owner observation policy: the automatic watchdog is disabled under
[TD-018](../../technical-debt/018-execution-watchdog-observation.md). Elapsed published
age no longer implies a scheduled failure in this phase. Normal completion/error,
manual diagnostics and READY validation remain. TD-018 documents the retained
timeout implementation.

For newly declared DAG-10 work, [completion replaces the two terminal messages](../../references/018-i10-worker-completion.md):
RUNNING -> validated Parquet -> one completion (status + registration) -> Platform
transaction commits execution/registration/eligible READY. Older commands retain
the registration-then-status route described below. Broker ACK is not DB acceptance.

Versioned DAG-10 freezes accepted merge bases at outbox claim, then writes and
reads back the exact backend object version. Platform promotes a monotonic
physical head and scoped work READY with accepted completion. Late failed writers
cannot move the accepted coordinate. See [versioned storage](../../references/017-i10-versioned-storage.md).

Backfill policy: [rerun creates attempts; force refreshes provider EOD](../../references/013-backfill-attempt-and-data-policy.md).
Default shares compatible live in-flight work; otherwise covered EOD is preferred.
New Indicators executions compute from the approved EOD.

Closed-owner follow-up: [safe orphan settlement and separate attempt/output
diagnostics](../../references/012-i10-closed-owner-reconciliation.md). Sharing requires
a live requester; only proven never-dispatched orphans auto-settle. Registration,
READY and terminal request history remain independent. Focused PostgreSQL
regressions pass; this is not retained-environment recovery evidence.

Weekend snapshot correction (2026-11-07): a historical backfill accepted on a
weekend still syncs the current Symbols catalog. Platform and shared Python now
both permit that snapshot, while EOD/Indicators retain weekday-only business
dates and exact coverage checks. See [source and regressions](../../references/009-indicators-backfill.md#current-symbols-snapshots-on-weekends---2026-11-07).

Lifecycle follow-up (2026-11-06): prepared atomic children remain PENDING until a
worker RUNNING receipt. A graph request stays PREPARED while any member is
unfinished, preserving admission for healthy branches after a sibling failure;
only settled membership determines final SUCCESS/FAILED. Receipt ACK does not
commit command offsets or grant READY. See [current flow and diagnostics](../../references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

The [bounded backfill API](../../references/009-indicators-backfill.md) supports dated
Indicators and Signals goals and the current Symbols snapshot goal. The operator
request enters Platform's graph preparation and guarded outbox path.

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion)
and [owner-approved reader contract](../../references/020-i10-postgres-only-cutover.md).
The [increment registry](../../plans/registry.md) owns
delivery status, and DAG-10.a/b/c are internal checkpoints.

## End-to-end overview

The diagram shows newly declared work, from graph preparation to PostgreSQL
READY. The watchdog remains disabled under TD-018.

```mermaid
flowchart TD
    due["Scheduled definition becomes due"] --> topology["DAG-01 / DAG-02: static topology and accepted path"]
    topology --> expansion["DAG-08 / DAG-09: expand dated work and freeze upstream attempts"]
    expansion --> enrollment["DAG-03 / DAG-09 / DAG-10.a: prepare execution, outbox and completion declaration"]
    enrollment --> committed["Commit preparation before dispatch"]
    committed --> admission{"DAG-04 / DAG-10.b: barriers, write ownership and frozen inputs ready?"}
    admission -->|"Not yet"| waiting["Keep pending; reevaluate without rebinding inputs"]
    waiting --> admission
    admission -->|"Ready"| publish["DAG-04 / DAG-07 / DAG-08: claim and publish stored Kafka command"]
    publish --> inputs["DAG-08 / DAG-10.b: resolve approved work proofs; validate input rows"]
    inputs --> compute["Ingestor or Analyzer: calculate output for accepted work"]
    compute --> preflight{"DAG-10.a: scope, identity, lineage and wire preflight pass?"}
    preflight -->|"No"| rejected["Reject before canonical mutation; no new READY"]
    preflight -->|"Yes"| canonical["DAG-10.a: write or staged copy to canonical Parquet"]
    canonical --> readback{"Read-back matches prepared work version?"}
    readback -->|"No"| error["Worker error; no confirmed registration or new READY"]
    readback -->|"Yes"| completion["Worker publishes one completion with validated output evidence"]
    completion --> ready["Platform transaction commits registration, SUCCESS and eligible work READY"]

    ready -->|"Downstream frozen input"| admission
    ready --> catalog["DAG-10.b: private work lookup and paged catalog"]
    catalog --> query["Query Service: validate and select the READY row union"]
    query --> sql["DuckDB executes the validated in-memory buffer"]
    sql --> console["Console receives query results and safe catalog metadata"]
    ready -.-> diagnostics["DAG-05 / DAG-10.c: read-only operations diagnostics"]
```

## Ticket and ownership map

| Ticket            | Responsibility in this flow                                                                           | Boundary / current status                                                  |
| ----------------- | ----------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| DAG-01            | Static topology and validation.                                                                       | Completed; topology is not evidence of dataset availability.               |
| DAG-02            | Accepted path/dispatcher contract.                                                                    | Completed; accepted identity and scope precede durable preparation.        |
| DAG-03            | Static definition edges and unified JobRun preparation.                                               | Completed; persist execution/outbox membership before dispatch.            |
| DAG-04            | Guarded outbox admission, claims and publication.                                                     | Completed; enqueue order and publication are not upstream completion.      |
| DAG-05            | Diagnostics and operator read-model handoff.                                                          | Completed; read-only views do not repair execution or grant READY.         |
| DAG-06            | Historical read-model work.                                                                           | Superseded into DAG-05; no separate active runtime stage.                  |
| DAG-07            | Legacy outbox cleanup and compatibility retirement.                                                   | Completed; publication delivers accepted stored membership.                |
| DAG-08            | Unified atomic work expansion and dated worker semantics.                                             | Completed; no second expansion during publication or replay.               |
| DAG-09            | Graph expansion, eligible shared attempts and definition consolidation.                               | Completed; freeze exact upstream attempts and preserve scheduled coverage. |
| DAG-10 (DAG-10.a) | Enrollment before dispatch, scoped worker publication, registration inbox and completion correlation. | Completed in the approved session scope.                                   |
| DAG-10 (DAG-10.b) | Work/row READY, frozen input admission, readers, backfill and reconciliation.                         | PostgreSQL-only readers; TD-020 governs session operations.                |
| DAG-10 (DAG-10.c) | Published-deadline watchdog and completion diagnostics.                                               | Diagnostics available; automatic expiry deferred under TD-018.             |
| WRK-04            | Future independent dataset writer and compatible batching.                                            | Pending and owner-gated; use the writer TODOs below when reactivated.      |

## Preparation and frozen input admission

1. The scheduler selects eligible due definitions using current coverage rules.
   Each active, non-retired non-signal preset remains independently eligible;
   a narrower descendant does not suppress a broader upstream schedule. Public
   operator-triggered jobs remain deferred under [TD-017](../../technical-debt/017-manual-request-rejection-audit.md).
2. `WorkExpansion` and `GraphWorkExpansion` resolve accepted dated work and the
   static ancestor path. `GraphWorkRequestService` acquires eligible shared
   in-flight attempts with matching identity and upstream bindings. Finished or
   failed attempts are not silently repurposed as a new execution.
3. Preparation persists JobRuns, child executions, frozen attempt dependencies
   and pending outbox messages. For supported enrolled work, `OutputDeclarations`
   freezes logical required outputs and replay IDs, and `OutputCompletionGate`
   enrolls the child before the preparation transaction becomes dispatchable.
4. Admission checks predecessor completion, claim/budget constraints and shared
   output ownership. Enrolled inputs bind to the graph's exact upstream attempt,
   work identity, business date and scoped `dataVersion`. Unsupported enforced
   range/freshness policies fail closed rather than use a file-wide substitute.
5. The first `approvedInputs` binding is persisted with execution/outbox context.
   Publication sends stored commands; retries do not expand membership again or
   replace frozen inputs with whichever partition version is newest.

Supported enrollment currently covers `SYNC_STOCK_PRICE`, `SYNC_INDICATORS`,
`SYNC_SIGNALS` and `EVALUATE_SIGNALS`. Other protocols retain their explicit
legacy boundary. Each current completion declaration contains one logical output.

## Worker publication and Platform completion

```mermaid
sequenceDiagram
    participant P as Platform / outbox
    participant KC as Kafka commands
    participant W as Ingestor / Analyzer
    participant R as Private readiness API
    participant S as Canonical Parquet
    participant KM as Kafka output metadata
    participant DB as Platform PostgreSQL

    P->>DB: Commit work, dependencies, enrollment and pending outbox
    P->>DB: Check and freeze approved inputs and merge bases
    P->>KC: Publish accepted command
    KC->>W: Deliver immutable work context
    opt Enrolled work has approved inputs
        W->>R: Request approved work/attempt/version proof
        R-->>W: Exact business date, version and work scope
        W->>S: Read and validate approved rows
    end
    W->>W: Compute output and validate write scope
    alt Valid output or approved valid-empty result
        opt Output exists
            W->>S: Write, read back and validate output
        end
        W->>KM: Publish one completion with status and validated evidence
        KM-->>W: Broker ACK
        KM->>P: Deliver completion
        P->>DB: Validate under execution lock and commit eligible READY with SUCCESS
    else Failed work
        W->>KM: Publish terminal error without registration
        KM->>P: Deliver completion
        P->>DB: Record failure without new READY
    end
```

Broker ACK confirms transport. Platform validates bounded evidence against the
server-side declaration and approved inputs before it commits. Older queued
commands retain the two-stream registration/status protocol and durable
correlation described in the [completion contract](../../references/018-i10-worker-completion.md).
VERSIONED terminal replay preserves the first accepted result and follows the
[immutable audit boundary](../../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11).

## Identity, row scope and version semantics

| Field / concept                      | Meaning                                                                                                                   |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| `atomicWorkId`                       | Existing canonical hash of job type, work type/key, business date and accepted parameters.                                |
| `atomicAttemptId` / `executionId`    | Distinguish one attempt/execution from another attempt of the same work.                                                  |
| `workScope.rowKeys`                  | Exact registered row coordinates inside a logical output partition.                                                       |
| `model_version`                      | Signal algorithm/model identity within a row key; independent of execution and schema version.                            |
| Work `dataVersion`                   | `WORK_ROWS_V1` fingerprint of scoped rows, schema, work scope and direct approved input versions.                         |
| Catalog `dataVersion`                | Inventory fingerprint when several work proofs share a partition; not any one producing work's output version.            |
| `registrationId` / `eventId`         | Immutable evidence IDs reused for idempotent replay.                                                                      |
| Dataset/partition and canonical path | Physical ownership/discovery coordinates shared by multiple works; physical paths remain outside Kafka business messages. |

EOD and indicators use `date` inside their partition. Signals use
`symbol_key + signal_date + model_version` when the model version is non-null.
An omitted version matches only a legacy null/missing-version row; it never
selects every model at that symbol/date. Legacy, V1 and V2 rows may coexist.
Outcome evaluation registers only modified origin rows, preserving signal date T
instead of inventing evaluation-date D coverage.

Appending an unrelated date/model row does not invalidate a scoped proof.
Superseding an owned coordinate replaces its prior proof; missing, duplicated or
changed owned rows fail reader validation. Frozen upstream approvals describe
provenance and do not assert perpetual recursive freshness of all ancestors.
Workers may retain historical lookback rows through the work date; a day proof
does not certify that complete historical range.

## READY to Query Service and Console

1. Platform exposes authenticated private
   `GET /api/v1/jobs/output-readiness/work?atomicWorkId=...` for exact work input
   lookup and `GET /api/v1/jobs/output-readiness` for a bounded revision-aware
   catalog. Workers and Query Service use API credentials server-side; Console
   does not receive those credentials or unrestricted physical object keys.
2. `PostgresMetadataReader.read_for` checks the frozen work/attempt/date/version
   tuple. The paged catalog groups current proofs per logical partition.
   Aggregated timestamp bounds span all contributing proofs regardless of order;
   datasets without bounds, including signals, keep null bounds.
3. Query's `DatasetResolver` validates canonical Parquet against those proofs,
   then filters the union of registered READY coordinates, including model version.
   It passes that validated frame to `DuckDBExecutor` rather than rereading a
   mutable object path during SQL execution.
4. Console receives the existing safe catalog/query DTOs. The returned rows and
   catalog statistics describe registered availability, not every row in a
   physical history file and not an assertion of analytical freshness.

## Failure, compatibility and operations

- Missing input date/work proof or unresolved earlier writer ownership keeps
  dispatch waiting. Never infer no-trade from missing EOD, or silently rebind a
  dependent to a different upstream attempt.
- Legacy registration and SUCCESS may arrive in either order. Retries preserve
  immutable evidence. Accepted registration alone cannot grant READY.
- Automatic watchdog expiry remains disabled under TD-018. The retained watchdog
  design marks write ownership uncertain on expiry and blocks late READY.
- Active readers use PostgreSQL proofs and require exact approved Parquet bytes.
  Legacy JSON and shadow readiness modes are retired.

- Deploy matching Java/Python signal-scope adapters together. Old two-coordinate
  proofs cannot certify versioned signal rows under corrected readers; drain old
  commands and obtain legitimate new evidence as needed. Do not patch immutable
  registrations or approved bindings to invent compatibility.
- Historical baselines retain NULL producer provenance. They cannot replace an
  enrolled upstream work identity. The existing V19 JSONB row-key storage needs
  no new migration for the optional model coordinate.
- Active `SYNC_METADATA` validates registered PostgreSQL outputs against exact
  Parquet bytes. TD-020 defers its 12-hour schedule.
- DAG-05 and DAG-10.c provide read-only request/attempt/publication/completion
  diagnostics. Correlation is not tracing implementation or automatic recovery.

## Deferred writer review and evidence

Use the [WRK-04 TODO checklist](../../references/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04)
and [WRK](../../plans/WRK-worker-throughput/README.md) before a
future writer takes over this publication boundary. Required review includes:

- Preserve model-aware coordinates and every work/attempt/version through merges,
  deduplication, registration, PostgreSQL row ownership and Query filtering.
- Stage and preflight all batch members/outputs before the first canonical
  mutation. Current limits remain 4096 row keys per output, 128 direct inputs per
  output and 256 KiB per registration event; do not truncate evidence.
- Prove durable replay and offset safety across copy, read-back, registration ACK
  and status ACK failures. Do not report an unregistered completed write as
  `OUTPUT_UNCHANGED` merely because retry sees unchanged bytes.
- Prove shared-path write exclusion, especially for stale workers after timeout;
  database generations and in-process locks alone do not fence MinIO writes.
- Verify batched READY unions and catalog bounds/counts through actual Query reads.

The [November 4 regression record](../../references/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04)
records five passing local suites and blocked protobuf generation. It does not
establish the complete worker/Kafka/Platform/Query E2E acceptance, live provider
behavior, retained migration, production deployment or coordinated reader cutover.
WRK batching remains deferred. The November 24 closure records the later
DAG-10 session-scope acceptance.

## Source entrypoints

- Preparation/admission: [GraphWorkRequestService](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/work/GraphWorkRequestService.java),
  [PlatformDependencyRegistry](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies/PlatformDependencyRegistry.java),
  [SchedulerOutboxService](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/services/SchedulerOutboxService.java).
- Worker scope and publication: [work_rows.py](../../../libs/py-common/py_common/storage/work_rows.py),
  [output_publication.py](../../../libs/py-common/py_common/messaging/output_publication.py),
  [parquet.py](../../../libs/py-common/py_common/storage/parquet.py).
- Completion/READY/timeout: [metadata module](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/metadata),
  [JobService](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/services/JobService.java),
  [V19 registration](../../../database/migrations/V19__output_registration.sql) through
  [V23 work readiness](../../../database/migrations/V23__output_work_readiness.sql).
- Readers/query: [output_readiness.py](../../../libs/py-common/py_common/storage/output_readiness.py),
  [DatasetResolver](../../../apps/query-service/app/storage.py),
  [DuckDBExecutor](../../../apps/query-service/app/executor.py).
- Canonical boundaries: [job execution](001-job-execution.md),
  [Kafka contracts](../../contracts/001-kafka-contracts.md), [data lake](../../contracts/002-data-lake.md),
  [ADR-008](../../adr/008-postgres-output-readiness.md),
  [paired deployment](../../operations/004-job-run-admission-rollout.md).
