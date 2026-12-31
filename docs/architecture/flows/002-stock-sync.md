# Stock Sync Flow

DAG-11 syncs current VSDC observations and transfer history into Platform's dated
listing timeline. DAG-12 has an internal Platform preview that derives EOD candidates
from that timeline. Storage admission and dispatch remain planned.

Planned [listing-aware EOD backfill](../../plans/DAG-dispatch-and-listings/design.md#eod-listing-history-follow-up)
resolves exchange and ticker per business date from Platform's VSDC-backed
timeline of current and historical listings, then publishes the existing EOD
command through the outbox. For this branch, listing eligibility comes from
the timeline, without a `symbols.is_active` membership check. The branch omits
a fresh Symbols ancestor and waits if the target lacks a compatible, accepted,
non-empty VERSIONED merge base. The current worker and scheduled dependency
tree below continue to apply.

<a id="listing-sync"></a>

## Sync listings from VSDC

Listings Management reads the seven-field VSDC directory and transfer arrays
stored in listing_import_event. It ignores unrelated evidence formats and returns
only display fields. The latest observation per ISIN is ordered by observation
date, retrieval time and revision. Totals describe the observed directory,
including unknown statuses. Transfers are effective-date notices, not confirmed
trading sessions. These reads never create facts or change eligibility.

Open **Operations → Listings** and select **Sync Listings**. Platform accepts
the request with an operator-scoped `Idempotency-Key` and commits the execution
and scheduler outbox entry together. Console displays the request ID after that
commit. The scheduler claims the outbox entry and publishes to
`topic-sync-listings`. Ingestor fetches the paginated VSDC securities directory and
transfer table, normalizes the observations, and returns them over
`topic-import-listings`. Platform resolves identities and writes eligible facts
to PostgreSQL. Invalid rows are skipped independently. Look up the request ID in
Platform and Ingestor logs for applied revisions or skipped items. Ingestor sends
a completion message after its result batches on the same Kafka partition.
Platform records completion after processing the preceding batches. Identical
evidence can be replayed safely.

Automatic directory observations retain the capture date and venue as source
evidence. The transfer table provides VSDC effective dates. Explicit exchange
notices received through the curated batch path supply the last and first
trading sessions and confirmed interruption dates. Unproven dates remain
`UNKNOWN`. This operation writes listing metadata only.

<a id="reviewed-listing-batch"></a>

## Reviewed listing batch

The reviewed JSON fallback accepts exchange notices or curated VSDC records.
Ingestor normalizes ticker, ISIN, venue, status and
dates before publishing observations to Kafka. Each observation keeps its
original source payload, URL and retrieval timestamp. Platform resolves the
internal IDs, validates the batch with `dryRun`, applies eligible events and
serves the dated timeline from PostgreSQL. This path handles listing metadata.

Use the [synthetic source fixture](../../../libs/contracts/fixtures/reviewed-listing-source.json)
as the input format. The file has an `observations` array. Use `DIRECTORY` for a
current observation, `TRANSFER` for a VSDC effective date, and `EXCHANGE_NOTICE`
for explicit last/first sessions and any confirmed `noTradeDates`. Each session
date produces a fact for that date only. A transfer record alone leaves session
coverage unknown. Ingestor derives `batchId`; Platform derives the event and
fact IDs and reuses security/listing IDs from storage where available.

The Ingestor target validates and normalizes the file without Kafka by default.
Pass an absolute path because Nx runs the target from `apps/ingestor`.

```powershell
nx run ingestor:publish-listing-batch --args='C:/data/reviewed-listings.json'
```

For an approved rollout, provision `topic-sync-listings` for Platform to publish
and Ingestor to consume. Provision `topic-import-listings` for Ingestor to
publish and Platform to consume. If the old
`topic-import-reviewed-listings` was used, pause its publisher and drain pending
records with the old Platform version before switching. Kafka tracks offsets per
topic and partition, so the consumer group starts on the new topic independently.
Stop the old Platform version, apply V28, and start the matching Platform and
Ingestor versions before publishing the normalized batch. Pass
`--publish` in the target arguments once Platform is ready. Check the result by
batch ID. Kafka producer acknowledgment confirms delivery to Kafka. Successful
application logs the revisions, and batches requiring review log a warning.
Replay the same file after a transient failure. Review unresolved events before
resubmitting them.

Retain Platform support for the `VSDC` source and `SYNC_LISTINGS` job type during a
rollback after the first request has been accepted. Those values are persisted in
the existing scheduler tables.

## DAG-10 output publication

For enrolled EOD attempts, Ingestor checks day-scoped output evidence before
writing Parquet, then validates read-back. Newly declared work sends one Kafka
completion with terminal status and output evidence. Older commands retain
registration followed by terminal status. Platform commits eligible PostgreSQL
READY last. Preflight rejection leaves canonical bytes unchanged. A later
write/read-back or ACK failure grants no new READY. Missing exact-date EOD never
means no-trade. See the [end-to-end flow](007-p14-end-to-end.md) and
[completion contract](../../references/018-i10-worker-completion.md).

Historical local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
This November 1 checkpoint predates the [DAG-10 session-scope completion](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).

Symbols classification repair: provider sector lookup failure preserves previous
classification and reports the existing partial warning; it does not replace stale
classification with nulls or turn partial data into a blocking failure.

Atomic stock bootstrap repair (2026-10-29): missing/empty output retains fetched
history through the requested day (provider limit 10,000); existing output updates
only that day. Missing requested-day data fails before write. Disposable integration
no longer seeds EOD history before running ingestion. This was the historical DAG-08 verification-pending handoff; the current closure is linked above.

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Stock sync moves external market data into Omni's Parquet data lake and projects symbol/sector metadata back into Platform state.

## Flow

```mermaid
sequenceDiagram
  participant Platform as Platform Scheduler
  participant Kafka as Kafka
  participant Ingestor as Ingestor
  participant Provider as Data Provider
  participant Lake as MinIO / Parquet
  participant Status as Platform Status Consumer
  participant DB as PostgreSQL

  Platform->>Kafka: topic-sync-stock-prices or topic-sync-symbols
  Kafka->>Ingestor: Deliver sync command
  Ingestor->>Provider: Fetch external data
  Ingestor->>Lake: Read existing Parquet
  Ingestor->>Lake: Merge/deduplicate/write Parquet
  Ingestor->>Kafka: topic-sync-job-status
  opt Symbol or sector projection
    Ingestor->>Kafka: topic-upsert-symbols / topic-upsert-sectors
  end
  Kafka->>Status: Deliver status/upsert events
  Status->>DB: Update execution, symbols, sectors
```

## Compact Flow

```text
Platform
 → Kafka
 → Ingestor
 → Data Provider
 → Parquet
 → Status
 → Platform
```

## Topics

| Topic                                                                                       | Direction           | Purpose                                         |
| ------------------------------------------------------------------------------------------- | ------------------- | ----------------------------------------------- |
| [`topic-sync-stock-prices`](../../contracts/001-kafka-contracts.md#topic-sync-stock-prices) | Platform → Ingestor | Request EOD price sync for one symbol/task.     |
| [`topic-sync-symbols`](../../contracts/001-kafka-contracts.md#topic-sync-symbols)           | Platform → Ingestor | Request symbol metadata sync.                   |
| [`topic-sync-job-status`](../../contracts/001-kafka-contracts.md#topic-sync-job-status)     | Ingestor → Platform | Report job execution outcome.                   |
| [`topic-upsert-symbols`](../../contracts/001-kafka-contracts.md#topic-upsert-symbols)       | Ingestor → Platform | Project symbol metadata into Platform database. |
| [`topic-upsert-sectors`](../../contracts/001-kafka-contracts.md#topic-upsert-sectors)       | Ingestor → Platform | Project sector metadata into Platform database. |

## Datasets

| Dataset                                               | Producer | Consumer                           | Path                            |
| ----------------------------------------------------- | -------- | ---------------------------------- | ------------------------------- |
| [`symbols`](../../contracts/002-data-lake.md#symbols) | Ingestor | Analyzer, Platform projection path | `symbols/{exchange}.parquet`    |
| [`eod`](../../contracts/002-data-lake.md#eod)         | Ingestor | Analyzer                           | `eod/{exchange}/{code}.parquet` |

## Responsibilities

| Component     | Does                                                                                                                  | Does not do                                                                                 |
| ------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Platform      | Schedules stock/symbol sync jobs, creates execution records, publishes Kafka commands, consumes status/upsert events. | Does not fetch external provider data or route workers by S3 object path in Kafka messages. |
| Ingestor      | Fetches provider data, normalizes records, derives paths, merges Parquet, publishes status/upsert events.             | Does not own Platform database schema or scheduler state.                                   |
| Data provider | Supplies external market data.                                                                                        | Does not define Omni contracts.                                                             |
| MinIO/S3      | Stores Parquet datasets.                                                                                              | Does not own schema evolution decisions.                                                    |

## Seeded Dependency Tree

Platform seeds stock-sync dependency metadata in [`JobDefinitionConfig.java`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/constants/JobDefinitionConfig.java). This metadata is for visibility only and does not yet block or sequence scheduler dispatch.

```mermaid
flowchart TD
  SyncSymbols["SYNC_SYMBOLS"] --> Symbols[(symbols)]
  SyncSymbols --> Sectors[(sectors)]
  Symbols --> SyncStockPrice["SYNC_STOCK_PRICE"]
  Sectors --> SyncStockPrice
  SyncStockPrice --> EOD[(eod)]
```

## Object Path Rule

Kafka job messages should carry business identity such as `symbolKey`, `source`, job identifiers, and metadata. They should not carry bucket or object path routing fields. Ingestor derives storage paths from shared path builders backed by [`configs/shared/s3-paths.yaml`](../../../configs/shared/s3-paths.yaml).

## Source Links

| Area                            | Path                                                                                                                                                      |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ingestor stock handlers         | [`apps/ingestor/app/handlers`](../../../apps/ingestor/app/handlers)                                                                                       |
| Ingestor stock clients          | [`apps/ingestor/app/stocks`](../../../apps/ingestor/app/stocks)                                                                                           |
| Platform stock/symbol producers | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/producers`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/producers) |
| Platform upsert consumers       | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers) |
| Shared path config              | [`configs/shared/s3-paths.yaml`](../../../configs/shared/s3-paths.yaml)                                                                                   |
| Shared topic config             | [`configs/shared/topics.yaml`](../../../configs/shared/topics.yaml)                                                                                       |
