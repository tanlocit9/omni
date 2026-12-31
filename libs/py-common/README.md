# py-common Library

## Current contracts - November 19

py-common supplies shared infrastructure to Ingestor, Analyzer and Query Service.
Run dependency synchronization and checks through declared `py-common` Nx targets
from the workspace root. App-specific providers, analytics and admission policy
remain in their owning service.

Runtime metadata-reader factories enforce PostgreSQL-only authority and reject
legacy/shadow selection or disabling the PostgreSQL reader. Configure the private
API URL/token. Missing work/attempt/version proofs, exact-date coverage or validated
bytes cannot fall back to JSON. Retained legacy reader classes and fixtures are
compatibility/test evidence rather than runtime discovery authority.

Frozen input reads preserve exact attempt/version lineage; versioned storage
helpers retain accepted merge bases and byte validation. New completion commands
use the existing unified terminal envelope while previously emitted commands keep
read compatibility. These helpers do not activate a writer service, worker recovery
journal, tracing, a schedule or bucket versioning.

The Platform API now exposes one dataPolicy instead of rerun/force; the shared
transport uses existing metadata and requires no new protobuf fields. See
[policy compatibility](../../docs/references/013-backfill-attempt-and-data-policy.md),
[PostgreSQL-only readers](../../docs/references/020-i10-postgres-only-cutover.md) and
[completion](../../docs/references/018-i10-worker-completion.md).

py-common is the shared Python library for Omni services. Its Nx project name is `py-common` and its source path is [`libs/py-common`](.).

## Responsibility

py-common owns reusable Python infrastructure that is shared by Analyzer, Ingestor and Query Service: configuration loading, typed runtime settings, Kafka helpers, messaging payload foundations, runtime helpers, storage ports/adapters, and Parquet utilities.

## Owns

- Shared Python configuration loading from [`configs/shared`](../../configs/shared).
- Shared Kafka helper factories and messaging abstractions.
- Shared storage ports, provider registry, MinIO adapter, and Parquet storage helper.
- Runtime helpers for worker/API startup patterns.
- Cross-service Python constants and path builders.

## Does Not Own

- Analyzer-specific business calculations.
- Ingestor-specific provider clients or normalization logic.
- Platform Java records/entities.
- Service-specific Kafka handling decisions that are not reusable.

## What this library DOES

- Loads shared topic and S3 path config.
- Maps flat environment variables into typed settings.
- Provides reusable object-storage abstractions.
- Provides Parquet read/write helpers.
- Provides Kafka producer/consumer construction helpers.

## What this library DOES NOT do

- It does not run a service by itself.
- It does not define service-specific job orchestration.
- It does not make business decisions for indicators, signals, sector wave, or ingestion.
- It does not hard-code cloud credentials or provider-specific business rules.

## Entry Points

| Entry point                                  | Purpose                                                           |
| -------------------------------------------- | ----------------------------------------------------------------- |
| [`py_common/config`](py_common/config)       | Shared config loading, settings models, path builders, constants. |
| [`py_common/kafka`](py_common/kafka)         | Kafka helper factories and job-status service helpers.            |
| [`py_common/messaging`](py_common/messaging) | Shared messaging payload/publisher foundations.                   |
| [`py_common/runtime`](py_common/runtime)     | Worker/API runtime helpers.                                       |
| [`py_common/storage`](py_common/storage)     | Storage ports, adapters, registry, and Parquet utilities.         |

## Main Modules

| Module                                                                       | Purpose                         |
| ---------------------------------------------------------------------------- | ------------------------------- |
| [`py_common/config/loader.py`](py_common/config/loader.py)                   | YAML config loading.            |
| [`py_common/config/models.py`](py_common/config/models.py)                   | Typed settings models.          |
| [`py_common/config/paths.py`](py_common/config/paths.py)                     | S3 path construction.           |
| [`py_common/kafka/factory.py`](py_common/kafka/factory.py)                   | Kafka client factory helpers.   |
| [`py_common/messaging/job_messages.py`](py_common/messaging/job_messages.py) | Shared job message foundations. |
| [`py_common/storage/parquet.py`](py_common/storage/parquet.py)               | Parquet storage helper.         |
| [`py_common/storage/adapters/minio.py`](py_common/storage/adapters/minio.py) | MinIO/S3-compatible adapter.    |

## Consumes

| Input                                                                | Purpose                                                       |
| -------------------------------------------------------------------- | ------------------------------------------------------------- |
| [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)     | Kafka topic defaults.                                         |
| [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml) | S3 path patterns.                                             |
| Flat environment variables                                           | Runtime overrides shared by Java, Python, and Docker Compose. |

## Produces

py-common does not publish Kafka events directly as a standalone service. It provides reusable helpers that Analyzer and Ingestor use to produce or consume events.

## Storage

py-common does not own datasets. It provides storage abstractions used by dataset owners. See [Data lake](../../docs/contracts/002-data-lake.md).

## Important Flows

py-common supports these flows but does not own their business logic:

- [Stock sync](../../docs/architecture/flows/002-stock-sync.md)
- [Indicator and signal](../../docs/architecture/flows/003-indicator-signal.md)
- [Sector wave](../../docs/architecture/flows/004-sector-wave.md)

## Run locally

Inspect targets first:

```bash
nx show project py-common
```

