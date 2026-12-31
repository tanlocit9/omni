# Ingestor Service

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../docs/references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

## Current operation - November 19

Run `nx run ingestor:sync`, then `nx run ingestor:serve -- --port 8001` from the
workspace root after configuring provider, Kafka, storage and private proof API
access. The root `omni:dev` target includes Ingestor with HMR.

SYNC_SYMBOLS collects and validates every provider page, upserts complete attributes
by (exchange, code) into Parquet, reads back the persisted result, then publishes
symbol/sector batches. Missing codes or attributes are retained; absence from a
provider response is not evidence to deactivate a Platform symbol. Provider count
warnings remain visible and do not certify a complete source universe.

For EOD, new backfill commands use metadata.backfillPolicy.dataPolicy:
PREFER_EXISTING reuses actual requested-day rows or fetches missing rows; REFRESH
fetches the provider and fails on missing/failed provider-day output without a
cached-row fallback. Already emitted commands retain legacy policy semantics.
Exact-day validation, immutable-version evidence where required and completion
before terminal acknowledgement remain unchanged.

Active readiness is PostgreSQL-only; missing proofs/API/bytes wait or fail without
JSON fallback. SYNC_SYMBOLS is available in the bounded goals API for a configured
exchange's current snapshot, including weekends; that exception does not permit
weekend EOD. No generic manual trigger or schedule is enabled by these instructions.
See the [goal API](../../docs/references/009-indicators-backfill.md),
[data policy](../../docs/references/013-backfill-attempt-and-data-policy.md) and
[PostgreSQL-only scope](../../docs/references/020-i10-postgres-only-cutover.md).

Ingestor is the Python worker service for external market-data ingestion and raw/normalized Parquet dataset maintenance. Its Nx project name is `ingestor` and its source path is [`apps/ingestor`](.).

## Responsibility

Ingestor consumes Platform sync jobs, fetches external provider data, normalizes records, updates data-lake Parquet files, and publishes job status plus symbol/sector upsert events.

## Owns

