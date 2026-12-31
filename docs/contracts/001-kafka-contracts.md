# Kafka Contracts

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

November 16 [PostgreSQL-only reader default](../references/020-i10-postgres-only-cutover.md)
retires active legacy JSON authority without changing completion/status messages,
topics, protobuf fields or logical dataset references. Worker enrollment and
validated publication before committed READY remain required. SYNC_METADATA in
PostgreSQL mode validates registered outputs rather than publishing legacy JSON.

The private work-proof HTTP API now accepts an optional atomicAttemptId selector.
Workers send their existing frozen approved-input attempt; Kafka fields, topics,
logical references and generated contracts are unchanged by this correction. See
[frozen-attempt history](../references/017-i10-versioned-storage.md#frozen-attempts-across-refresh).

Valid unified completion for a terminal VERSIONED attempt now follows the
[terminal audit policy](../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11):
same-output SUCCESS replay is acknowledged; rejected terminal output is durably
audited before listener success/ACK. Audit failure still retries; malformed/foreign,
CANONICAL and legacy registration-only records keep their existing policy. No wire,
topic, ordering key or generated-contract change is introduced by this amendment.

Python consumers created by KafkaClientFactory explicitly use a 900000 ms
max_poll_interval_ms (15 minutes). KafkaSettings.max_poll_interval_ms and the
flat KAFKA_MAX_POLL_INTERVAL_MS environment override configure the process-wide
value; settings reject nonpositive, fractional and out-of-range values. This is
the fetch-idle/rebalance limit, not a processing watchdog or heartbeat timeout.
Sequential dispatch and offset-after-terminal-ACK behavior are unchanged. It
does not cover every observed SYNC_METADATA scan; retained timing evidence and
the remaining boundary are recorded in the [DAG-10 completion handoff](../references/018-i10-worker-completion.md#consumer-poll-window).

New enrolled DAG-10 commands use [WorkerCompletionEvent](../references/018-i10-worker-completion.md)
on the existing registration topic: terminal status plus optional registration in
one bounded record. RUNNING stays on the status topic; old queued commands retain
their two-message protocol. Deploy matched Platform/workers before issuing new work.

DAG-10 versioned storage adds optional RegisteredOutput.storageVersionId (proto field
12), plus server-owned outputCompletion.storagePolicy/storageBases metadata.
Opaque backend coordinates contain no physical paths and do not change row-version
hashes. First physical evidence wins across logically identical replay; logical
conflicts remain rejected. Deploy matched adapters before opt-in; legacy wire records
retain their behavior. See [exact protocol](../references/017-i10-versioned-storage.md).

Backfill commands use existing metadata for backfillPolicy.dataPolicy and
verifyEodParquet; topics and protobuf schemas are unchanged. New commands omit
force/rerun. The PREFER_EXISTING/REFRESH policy is separate from automatic sharing
of compatible in-flight attempts. A never-dispatched pending EOD may receive a
durable parent policy overlay; publish/replay binds it without mutating sealed
outbox intent, approved inputs or storage bases. Already emitted commands without
dataPolicy retain legacy worker semantics. Deploy matched Platform/Ingestor/Console.
See [the policy and compatibility boundary](../references/013-backfill-attempt-and-data-policy.md).

DAG-10 review correction (2026-11-04): signal rowKeys include non-null model_version;
omission means a legacy/null-version row. Paired Platform/Python adapters and the
shared signal-model fixture retain that distinction. Workers preflight registration
limits before canonical replacement; Kafka ACK still precedes SUCCESS. Topic names,
field numbers, envelope limits and path-free logical references are unchanged.
See [compatibility and writer review](../references/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04).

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

DAG-10 identity/trace reservation: canonical atomicWorkId and atomicAttemptId survive per array member through future writer output registration. Existing persisted workIdentity is an alias of atomicWorkId, not another identifier. Reserve optional diagnostic traceContext/header propagation outside business parameters; keep correlationId/requestId header names and hash semantics. Trace instrumentation stays deferred.
See [identity and query tracing reservation](../plans/DAG-dispatch-and-listings/design.md#end-to-end-work-identity-and-reserved-query-tracing).

Historical planning baseline (2026-10-30; source now described in the current handoff above): DAG-10 introduces a separate versioned metadata-registration topic, bounded registrations/output arrays and a new Platform consumer. Preserve execution/attempt/work identity, logical outputs, exact versions/lineage and real coverage dates. Existing status topic stays separate; Platform must tolerate either arrival order and gate successful completion on durable registration. Topic literal/schema/adapters and limits are implementation deliverables, not deployed configuration.
See [DAG-10 scope and acceptance](../plans/DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog).

## Approved execution input context — 2026-10-30

Platform publishes `metadata.approvedInputs` from the execution's first persisted
approval: logical `dataset`, `partition` and `dataVersion` entries. This context
is separate from `parameters` and `atomicWorkId`; the original outbox intent is
not rewritten. Publication retry and `SchedulerOutboxService.boundPayload` replay
reconstruct the envelope from that durable binding without substituting a newer
version. Worker status cannot replace the stored approval.

Atomic Analyzer indicator commands require exactly one matching EOD binding.
The handler validates READY metadata and the exact Parquet bytes decoded against
that version before writing output. Missing, stale or ambiguous input bindings
fail closed. Retained legacy commands without atomic identity/bindings keep their
compatibility behavior. No physical object paths are added to Kafka payloads, and
no Proto/generated schema changes are introduced.

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: DAG-08 plans explicit workType/workKey/businessDate/effective-parameter semantics across Java/Python, preserving execution/status identity. Future consumers forward computed result plus that identity in validated writer intents; exact wire/hash/compatibility is a contract task, not current wire behavior.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

Kafka is the asynchronous contract boundary between Platform, Ingestor, and Analyzer.

## Proto3 contract foundation

Canonical versioned schemas live under [`libs/contracts/proto`](../../libs/contracts/proto). Java and Python outputs under `libs/contracts/gen` are ignored, disposable build artifacts generated through the `contracts` Nx project. Contract tests generate them automatically, deterministic checks compare independent clean generations, and future consumer build/package targets must depend on `contracts:generate` before compiling these types.

The initial `omni.contracts.common.v1` and `omni.contracts.job.v1` schemas define `DatasetRef`, `DatasetOutput`, `ExecutionStatus`, `JobCommand`, and `JobStatusEvent`. Dataset references are logical and do not expose bucket names or physical object paths. Persisted legacy JSON formats are independent of these wire schemas. Active readiness uses Platform PostgreSQL proofs under [ADR-008](../adr/008-postgres-output-readiness.md).

The opt-in ACB Market Structure pilot uses `topic-precompute-market-structure`
for the versioned work command. Platform writes the two admitted EOD bindings,
dated calendar and listing evidence into work metadata. Analyzer validates
those pins and returns `WORKER_COMPLETION_V1` on the existing registration
topic. The cutoff metadata can carry `availabilityMode` and `observedAt`
alongside the analytical `asOfAt` for historical EOD completions. Both cutoffs
use the same mode. Previously admitted commands without those optional fields
retain their as-observed semantics.
Reconstructed commands may pin additional EOD proof rows in
`marketStructureCutoffs.corrections`. Each row carries the trading date, exact
data and storage versions, and actual READY promotion time. Its approved input
appears in the same command and output lineage.
The pilot adds no EOD completion wire field. See [MSI](../plans/MSI-market-structure/design.md#msi-3033-versioned-publication-contract).

This foundation does not change the active wire format. Existing producer/consumer pairs continue using their documented JSON payloads. Superseded PROTO-03 dual-read migration is not an implicit prerequisite for newly reactivated TICK; a Proto3 route must be independently justified by current repository evidence and owner-approved scope.

Canonical topic names live in [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml). This document explains ownership and purpose; the YAML file remains the source of truth for literal topic values.

## Contract Rule

Do not update a producer or consumer in isolation. When changing a Kafka topic, payload field, field meaning, serialization rule, validation rule, or error-handling contract, update all of these in the same change:

1. Producer code.
2. Consumer code.
3. Shared payload/config abstractions.
4. Producer and consumer tests.
5. This document.
6. Flow docs that reference the contract.

## Python command offset ownership

Offset/status acknowledgement is separate from input-version correctness. The
current indicator command does not bind the worker's read to Platform's persisted
admission-approved input version; overlapping shared ancestors can change the
canonical data before processing/replay. See the failed
[shared-ancestor safety integration](../operations/004-job-run-admission-rollout.md#shared-ancestor-integration--2026-10-27).
No new wire fields or production fix are introduced by that test.

Ingestor and Analyzer command consumers created by `KafkaClientFactory` disable
auto-commit. Their shared `consume_job_records` loop processes one record at a
time and commits only `{TopicPartition(topic, partition): offset + 1}` after the
handler returns an acknowledged terminal `JobStatusMessage` with a syntactically
valid execution UUID. Handlers await output/upsert publication and
`JobStatusPublisher.publish()` (which awaits producer `send_and_wait`) before
returning. Ingestor startup does not poll and discard a readiness batch.

Exceptions, cancellation, unidentifiable/undecodable commands, handlers returning
no status, and failed/rebalanced commits stop consumption without moving past the
failed command. Later records cannot cause a commit across that failure. There is
no implicit skip, commit in `finally` or durable DLQ. Shared supervision restarts
cleaned-up sessions with 5–60 second exponential backoff, retaining the same group
and committed offsets. Poison records recur until an authorized disposition exists;
retries never skip or commit them. Ingestor and Analyzer health report 503 for failed
or recovering consumers; task/client health is not a broker heartbeat or proof of
forward progress. Cancellation stops recovery, including cleanup failures.

Output/status publication and input-offset commits are separate Kafka operations.
A crash after publication but before commit can replay work and duplicate output
or status; handlers and Platform must preserve idempotency. Broker acknowledgement
does not prove Platform applied a status or a dataset is READY. In particular,
Analyzer metadata returned partial results temporarily emit SUCCESS with a warning
log and `metaJson.result=PARTIAL_SUCCESS`, warning text and counters, so Platform
persists completion without failing the execution. Exceptions still emit ERROR,
normalized to FAILED; dataset EXISTS/READY checks remain independently enforced.
No new persisted terminal status is introduced. See the temporary warning
policy and integration limits in
[TD-001](../technical-debt/001-p3-i5-metadata-reconciliation.md#temporary-warning-policy--2026-10-26). Offset safety is
locally verified separately from capacity, rollout and full workflow integration;
see [TD-009](../technical-debt/009-python-kafka-worker-throughput-and-offset-safety.md).

Ingestor symbol classification warnings follow the same completion tolerance:
SUCCESS with `metaJson.result=PARTIAL_SUCCESS`, warnings, classification source and
counters. Existing top-level diagnostic extras remain compatible. Actual errors
still emit ERROR; no unsupported top-level PARTIAL_SUCCESS is emitted by this path.

## Topic Map

```mermaid
flowchart LR
  Platform["Platform / Core"]
  Ingestor["Ingestor"]
  Analyzer["Analyzer"]
  Kafka["Kafka"]

  Platform -->|topic-sync-stock-prices| Kafka
  Platform -->|topic-sync-intraday-eod| Kafka
  Platform -->|topic-sync-symbols| Kafka
  Kafka -->|topic-sync-stock-prices| Ingestor
  Kafka -->|topic-sync-intraday-eod| Ingestor
  Kafka -->|topic-sync-symbols| Ingestor
  Ingestor -->|topic-sync-job-status| Kafka
  Ingestor -->|topic-upsert-symbols| Kafka
  Ingestor -->|topic-import-listings| Kafka
  Ingestor -->|topic-upsert-sectors| Kafka
  Kafka -->|topic-sync-job-status| Platform
  Kafka -->|topic-upsert-symbols| Platform
  Kafka -->|topic-import-listings| Platform
  Kafka -->|topic-upsert-sectors| Platform

  Platform -->|topic-sync-indicators| Kafka
  Platform -->|topic-sync-signals| Kafka
  Platform -->|topic-evaluate-signals| Kafka
  Platform -->|topic-precompute-symbol-features| Kafka
  Platform -->|topic-precompute-sector-features| Kafka
  Platform -->|topic-sector-rotation-backtest| Kafka
  Platform -->|topic-sector-transition-analyze| Kafka
  Platform -->|topic-sector-transition-evaluate-outcomes| Kafka
  Kafka -->|analytical jobs| Analyzer
  Analyzer -->|topic-sync-job-status| Kafka
  Analyzer -->|topic-signal-notifications| Kafka
  Kafka -->|topic-signal-notifications| Platform
```

## TICK MarketTick foundation (no active topic)

TICK-02 defines a strict provider-independent JSON `MarketTick` domain/boundary in
`py_common.market_ticks`, but it does not add a Kafka topic, producer, consumer,
provider adapter, or runtime capability. The exact camelCase field set is
`schemaVersion`, `eventId`, `source`, `exchange`, `symbol`, `marketTimestamp`,
`receivedAt`, `price`, `volume`, optional `tradeId`, and optional `sequence`.
Unknown fields, aliases, coercion, non-UTC timestamps, and identity mismatches are
rejected. No physical archive path appears in this payload.

TICK-03 adds only finite shared archive/rebuild/bar/reconciliation callables and an
injected object-storage publication boundary. It does not establish a topic, delivery,
offset, ordering, reconnect/resume, correction, or live-consumer contract.

Any future transport increment must first complete provider capability evidence and
then update topic configuration, producer, consumer, fixtures/tests, and this document
together. TICK introduces no fallback topic, dual-read DTO, permissive parser, or
Proto3 schema. Existing unrelated compatibility is unchanged.

## Topics

### topic-sync-stock-prices

| Field           | Value                                                 |
| --------------- | ----------------------------------------------------- |
| Topic key       | `topic-sync-stock-prices`                             |
| Producer        | Platform scheduler job producer                       |
| Consumer        | Ingestor stock-price handler                          |
| Purpose         | Request EOD stock-price synchronization for a symbol. |
| Related flow    | [Stock sync](../architecture/flows/002-stock-sync.md) |
| Related storage | [`eod`](002-data-lake.md#eod)                         |

Expected payload shape includes required generic `workType=SYMBOL` and `workKey`,
source, the domain command field `symbolKey`, optional time bounds, and metadata.
`symbolKey` tells the stock-price worker which symbol to process; it is not a status
fallback or a second execution identity. The payload must not include S3 bucket or
object path routing fields.

### topic-sync-intraday-eod

| Field           | Value                                                            |
| --------------- | ---------------------------------------------------------------- |
| Topic key       | `topic-sync-intraday-eod`                                        |
| Producer        | Platform `SYNC_INTRADAY_EOD` scheduler producer                  |
| Consumer        | Ingestor VCI completed-session handler                           |
| Purpose         | Request normalized trades for one active configured symbol/date. |
| Related flow    | [Intraday EOD](../architecture/flows/005-intraday-eod.md)        |
| Related storage | [`intraday-trades`](002-data-lake.md#intraday-trades)            |

The JSON command carries canonical execution identity plus `symbolKey`, `exchange`,
`tradingDate`, and provider `VCI`. It never carries a bucket or object path. Platform
publishes one child command for each active symbol on configured HOSE, HNX, and UPCOM
after configured close, preserving the symbol projection's actual exchange. Ingestor
converts every provider timestamp to `Asia/Ho_Chi_Minh`, requires its local date to equal
`tradingDate`, persists the normalized timestamp in UTC, and reports terminal status
through `topic-sync-job-status`. This bounded JSON contract does not modify proto3 or
generated contracts.

### topic-sync-symbols

Within one Ingestor process, the Symbols consumer and the price consumer can
advance concurrently in the existing `omni-ingestor-sync-jobs` group. EOD and
Intraday EOD share the price consumer and run sequentially. Commits stay
partition-specific after terminal acknowledgment. See the
[bounded Ingestor baseline](../plans/WRK-worker-throughput/design.md#december-6-ingestor-concurrency-baseline).

Current atomic Symbols snapshots use the request's acceptance calendar day,
including weekends, even when downstream EOD/Indicators target historical
weekdays. Shared worker validation now matches Platform's snapshot expansion;
domain/work identity guards remain required. See [weekend snapshot correction](../references/009-indicators-backfill.md#current-symbols-snapshots-on-weekends---2026-11-07).

| Field           | Value                                                       |
| --------------- | ----------------------------------------------------------- |
| Topic key       | `topic-sync-symbols`                                        |
| Producer        | Platform scheduler job producer                             |
| Consumer        | Ingestor symbols handler                                    |
| Purpose         | Request symbol metadata synchronization by exchange/source. |
| Related flow    | [Stock sync](../architecture/flows/002-stock-sync.md)       |
| Related storage | [`symbols`](002-data-lake.md#symbols)                       |

### topic-upsert-symbols

November 18 symbol-upsert semantics: Ingestor collects all provider pages before
upserting full metadata into symbols/{exchange}.parquet by (exchange, code),
retaining prior symbols/fields missing from a response. It reads back and checks
the persisted rows before building the batch. Platform applies non-destructive
upserts; an omitted code is not delisting evidence and does not deactivate rows.
The existing JSON fields/topics remain unchanged; expectedCount/actualCount are
diagnostics, not an authoritative completeness or membership-removal contract.

| Field            | Value                                                                      |
| ---------------- | -------------------------------------------------------------------------- |
| Topic key        | `topic-upsert-symbols`                                                     |
| Producer         | Ingestor                                                                   |
| Consumer         | Platform scheduler symbol upsert consumer                                  |
| Purpose          | Send symbol snapshot/upsert results back to Platform-owned database state. |
| Related database | [Symbols](003-database.md#symbols)                                         |

### topic-sync-listings

The scheduler publishes an outbox-backed `ListingSyncCommand` with
`schemaVersion: 1`, a UUID `requestId` and the same UUID as `executionId`.
Ingestor consumes with a dedicated group, fetches the paginated VSDC sources and
commits the request offset after Kafka acknowledges the results and completion. See the
[listing contract](../../libs/contracts/proto/omni/contracts/job/v1/reviewed_listing_batch.proto).

### topic-import-listings

Ingestor publishes normalized source observations to Platform using the JSON
field names from [NormalizedListingBatch](../../libs/contracts/proto/omni/contracts/job/v1/reviewed_listing_batch.proto).
Schema version `2` carries the batch UUID and 1–10 observations within 256 KiB.
The publisher sends one record on a stable key. Platform maps source observations
to security, listing and event identities. Legacy `ReviewedListingBatch` records
with schema version `1` still decode with their original IDs. For results carrying
`syncRequestId`, Platform applies eligible observations and logs rejected items.
Automatic directory observations are stored as evidence. A schema version `3`
`ListingSyncCompletion` on the same partition settles the corresponding execution
after the preceding result batches have been handled.
For batches without that correlation ID, all dry-run results must be applicable
or duplicate before Platform applies the batch. `ListingConsumer` uses a
factory in Platform's shared `KafkaConsumerConfig` to commit per record and
retry import failures before offset commit. Importer event receipts make a committed prefix
safe to replay. This topic has no EOD command or dataset output.

### topic-upsert-sectors

| Field            | Value                                                                      |
| ---------------- | -------------------------------------------------------------------------- |
| Topic key        | `topic-upsert-sectors`                                                     |
| Producer         | Ingestor                                                                   |
| Consumer         | Platform scheduler sector upsert consumer                                  |
| Purpose          | Send sector snapshot/upsert results back to Platform-owned database state. |
| Related database | [Sectors](003-database.md#sectors)                                         |

### topic-sync-job-status

Analyzer's [Indicator runtime pilot](../plans/WRK-worker-throughput/design.md#indicator-runtime-pilot)
uses the existing status contracts. With concurrency enabled, eligible
VERSIONED commands for different output files can overlap. The worker commits an
offset batch after terminal acknowledgments and stops commits on an interrupted
assignment. Sequential processing remains the default.

Worker receipt follow-up (2026-11-06): Analyzer shared consumers and Ingestor
publish RUNNING after receiving an identifiable command and await that status ACK
before handler work. RUNNING has startedAt, null finishedAt and
metaJson.workerStarted=true; it grants neither completion nor READY and cannot
commit the command offset. Terminal statuses require finishedAt and retain
output/registration-before-SUCCESS and terminal-ACK-before-commit ordering.
Java already accepts RUNNING and the canonical execution enum includes it; no
protobuf field or generated file changes. See [request settlement and paired
deployment](../references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

[Planned OPS-01 timing](../plans/OPS-operator-trust/design.md#ops-01-timing-metadata-design)
adds optional worker timestamps to status `metaJson.timing.worker` for both
legacy status and enrolled completion. The RUNNING receipt precedes handler
processing. [OPS-01.d](../plans/OPS-operator-trust/design.md#retire-legacy-execution-startedat)
retires `startedAt` from active producers after compatible reader rollout
and retained-payload replay verification.

| Field            | Value                                                             |
| ---------------- | ----------------------------------------------------------------- |
| Topic key        | `topic-sync-job-status`                                           |
| Producer         | Ingestor and Analyzer workers                                     |
| Consumer         | Platform scheduler job status consumer                            |
| Purpose          | Report worker receipt and terminal execution metrics to Platform. |
| Related flow     | [Job execution](../architecture/flows/001-job-execution.md)       |
| Related database | [Job execution history](003-database.md#job-execution-history)    |

Status payloads must carry enough identity to update the correct child execution
and aggregate parent state. After CORE-07 the canonical fields are
`jobDefinitionId`, `executionId`, optional `parentExecutionId`, required
`workType`, required `workKey`, status, metrics, duration, `metaJson`, and optional
error details.

CORE-07 is an explicit breaking cutover: no backward-compatible `symbolKey` status
field, alias, fallback, or dual-write remains. Drain old outbox/topic messages,
snapshot PostgreSQL, manually clear execution history, then deploy Java and Python
producers/consumers together. Domain command payloads and signal notification content may retain
`symbolKey` when it has genuine symbol meaning, but status correlation uses only
`executionId` plus canonical `workType`/`workKey`.

Every scheduler job payload also carries the same required `workType` and
`workKey`. Workers copy those fields unchanged into receipt and terminal status messages;
they do not derive execution identity from `symbolKey`, `exchange`, `sectorCode`,
strategy, or arbitrary metadata. Platform rejects a child status whose work
identity does not match the persisted child execution.

Worker error statuses must preserve useful request context in `metaJson`. Do not replace failure metadata with only `recordsProcessed = 0`; include safe orthogonal fields such as timeframe, strategy, evaluation date, sector universe/focus, prediction horizons, and the actual error message when available. Generic status builders must not copy `symbolKey`, `exchange`, sector codes, or arbitrary key fields into execution identity extras.

The implementation remains `verification_pending` until the final pushed PR #16
head has successful exact-head CI and all repository gates are green. The
maintenance-window drain/manual-cleanup/deploy sequence is documented in the
[CORE-07 hard-cutover runbook](../operations/001-p1-i4-hard-cutover.md); implementation
verification did not deploy or modify production.

### topic-sync-indicators

| Field           | Value                                                                      |
| --------------- | -------------------------------------------------------------------------- |
| Topic key       | `topic-sync-indicators`                                                    |
| Producer        | Platform scheduler indicator job producer                                  |
| Consumer        | Analyzer indicator worker                                                  |
| Purpose         | Compute technical indicators from EOD Parquet and write indicator Parquet. |
| Related flow    | [Indicator and signal](../architecture/flows/003-indicator-signal.md)      |
| Related storage | [`indicators`](002-data-lake.md#indicators)                                |

### topic-sync-signals

| Field           | Value                                                                 |
| --------------- | --------------------------------------------------------------------- |
| Topic key       | `topic-sync-signals`                                                  |
| Producer        | Platform scheduler signal job producer                                |
| Consumer        | Analyzer signal worker                                                |
| Purpose         | Compute signal history/current-state records from EOD and indicators. |
| Related flow    | [Indicator and signal](../architecture/flows/003-indicator-signal.md) |
| Related storage | [`signals`](002-data-lake.md#signals)                                 |

### topic-evaluate-signals

| Field        | Value                                                                   |
| ------------ | ----------------------------------------------------------------------- |
| Topic key    | `topic-evaluate-signals`                                                |
| Producer     | Platform scheduler signal-evaluation job producer                       |
| Consumer     | Analyzer signal evaluation worker                                       |
| Purpose      | Evaluate signal outcomes after forward-return windows become available. |
| Related flow | [Indicator and signal](../architecture/flows/003-indicator-signal.md)   |

### topic-signal-notifications

| Field        | Value                                                                                   |
| ------------ | --------------------------------------------------------------------------------------- |
| Topic key    | `topic-signal-notifications`                                                            |
| Producer     | Analyzer                                                                                |
| Consumer     | Platform notification module                                                            |
| Purpose      | Publish signal transitions and eligible newly persisted daily results for notification. |
| Related flow | [Indicator and signal](../architecture/flows/003-indicator-signal.md)                   |

The JSON payload keeps `signalChanged` as the truthful state-transition flag and
adds the optional `newSignalDate` flag. `newSignalDate=true` means Analyzer has
persisted the first row for the exact `(symbolKey, strategy, timeframe,
signalDate)` key; a same-date recalculation/upsert sets it to false. Platform
accepts a notification when either flag is true and treats an absent
`newSignalDate` as false for existing producers/messages. Analyzer publishes
unchanged results under this exception only for newly persisted daily
`CONFIRMED_TREND_EQUALS` rows. Component strategies remain transition-only.

### topic-precompute-symbol-features

| Field           | Value                                                                    |
| --------------- | ------------------------------------------------------------------------ |
| Topic key       | `topic-precompute-symbol-features`                                       |
| Producer        | Platform scheduler sector-wave producer                                  |
| Consumer        | Analyzer sector-wave worker                                              |
| Purpose         | Precompute symbol-level features used by sector aggregation and ranking. |
| Related flow    | [Sector wave](../architecture/flows/004-sector-wave.md)                  |
| Related storage | [`symbol-features`](002-data-lake.md#symbol-features)                    |

### topic-precompute-sector-features

| Field           | Value                                                   |
| --------------- | ------------------------------------------------------- |
| Topic key       | `topic-precompute-sector-features`                      |
| Producer        | Platform scheduler sector-wave producer                 |
| Consumer        | Analyzer sector-wave worker                             |
| Purpose         | Aggregate symbol features into sector-level datasets.   |
| Related flow    | [Sector wave](../architecture/flows/004-sector-wave.md) |
| Related storage | [`sector-features`](002-data-lake.md#sector-features)   |

### topic-sector-rotation-backtest

| Field           | Value                                                                     |
| --------------- | ------------------------------------------------------------------------- |
| Topic key       | `topic-sector-rotation-backtest`                                          |
| Producer        | Platform scheduler sector-rotation backtest producer                      |
| Consumer        | Analyzer sector-wave worker                                               |
| Purpose         | Run sector rotation backtests from precomputed sector features.           |
| Related flow    | [Sector wave](../architecture/flows/004-sector-wave.md)                   |
| Related storage | [`sector-rotation-backtests`](002-data-lake.md#sector-rotation-backtests) |

### topic-sector-transition-analyze

| Field           | Value                                                                                                                                                                                                                                                   |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Topic key       | `topic-sector-transition-analyze`                                                                                                                                                                                                                       |
| Producer        | Platform scheduler Sector Transition analysis producer                                                                                                                                                                                                  |
| Consumer        | Analyzer Sector Transition analysis worker                                                                                                                                                                                                              |
| Purpose         | Generate T-anchored Sector Transition predictions, probabilities, and private decisions.                                                                                                                                                                |
| Related flow    | [Sector wave deferred research](../architecture/flows/004-sector-wave.md#deferred-research-sector-transition-and-recommendation)                                                                                                                        |
| Related storage | [`sector-transition-predictions`](002-data-lake.md#sector-transition-predictions), [`sector-transition-decisions`](002-data-lake.md#sector-transition-decisions), [`sector-transition-probabilities`](002-data-lake.md#sector-transition-probabilities) |

Expected payload fields are job identity, `source`, `evaluationDate`, resolved-universe `sectorCodes`, resolved `focusSectorCodes`, `sectorLevel`, `timeframe`, `strategy`, `predictionHorizons`, and `metadata`. `sectorCodes = []` means all eligible sectors at `sectorLevel` only in Platform Sector Transition job config; Platform resolves the concrete universe before publishing. `focusSectorCodes = []` resolves to the full universe, while a non-empty focus must be a subset of the resolved universe. The payload must not carry bucket names or object paths. Decisions produced by this job are `PRIVATE_INTERNAL` research outputs.

Sector Transition failure statuses must preserve enough metadata for actionable Platform notifications: `evaluationDate`, `sectorCodes`, `focusSectorCodes`, `sectorLevel`, `timeframe`, `strategy`, `predictionHorizons`, `recordsProcessed = 0`, and the actual analyzer error message. Platform renders failed analysis notifications through a job-specific notification policy rather than through scheduler producer logic.

### topic-sector-transition-evaluate-outcomes

| Field           | Value                                                                                                                            |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Topic key       | `topic-sector-transition-evaluate-outcomes`                                                                                      |
| Producer        | Platform scheduler Sector Transition outcome-evaluation producer                                                                 |
| Consumer        | Analyzer Sector Transition outcome-evaluation worker                                                                             |
| Purpose         | Evaluate realized outcomes for prior Sector Transition predictions without rewriting them.                                       |
| Related flow    | [Sector wave deferred research](../architecture/flows/004-sector-wave.md#deferred-research-sector-transition-and-recommendation) |
| Related storage | [`sector-transition-outcomes`](002-data-lake.md#sector-transition-outcomes)                                                      |

Expected payload fields match `topic-sector-transition-analyze`, including resolved-universe `sectorCodes` and resolved `focusSectorCodes`. **For outcomes, evaluationDate/businessDate denotes scan day D**, while stored prediction/output `evaluation_date` is its origin T. The worker scans eligible saved predictions T < D, scores horizons mature by D and appends only missing outcome identities; it never triggers ANALYZE. A valid-empty scan returns SUCCESS, recordsProcessed=0 and resultReason (NO_PREDICTIONS, NO_ELIGIBLE_PREDICTIONS, NO_MATURED_PREDICTIONS or ALREADY_EVALUATED), without writing an empty dataset. Appends use OUTCOMES_APPENDED. Status metadata adds asOfDate and evaluationDateRole=AS_OF_DATE, preserving atomic attribution. Invalid data/conflicts remain ERROR with domain context. Prediction rows and prior outcomes are not rewritten; no wire field, key encoding or topic changes. Coordinate worker rollout for this semantic change. See [source boundary](../plans/DAG-dispatch-and-listings/design.md#sector-transition-outcomes-as-of-correction--2026-10-30).

## Shared Configuration

| Config                          | Path                                                                                                                                                   |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Topic names                     | [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)                                                                                       |
| Java producer/consumer messages | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/messaging`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/messaging) |
| Java producers                  | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/producers`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/producers) |
| Java consumers                  | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers) |
| Python shared messaging         | [`libs/py-common/py_common/messaging`](../../libs/py-common/py_common/messaging)                                                                       |
| Python Kafka helpers            | [`libs/py-common/py_common/kafka`](../../libs/py-common/py_common/kafka)                                                                               |

## Payload Boundary Rules

- Use stable job identity fields so Platform can update execution state.
- Keep dataset routing out of Kafka payloads; use shared S3 path builders instead.
- Keep field names and semantics compatible across Java and Python.
- Add validation at the consumer boundary.
- Include error details in status events without leaking credentials or provider secrets.