Synchronize dependencies:

```bash
nx run py-common:sync
```

## Test

```bash
nx run py-common:test
nx run py-common:lint
nx run py-common:format
```

Real Kafka offset/restart tests are opt-in:

```bash
nx run py-common:test-integration
```

This target requires Docker and the locally available
`confluentinc/cp-kafka:7.6.0` image. It creates and removes its own disposable broker;
it does not use the developer's configured broker. Shared consumer factories
disable auto-commit; consumers must use the
[acknowledged-status commit contract](../../docs/contracts/001-kafka-contracts.md#python-command-offset-ownership).
The normal test target skips these Docker integration cases.

The four cases cover crash/commit boundaries and a broker pause during terminal
status publication. The outage case checks automatic same-group recovery of the
uncommitted command and HTTP 503 during recovery, recorded in JUnit properties.
Shared `WorkerSupervisor` retries cleaned-up sessions with 5–60 second backoff;
shutdown cancellation stops retries. Poison records are not skipped or committed.
See the [current recovery and entry policy](../../docs/operations/004-job-run-admission-rollout.md#worker-recovery-and-terminal-entries--2026-10-26).

## Design Principles

- Shared abstractions belong here only when they are genuinely reusable across Python services.
- Keep service-specific business logic in the owning service.
- Keep topic names and path patterns centralized in shared config files.
- Prefer typed validation and fail-fast errors at contract boundaries.

## Historical implementation checkpoints

The dated notes below preserve their original source and verification boundaries.
The current operation/contracts section above supersedes older manifest-default,
shadow authority, retired API-policy and increment-status descriptions. Historical
passes do not certify the present checkout, runtime or deployment.

The [active metadata-reader default is postgres](../../docs/references/020-i10-postgres-only-cutover.md).
Supply the private API URL and reader token. The PostgreSQL path never falls back
to JSON on missing proof, invalid bytes or API failure. Explicit manifest/shadow
classes remain for compatibility fixtures, not the retired active authority.

Enrolled input reads send the frozen atomicAttemptId to the private work-proof API.
Matched Platform/V26 can retain actual immutable VERSIONED READY proofs across a
refresh; workers keep work/day/attempt/version and exact-byte validation. Current
discovery and mutable CANONICAL history semantics are unchanged. See
[the approved refresh correction](../../docs/references/017-i10-versioned-storage.md#frozen-attempts-across-refresh).

KafkaClientFactory sets the Python consumer fetch-idle limit to 15 minutes by
default. Override KafkaSettings.max_poll_interval_ms through the existing settings
object or process-wide KAFKA_MAX_POLL_INTERVAL_MS; values are milliseconds. Restart
Python services to load a new value. This does not change sequential processing,
heartbeat/session settings or the Platform watchdog. Metadata scans can exceed
15 minutes; see [the measured boundary](../../docs/references/018-i10-worker-completion.md#consumer-poll-window).

WorkerCompletionEvent/publish_terminal_status implement [one terminal record](../../docs/references/018-i10-worker-completion.md).
OutputPublication stages embedded evidence for new commands and retains the old
publisher for queued commands without the protocol marker. No recovery journal is added.

DAG-10 optional [versioned storage](../../docs/references/017-i10-versioned-storage.md)
adds VersionedStorage, frozen-base merges and exact-version proof reads. Historical
physical pinning is explicit/fenced and does not create work READY. Default legacy
commands remain compatible; workers never enable bucket versioning.

ShadowMetadataReader accepts the caller's Parquet validator for scoped byte/row
parity. Its enrolled input adapter uses frozen PostgreSQL work proofs; catalog
reads remain manifest-authoritative. See [scope and evidence](../../docs/references/017-i10-versioned-storage.md#shadow-comparison-of-registered-rows).

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../docs/references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

Execution input context uses `messaging.approved_inputs.approved_input_version`.
`ParquetStorage.read_bound_dataframe` verifies a canonical version against the same
bytes decoded. These helpers preserve work identity and dataset paths; they do not
provide a writer service, historical object retention or all-writer exclusion.

Current DAG scheduling reconciliation (2026-10-29): DAG-08 and DAG-09 are now explicitly
registered pending after completed DAG-07, with DAG-09.a/b/c internal checkpoints.
Reuse atomic work/execution envelope, accepted parameter snapshots, validation
and storage/status helpers. Result + work identity reaches writer through a
future durable operation intent; output writeKey and deterministic intentId stay
separate. Writer does not resolve graph or expand; actual handoff/offset loops
remain deferred WRK work. This is no implementation or readiness/version-safety PASS.
See [current handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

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
activation is claimed. See [DAG-09 checkpoints and handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-09-checkpoints-and-writer-result-handoff--2026-10-28).

DAG planned scope revision (2026-10-28): DAG-08 — Unified work expansion first;
then DAG-09 — Graph-driven expansion and definition consolidation. Both are pending.
Existing definitions remain the sole preset/configuration source. Full cron
removal and definition-free runtime are outside scope; no second catalog.
Preparation stays disabled. This describes plans, not implemented behavior.
Reuse validation/storage/path/status/lifecycle helpers. Terminal-status commit loop cannot be reused unchanged for future durable-intent handoff.
See [scope, impact and writer reuse](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-08dag-09-expansion-first-scope-revision--2026-10-28).