Command consumption uses the shared
[manual offset contract](../../docs/contracts/001-kafka-contracts.md#python-command-offset-ownership).
Startup preserves queued records; failed handling/status publication leaves the
command uncommitted. Shared supervision retries the complete cleaned-up session
with 5–60 second backoff; `/health` returns 503 before readiness/during recovery.
One Ingestor process runs a Symbols consumer and a price consumer concurrently.
EOD and Intraday EOD stay in the same sequential consumer loop. Both consumers
use the existing `omni-ingestor-sync-jobs`
group and commit each command after terminal acknowledgment. This topology is
scoped to a single replica.
Poison records remain uncommitted and require explicit disposition.
Symbol classification warnings now emit SUCCESS with logged and persisted
`metaJson` warning/result diagnostics; actual errors remain ERROR.

- External stock data provider clients.
- Symbol and EOD ingestion handlers.
- Provider data normalization.
- Raw/normalized Parquet updates for `symbols` and `eod` datasets.
- Ingestor-side Kafka consumer/producer behavior.

## Does Not Own

- Platform scheduler state or PostgreSQL migrations.
- Indicator, signal, or Sector Wave analytical calculations.
- Platform notification delivery.
- Shared Python abstractions that belong in [`libs/py-common`](../../libs/py-common).

## What this service DOES

- Consumes stock-price and symbol sync Kafka jobs.
- Fetches the VSDC directory and transfer table on a
  [listing sync request](../../docs/architecture/flows/002-stock-sync.md#listing-sync) and
  publishes normalized batches to Platform. The reviewed batch target accepts
  additional evidence such as exchange notices.
- Fetches market data from configured provider clients.
- Derives S3 paths from shared path builders.
- Reads, merges, deduplicates, and writes Parquet files.
- Publishes job status and metadata upsert events.

## What this service DOES NOT do

- It does not compute analytical outputs.
- It does not mutate Platform database tables directly.
- It does not accept bucket/object path routing fields in Kafka job messages.
- It does not own Kafka topic names outside shared config.

## Entry Points

| Entry point                                                    | Purpose                       |
| -------------------------------------------------------------- | ----------------------------- |
| [`main.py`](main.py)                                           | Service entry point.          |
| [`app/kafka_consumer.py`](app/kafka_consumer.py)               | Kafka consumer orchestration. |
| [`app/handlers/stock_prices.py`](app/handlers/stock_prices.py) | Stock-price sync handler.     |
| [`app/handlers/symbols.py`](app/handlers/symbols.py)           | Symbol/sector sync handler.   |

## Main Modules

| Module                               | Purpose                                                  |
| ------------------------------------ | -------------------------------------------------------- |
| [`app/handlers`](app/handlers)       | Business handlers for sync jobs.                         |
| [`app/stocks`](app/stocks)           | Provider clients, registry, normalization, sector cache. |
| [`app/messaging`](app/messaging)     | Ingestor messaging contracts/status helpers.             |
| [`app/storage`](app/storage)         | Storage integration glue.                                |
| [`app/settings.py`](app/settings.py) | Ingestor runtime settings and shared config access.      |

## Consumes

See [Kafka contracts](../../docs/contracts/001-kafka-contracts.md).

| Topic                     | Purpose                       |
| ------------------------- | ----------------------------- |
| `topic-sync-stock-prices` | Request EOD stock-price sync. |
| `topic-sync-symbols`      | Request symbol metadata sync. |
| `topic-sync-intraday-eod` | Request intraday EOD sync.    |

## Produces

See [Kafka contracts](../../docs/contracts/001-kafka-contracts.md).

| Topic                   | Purpose                              |
| ----------------------- | ------------------------------------ |
| `topic-sync-job-status` | Report sync job outcome.             |
| `topic-upsert-symbols`  | Project symbol snapshot to Platform. |
| `topic-upsert-sectors`  | Project sector snapshot to Platform. |

## Storage

Ingestor owns these Parquet datasets. See [Data lake](../../docs/contracts/002-data-lake.md).

| Dataset   | Role                                      |
| --------- | ----------------------------------------- |
| `symbols` | Symbol metadata by exchange.              |
| `eod`     | EOD price history by exchange and symbol. |

## Important Flows

Symbol synchronization collects every provider page before storage. It upserts
full attributes by `(exchange, code)` into the exchange Parquet, retaining prior
symbols and non-null attributes absent from the response. It then reads back and
checks the persisted rows before sending symbol/sector batches to Platform.
Failed pages or failed read-back prevent batch publication. Count mismatches
remain warnings, with fetched/persisted counts in result metadata. Platform treats
the batch as upserts; absent codes are not evidence for automatic deactivation.
This does not reconstruct symbols already missing from both provider and Parquet.

- [Stock sync](../../docs/architecture/flows/002-stock-sync.md)
- [Job execution](../../docs/architecture/flows/001-job-execution.md)

## Run locally and dependency management

### Inspect targets first

```bash
nx show project ingestor
```

### Install and sync dependencies (recommended)

After adding or changing a dependency in `pyproject.toml`, run:

```bash
nx run ingestor:install
nx run ingestor:lock
```

These targets install dependencies and update lockfiles to ensure consistent environments across development and CI/CD.

### Run the service:

````

```bash
nx run ingestor:serve
````

Run with hot reload when developing manually:

```bash
nx run ingestor:serve-hmr
```

## Test

```bash
nx run ingestor:test
nx run ingestor:lint
nx run ingestor:format
```

The VNDirect HTTP fixture returns `429 Too Many Requests` with
`Retry-After: 30`. It checks that an atomic EOD fetch publishes a terminal
error without writing Parquet, registering output, or advancing the offset.
The DAG fixture can inject the same response with its `rate-limit-stock`
control. This fixture exercises a provider failure after dispatch.

The real object-storage publication gate requires the healthy MinIO service from
[`docker-compose.infra.yaml`](../../docker-compose.infra.yaml). It creates and
removes an isolated bucket and verifies exact Parquet identity, immutable manifest
publication, READY-last replacement, and preservation of the prior READY pointer
after an injected replacement failure:

```bash
nx run ingestor:test-integration
```

## Shared Contracts

| Contract                             | Source                                                               |
| ------------------------------------ | -------------------------------------------------------------------- |
| Kafka topics                         | [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)     |
| S3 paths                             | [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml) |
| Shared Python runtime/config/storage | [`libs/py-common`](../../libs/py-common)                             |

## Historical implementation checkpoints

The dated notes below preserve their original source and verification boundaries.
The current operation/contracts section above supersedes older manifest-default,
shadow authority, retired API-policy and increment-status descriptions. Historical
passes do not certify the present checkout, runtime or deployment.

[PostgreSQL readiness is the active shared default](../../docs/references/020-i10-postgres-only-cutover.md).
Configure its authenticated private API; missing proof/bytes must wait or fail
without JSON fallback. Retirement of global discovery does not make unregistered
historical dates READY or change provider/enrollment/publication semantics.

New enrolled EOD commands use [one terminal completion](../../docs/references/018-i10-worker-completion.md)
after validated writes. Errors have no output evidence; old commands keep two messages.

DAG-10 [versioned EOD commands](../../docs/references/017-i10-versioned-storage.md) read
existing EOD from the claim-frozen accepted base before deciding reuse/refresh.
PUT captures/read-validates its immutable backend version before registration.
Workers require externally configured bucket versioning; they never enable it.

Atomic SYNC_SYMBOLS accepts current Saturday/Sunday snapshots, matching Platform
projection for historical backfills. This exception does not permit weekend EOD
work or weaken identity validation. See [the correction and retry boundary](../../docs/references/009-indicators-backfill.md#current-symbols-snapshots-on-weekends---2026-11-07).

The Kafka router ACKs a RUNNING worker receipt before entering a job handler.
Receipt failure prevents provider work and command offset advancement; terminal
output/status ordering remains unchanged. See [paired lifecycle behavior](../../docs/references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

[Indicators backfill](../../docs/references/013-backfill-attempt-and-data-policy.md)
attaches explicit PREFER_EXISTING/REFRESH data policy. Default/rerun reuses actual
covered Parquet day rows or fetches missing days. Force always fetches provider
data; missing provider-day output fails without falling back to old rows. Queued
commands without dataPolicy preserve old force behavior. Both branches still
validate/register before SUCCESS; existing merge keys and unrelated history remain.

DAG-10 scoped-data revision (2026-11-03): READY covers exact work rows in canonical
Parquet, with row-scoped versions and frozen work-proof input reads. Other days or
symbols in the same file are independent; whole-file snapshots are not required
for new enrollment. Query executes validated READY rows from the checked buffer.
Deploy matched Platform/shared Python adapters; defaults remain manifest/off.
See [current scope and gates](../../docs/references/007-p14-i10-work-identity.md).

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. Consolidated V19 and the private work lookup
are documented in the [current identity handoff](../../docs/references/007-p14-i10-work-identity.md). DAG-10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../docs/references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../../docs/references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../docs/references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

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
[full contract, impact and review handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: Pending DAG-08 covers supported per-job atomic scope and dated-provider semantics. SYNC_SYMBOLS remains exchange-scoped; exact historical capability cannot be inferred from recent-record fetches. DAG-09 keeps source/config/offset compatibility during consolidation.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../../docs/plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).
