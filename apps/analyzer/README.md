# Analyzer Service

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../docs/references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

## Current operation - November 19

Use `nx run analyzer:sync` and `nx run analyzer:serve -- --port 8000` from the
workspace root after configuring Kafka, storage and the private PostgreSQL proof
API. The root `omni:dev` target includes Analyzer with HMR.

Analyzer computes Indicators, Signals, evaluation and Sector Wave outputs. Platform
owns goal admission and scheduling; Analyzer reads exact frozen upstream attempts
and approved versions. The public goal's dataPolicy controls upstream EOD fetching,
not analytical identity or algorithms. New DAG-10 commands publish unified completion;
queued legacy commands keep their compatible ordering.

Active readiness is PostgreSQL-only: missing proof/API/bytes cannot fall back to
legacy JSON. SYNC_METADATA validates registered PostgreSQL outputs in this path;
it does not republish retired global metadata.json. Intraday confirmation is
UNAVAILABLE/MISSING_POSTGRES_INTRADAY_PROOF until a supported registration contract
exists. Historical manifest/shadow descriptions below are compatibility evidence.

Continuous fleet rollout/recovery qualification and
12-hour schedule activation are deferred under TD-020 for session-based operation;
per-scope frozen inputs, proof/byte validation, write safety and bounded recovery
remain required. No analytical strategy, schedule or deployment is activated here.
See [current authority](../../docs/references/020-i10-postgres-only-cutover.md),
[completion](../../docs/references/018-i10-worker-completion.md) and
[session operations](../../docs/technical-debt/020-session-runtime-operations.md).

Analyzer is the Python analytical worker/API service for indicators, signals, signal evaluation, and Sector Wave calculations. Its Nx project name is `analyzer` and its source path is [`apps/analyzer`](.).

## Pinned EOD backtest

Run the isolated latest-vintage replay from the workspace root:

```text
nx run analyzer:backtest --args="--latest-eod E:/path/to/manifest.json"
```

Use a UTF-8 `omni-latest-eod-backtest-v1` manifest next to one
`SYMBOL.parquet` per input. Set `group`, `warmup_start`, `first_entry`,
`last_entry`, `through`, `horizon_sessions` and `closed_dates`.
Each of the 1–20 unique entries in `snapshots` carries `code`, `exchange`,
`data_version`, `storage_version` and the Parquet `sha256`. Supply dated
exchange closures for the window. The runner uses weekday sessions and reads
only the named files. It validates adjusted OHLC, checks the byte digest,
and sends a reproducible JSON report to stdout.

Each alert uses only bars up to its own date. Later bars are used for scoring
and no new alerts enter after `last_entry`. Reports separate same-session
contacts, later touches, mature no-touch, censoring and missing evidence.
The manifest freezes the latest EOD vintage for the study. This mode has no
storage write, scheduler or service API entry point. The existing synthetic
mode continues to accept its own bundle format without `--latest-eod`.

## Responsibility

Analyzer owns analytical jobs that read Parquet inputs, compute derived datasets, write Parquet outputs, and publish job status or notification events back to Platform.

