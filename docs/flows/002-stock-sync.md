# Stock Sync Flow

Planned [listing-aware EOD backfill](../plans/030-static-graph-dispatch-planner.md#eod-listing-history-follow-up)
uses confirmed historical listings to admit covered EOD work without a fresh
Symbols ancestor. The current flow and scheduled dependency tree below still
apply to existing execution paths.

## I10 output publication

For enrolled EOD attempts, Ingestor checks day-scoped output evidence before
writing Parquet, then validates read-back. Newly declared work sends one Kafka
completion with terminal status and output evidence. Older commands retain
registration followed by terminal status. Platform commits eligible PostgreSQL
READY last. Preflight rejection leaves canonical bytes unchanged. A later
write/read-back or ACK failure grants no new READY. Missing exact-date EOD never
means no-trade. See the [end-to-end flow](007-p14-end-to-end.md) and
[completion contract](../reference/018-i10-worker-completion.md).

Historical local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
This November 1 checkpoint predates the [P14-I10 session-scope completion](../reference/019-i10-review-20261111.md#november-24-owner-verified-completion).

Symbols classification repair: provider sector lookup failure preserves previous
classification and reports the existing partial warning; it does not replace stale
classification with nulls or turn partial data into a blocking failure.

Atomic stock bootstrap repair (2026-10-29): missing/empty output retains fetched
history through the requested day (provider limit 10,000); existing output updates
only that day. Missing requested-day data fails before write. Disposable integration
no longer seeds EOD history before running ingestion. This was the historical I8 verification-pending handoff; the current closure is linked above.

Historical P14 source delivery (2026-10-30): **I8/I9 verification_pending**.
I9.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and I8 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../plans/030-static-graph-dispatch-planner.md#i9-full-source-delivery-and-review-handoff--2026-10-30).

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

| Topic                                                                               | Direction           | Purpose                                         |
| ----------------------------------------------------------------------------------- | ------------------- | ----------------------------------------------- |
| [`topic-sync-stock-prices`](../data/001-kafka-contracts.md#topic-sync-stock-prices) | Platform → Ingestor | Request EOD price sync for one symbol/task.     |
| [`topic-sync-symbols`](../data/001-kafka-contracts.md#topic-sync-symbols)           | Platform → Ingestor | Request symbol metadata sync.                   |
| [`topic-sync-job-status`](../data/001-kafka-contracts.md#topic-sync-job-status)     | Ingestor → Platform | Report job execution outcome.                   |
| [`topic-upsert-symbols`](../data/001-kafka-contracts.md#topic-upsert-symbols)       | Ingestor → Platform | Project symbol metadata into Platform database. |
| [`topic-upsert-sectors`](../data/001-kafka-contracts.md#topic-upsert-sectors)       | Ingestor → Platform | Project sector metadata into Platform database. |

## Datasets

| Dataset                                       | Producer | Consumer                           | Path                            |
| --------------------------------------------- | -------- | ---------------------------------- | ------------------------------- |
| [`symbols`](../data/002-data-lake.md#symbols) | Ingestor | Analyzer, Platform projection path | `symbols/{exchange}.parquet`    |
| [`eod`](../data/002-data-lake.md#eod)         | Ingestor | Analyzer                           | `eod/{exchange}/{code}.parquet` |

## Responsibilities

| Component     | Does                                                                                                                  | Does not do                                                                                 |
| ------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Platform      | Schedules stock/symbol sync jobs, creates execution records, publishes Kafka commands, consumes status/upsert events. | Does not fetch external provider data or route workers by S3 object path in Kafka messages. |
| Ingestor      | Fetches provider data, normalizes records, derives paths, merges Parquet, publishes status/upsert events.             | Does not own Platform database schema or scheduler state.                                   |
| Data provider | Supplies external market data.                                                                                        | Does not define Omni contracts.                                                             |
| MinIO/S3      | Stores Parquet datasets.                                                                                              | Does not own schema evolution decisions.                                                    |

## Seeded Dependency Tree

Platform seeds stock-sync dependency metadata in [`JobDefinitionConfig.java`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/constants/JobDefinitionConfig.java). This metadata is for visibility only and does not yet block or sequence scheduler dispatch.

```mermaid
flowchart TD
  SyncSymbols["SYNC_SYMBOLS"] --> Symbols[(symbols)]
  SyncSymbols --> Sectors[(sectors)]
  Symbols --> SyncStockPrice["SYNC_STOCK_PRICE"]
  Sectors --> SyncStockPrice
  SyncStockPrice --> EOD[(eod)]
```

## Object Path Rule

Kafka job messages should carry business identity such as `symbolKey`, `source`, job identifiers, and metadata. They should not carry bucket or object path routing fields. Ingestor derives storage paths from shared path builders backed by [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml).

## Source Links

| Area                            | Path                                                                                                                                                   |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Ingestor stock handlers         | [`apps/ingestor/app/handlers`](../../apps/ingestor/app/handlers)                                                                                       |
| Ingestor stock clients          | [`apps/ingestor/app/stocks`](../../apps/ingestor/app/stocks)                                                                                           |
| Platform stock/symbol producers | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/producers`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/producers) |
| Platform upsert consumers       | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers) |
| Shared path config              | [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml)                                                                                   |
| Shared topic config             | [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)                                                                                       |