The earlier [shared-ancestor incident](../../docs/operations/004-job-run-admission-rollout.md#shared-ancestor-integration--2026-10-27)
is historical evidence. The current enrolled path validates frozen upstream
attempt/version proofs and exact bytes; it does not substitute latest discovery
for approved inputs. Full DAG-10 acceptance remains separate from this source contract.

## Owns

Kafka job services use the shared
[manual offset contract](../../docs/contracts/001-kafka-contracts.md#python-command-offset-ownership).
Broker-acknowledged terminal status precedes command commit. The
[metadata partial-result policy](../../docs/technical-debt/001-p3-i5-metadata-reconciliation.md#temporary-warning-policy--2026-10-26)
temporarily maps returned partial results to SUCCESS with a logged warning and
persisted `metaJson.result=PARTIAL_SUCCESS`, warning text and counters. Exceptions
remain ERROR/FAILED. Dataset READY checks remain enforced independently;
broker acknowledgement is not status application.

Enabled Kafka services recover cleaned-up sessions with shared 5–60 second
backoff, retaining their consumer group and committed offset. `/health` checks
every enabled service and returns 503 when a consumer is failed or recovering.
Cancellation stops retries; poison records are not skipped or committed.

- Technical indicator calculation jobs.
- Market signal calculation and signal-history persistence.
- Signal evaluation jobs.
- Sector Wave symbol-feature, sector-feature, and sector-rotation backtest jobs.
- Analyzer HTTP endpoints for synchronous calculation entry points.
- Analyzer-side Kafka consumers/producers.

## Does Not Own

- Stock-price ingestion from external providers.
- Platform scheduler state or PostgreSQL migrations.
- Symbol/sector database projection ownership.
- Shared infrastructure abstractions that belong in [`libs/py-common`](../../libs/py-common).

## What this service DOES

- Reads EOD, indicator, signal, and feature Parquet datasets.
- Computes indicators, signals, sector features, rankings, and backtests.
- Writes analytical Parquet outputs.
- Publishes job status to `topic-sync-job-status`.
- Publishes signal notification events when signal transitions should be delivered.

## What this service DOES NOT do

- It does not write Platform PostgreSQL tables directly.
- It does not fetch raw provider EOD data.
- It does not own Kafka topic literals; topic names come from shared config.
- It does not hard-code object-store paths outside shared path builders.

## Entry Points

| Entry point                                                          | Purpose                             |
| -------------------------------------------------------------------- | ----------------------------------- |
| [`main.py`](main.py)                                                 | Service-level FastAPI entry point.  |
| [`app/main.py`](app/main.py)                                         | FastAPI app/router setup.           |
| [`app/indicators/kafka.py`](app/indicators/kafka.py)                 | Indicator Kafka worker lifecycle.   |
| [`app/signals/kafka.py`](app/signals/kafka.py)                       | Signal Kafka worker lifecycle.      |
| [`app/signals/evaluation_kafka.py`](app/signals/evaluation_kafka.py) | Signal evaluation Kafka lifecycle.  |
| [`app/sector_wave/kafka.py`](app/sector_wave/kafka.py)               | Sector Wave Kafka worker lifecycle. |

## Main Modules

| Module                                 | Purpose                                                          |
| -------------------------------------- | ---------------------------------------------------------------- |
| [`app/calculations`](app/calculations) | Core calculation utilities.                                      |
| [`app/indicators`](app/indicators)     | Indicator messages, handlers, Kafka integration.                 |
| [`app/signals`](app/signals)           | Signal messages, strategy, storage, handlers, evaluation.        |
| [`app/sector_wave`](app/sector_wave)   | Sector Wave messages, calculations, handlers, Kafka integration. |
| [`app/storage`](app/storage)           | Analyzer storage factory glue.                                   |
| [`app/adapters`](app/adapters)         | Infrastructure adapters.                                         |
| [`app/settings.py`](app/settings.py)   | Analyzer runtime settings and shared config access.              |

## Consumes

See [Kafka contracts](../../docs/contracts/001-kafka-contracts.md).

| Topic                              | Purpose                              |
| ---------------------------------- | ------------------------------------ |
| `topic-sync-indicators`            | Compute indicators.                  |
| `topic-sync-signals`               | Compute signals.                     |
| `topic-evaluate-signals`           | Evaluate signal outcomes.            |
| `topic-precompute-symbol-features` | Compute Sector Wave symbol features. |
| `topic-precompute-sector-features` | Compute Sector Wave sector features. |
| `topic-sector-rotation-backtest`   | Run Sector Wave backtests.           |

## Produces

See [Kafka contracts](../../docs/contracts/001-kafka-contracts.md).

| Topic                        | Purpose                                  |
| ---------------------------- | ---------------------------------------- |
| `topic-sync-job-status`      | Report analytical job status.            |
| `topic-signal-notifications` | Publish signal transition notifications. |

## Storage

Analyzer reads and writes analytical Parquet datasets. See [Data lake](../../docs/contracts/002-data-lake.md).

| Dataset                     | Role                                                           |
| --------------------------- | -------------------------------------------------------------- |
| `eod`                       | Input from Ingestor.                                           |
| `indicators`                | Output of indicator jobs; input to signal jobs.                |
| `signals`                   | Output of signal jobs; input to evaluation/notification paths. |
| `symbol-features`           | Output of symbol feature jobs; input to sector aggregation.    |
| `sector-features`           | Output of sector aggregation; input to ranking/backtests.      |
| `sector-rotation-backtests` | Output of backtest jobs.                                       |

## Important Flows

- [Indicator and signal](../../docs/architecture/flows/003-indicator-signal.md)
- [Sector wave](../../docs/architecture/flows/004-sector-wave.md)
- [Job execution](../../docs/architecture/flows/001-job-execution.md)

## Run locally

Inspect targets first:

```bash
nx show project analyzer
```

Run the API service:

```bash
nx run analyzer:serve
```

Run with hot reload when developing manually:

```bash
nx run analyzer:serve-hmr
```

## Test

```bash
nx run analyzer:test
nx run analyzer:lint
nx run analyzer:format
```

### Indicator concurrency pilot

`INDICATOR_KAFKA_CONCURRENCY` accepts 1–4 and defaults to 1. Use 2 for a
single-instance pilot after validating the affected scope. Only enrolled
`VERSIONED` Indicator commands run concurrently, and commands for one output
file retain ordered writes. If a fetched batch contains a legacy, canonical,
or unclassifiable command, it uses sequential handling and per-command commits.
The concurrent path commits only after all fetched records have acknowledged
terminal results. Shutdown and rebalance drain admitted writes before the
consumer releases the session. Other Analyzer topics use their existing loops.

`nx run platform:test-indicator-runtime` verifies the configured worker with
disposable Kafka, PostgreSQL and MinIO. See [WRK](../../docs/plans/WRK-worker-throughput/design.md#indicator-runtime-pilot).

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

The [active readiness default is PostgreSQL](../../docs/references/020-i10-postgres-only-cutover.md).
Configure the private API URL/reader token; API/byte errors fail without JSON
fallback. PostgreSQL-mode SYNC_METADATA validates registered outputs instead of
publishing legacy JSON. Explicit manifest/shadow fixtures below are historical;
full inventory and the 12-hour operational gate remain separate. Active intraday
confirmation reports UNAVAILABLE/MISSING_POSTGRES_INTRADAY_PROOF: intraday has no
supported PostgreSQL registration contract and its JSON READY resolver is not wired.

New DAG-10 Indicators/Signals/evaluation commands use [one terminal completion](../../docs/references/018-i10-worker-completion.md).
RUNNING stays separate. Two-message ordering below describes legacy commands.

DAG-10 [versioned commands](../../docs/references/017-i10-versioned-storage.md) merge
declared output history from frozen accepted bases and read exact upstream versions.
Registration precedes SUCCESS. Strategies/algorithms and logical paths are unchanged;
paired deployment is required before enabling the versioned Platform flag.

Shadow mode keeps manifest catalog authority and routes enrolled inputs through
frozen PostgreSQL proofs. Startup shares its Parquet validator with scoped shadow
comparison; the [storage runbook](../../docs/references/017-i10-versioned-storage.md#shadow-comparison-of-registered-rows)
defines the comparison and its limits.

Shared Kafka consumers now ACK a RUNNING worker receipt before calling the
handler. This is neither terminal completion nor READY; command commit still
requires terminal status ACK. See [paired lifecycle behavior](../../docs/references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

For [scoped Indicators backfill](../../docs/references/009-indicators-backfill.md),
manifest-mode workers with configured private readiness URL/token read enrolled
frozen EOD proofs through PostgreSQL while normal catalog reads retain manifests.
Indicators recalculate and register before SUCCESS; no global reader switch is required.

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

Sector Transition outcomes correction — 2026-10-30: Sector Transition outcomes now use evaluationDate/businessDate as scan day D, score saved origins T < D only when horizons mature, and append missing outcomes. Zero-row scans expose resultReason/asOfDate; prediction/outcome replay is immutable and conflicting analysis values fail before output writes. No tests ran for this source change.
See [source, impact matrix and local handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#sector-transition-outcomes-as-of-correction--2026-10-30).

Atomic indicators now validate the execution's matching EOD approval and the exact
bytes read before output. Stale/missing bindings fail closed; the error path does
not publish a replacement dataset. Legacy unbound commands retain compatibility.

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: Pending DAG-08 requires explicit day/cutoff/lookback and atomic identity semantics. Future compute results retain work/execution identity when sent to writer; existing terminal-status commit loop does not already implement durable write-intent acknowledgement.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../../docs/plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

## Market Structure pilot worker

`MARKET_STRUCTURE_KAFKA_ENABLED=true` starts the opt-in versioned worker. It
consumes `topic-precompute-market-structure`, requires Platform-approved EOD
cutoffs and emits the existing `WORKER_COMPLETION_V1` envelope.
