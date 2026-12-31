# System Overview

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

November 18 session-based scope: [TD-020](../technical-debt/020-session-runtime-operations.md)
defers continuous fleet-wide rollout/recovery qualification and 12-hour schedule
activation. Affected-scope proofs/bytes, matched readers/writers and bounded
recovery remain required. Earlier broad operational-blocker wording is superseded.

Owner amendment November 16: [PostgreSQL is the default readiness reader](../references/020-i10-postgres-only-cutover.md)
for Platform and Python services. The active path has no legacy JSON fallback;
V27 persists the existing Modulith JPA registry. Dataset owners, Kafka/protobuf
and logical storage paths are unchanged. The scoped retained probe passes;
complete DAG-10 rollout/recovery and unregistered inventory remain separately gated.

Platform retains actual immutable VERSIONED READY promotion evidence for
[frozen-attempt reads after refresh](../references/017-i10-versioned-storage.md#frozen-attempts-across-refresh).
Current discovery still advances independently; worker provenance never switches
to the latest attempt. No new service, dataset owner or storage path is introduced.

Platform now owns [terminal VERSIONED completion classification/audit](../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11)
under its existing execution lock. Late output can be audited and acknowledged
without changing accepted registration/status/READY. Workers, Query/Console APIs,
logical paths and dataset ownership are unchanged.

Automatic execution expiry is [owner-deferred during observation](../technical-debt/018-execution-watchdog-observation.md).
Workers and Platform still publish/process completions; stalled work may need manual
investigation. Readiness authority, dataset ownership and service boundaries are unchanged.

New DAG-10 enrolled commands use [one terminal completion](../references/018-i10-worker-completion.md)
for status and output evidence. Ownership/read APIs remain unchanged; RUNNING is
separate and queued legacy commands keep their old protocol.

The [DAG-10 versioned storage protocol](../references/017-i10-versioned-storage.md)
keeps Platform as readiness authority and workers as Parquet producers. Physical
object versions and frozen bases protect accepted bytes at existing logical paths.

The [bounded backfill API](../references/009-indicators-backfill.md) supports
Indicators and Signals over sector/date ranges and a current Symbols snapshot.
Platform owns admission, enrollment and READY. Workers own Parquet writes.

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

Historical DAG Console source handoff (2026-10-30, then unverified): Work Operations uses
existing Console-to-Platform authentication/proxy and bounded snapshot/publication/
work GETs. SQL is packaged in Platform and reused by manual psql wrappers. No browser
DB access, worker instrumentation, scheduler mutation or readiness authority change.
See [contract and impact](../../database/diagnostics/p14/v2/README.md).

Platform owns PostgreSQL readiness under [ADR-008](../adr/008-postgres-output-readiness.md).
Workers publish validated output evidence via Kafka. Python services resolve
approved proofs through the private API. Query Service reads validated Parquet
bytes and exposes logical dataset metadata to Console.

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

Planned DAG handoff — 2026-10-29: Pending DAG-08 common atomic-work expansion precedes DAG-09 graph composition, shared ancestors and definition consolidation. Existing definitions stay the single config source; no new graph/config catalog or writer service is introduced.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

## Cross-service contract ownership

Versioned Kafka and service-to-service Proto3 schemas are owned by the [`contracts`](../../libs/contracts) Nx project. The schemas generate deterministic Java and Python boundary types from one source, while application domain models remain independent. Business Kafka routing uses logical identities. Active readiness comes from Platform PostgreSQL proofs.

The initial contracts project is infrastructure only; production producers and consumers remain on their existing JSON format until rollout-safe compatibility adapters are implemented.

Omni is an Nx monorepo for Vietnamese stock-market data ingestion, analytical precomputation, job orchestration, and operational state tracking.

The system separates orchestration from data processing:

- Platform owns API, scheduler, database-backed job state, static job topology and dispatch planning, dependency evaluation at scheduler-outbox dispatch, and Kafka orchestration.
- Ingestor owns external market-data fetching and raw/normalized Parquet updates.
- Analyzer owns analytical calculations such as indicators, signals, and sector wave datasets.
- Query Service owns bounded read-only native DuckDB execution over READY datasets.
- Omni Console is a thin private UI for metadata, Viewer, SQL, and Dashboard workflows.
- py-common owns shared Python infrastructure for configuration, Kafka, runtime, and storage abstractions.

## High-level Architecture

```mermaid
flowchart TD
  Platform["Platform / Core<br/>apps/core<br/>Spring Boot"]
  Kafka["Kafka<br/>commands, upserts, receipts and completions"]
  Ingestor["Ingestor<br/>apps/ingestor<br/>market data ingestion"]
  Analyzer["Analyzer<br/>apps/analyzer<br/>analytical jobs"]
  QueryService["Query Service<br/>apps/query-service<br/>native DuckDB"]
  Console["Omni Console<br/>apps/omni-console"]
  PyCommon["py-common<br/>libs/py-common<br/>shared Python contracts"]
  MinIO["MinIO / S3<br/>Parquet data lake"]
  Postgres["PostgreSQL<br/>Platform operational DB"]
  Configs["configs/shared<br/>topics and S3 paths"]

  Platform -->|resolves JobType via producer registry| Platform
  Platform -->|publishes job commands| Kafka
  Kafka -->|stock/symbol sync jobs| Ingestor
  Kafka -->|indicator/signal/sector jobs| Analyzer
  Ingestor -->|read/write Parquet| MinIO
  Analyzer -->|read/write Parquet| MinIO
  Console -->|logical refs and read-only SQL| QueryService
  QueryService -->|private catalog and work proofs| Platform
  QueryService -->|validate approved Parquet bytes| MinIO
  Analyzer -->|private exact input proofs| Platform
  Ingestor -->|private approved write bases| Platform
  Ingestor -->|status and upsert events| Kafka
  Analyzer -->|status and notification events| Kafka
  Kafka -->|status and upsert events| Platform
  Platform -->|aggregates status and resolves notification policies| Platform
  Platform -->|execution, outbox and READY proofs| Postgres
  Ingestor -. uses .-> PyCommon
  Analyzer -. uses .-> PyCommon
  QueryService -. uses .-> PyCommon
  Platform -. reads .-> Configs
  Ingestor -. reads .-> Configs
  Analyzer -. reads .-> Configs
  PyCommon -. loads .-> Configs
```

## Planned JobRun scheduling — canonical 2026-10-15

[DAG](../plans/DAG-dispatch-and-listings/design.md#canonical-revised-delivery-sequence--2026-10-15) defines DAG-02 static DAG contract/handoff, DAG-03 durable target-driven JobRun and immutable scoped run-step preparation, DAG-04 JobRun-aware outbox admission, DAG-05 measured diagnostics and operations handoff. PostgreSQL is the runtime state authority; no authoritative RAM binding cache is planned. Independent run scopes retain completion barriers, and existing registry/guard separately enforces dataset readiness and exact input versions. No outbox processing-success status, arbitrary execution DAG or planner manifest evaluator is introduced. DAG-01–DAG-05 are locally completed; DAG-07 is locally completed. DAG-05 adds versioned read-only SQL and source-bound synthetic benchmark artifacts, with no runtime metrics service or writer change. The coordinator now supplies bounded planned/legacy candidates to the dispatcher, with paginated guarded FIFO fallback and claim-time closed-transitive-membership revalidation. DependencyRegistry separately approves READY and exact versions; per-send lease renewal and fenced retry/ack preserve at-least-once delivery. Preparation remains false. Owner selected terminal definition entries, including standalone metadata; enabled claims filter these before batch limits while all 32 ancestor/entry identities remain. Cross-run shared-writer safety and retained rollout still need evidence. Existing inactive backlog-only source remains historical scaffolding. See [DAG-04 integration evidence](../plans/DAG-dispatch-and-listings/design.md#dag-04c-integrated-admission-and-completion--2026-10-24) and the [rollout runbook](../operations/004-job-run-admission-rollout.md).

## Runtime Responsibilities

| Component       | Path                                                                 | Responsibility                                                                                                                                                                                                                                                                                                                                                               | Boundary                                                                                                                                                                                                                                                                        |
| --------------- | -------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform / Core | [`apps/core`](../../apps/core)                                       | Owns orchestration, execution/outbox intent, dependency decisions, history, notifications and private API. DAG-01 topology is verified; DAG-02 finalizes its static handoff. DAG-03 plans durable JobRun preparation; DAG-04 owns guarded planner activation; DAG-05 own diagnostics/read-model handoff. Existing inactive backlog scaffolding is not JobRun implementation. | Does not equate execution completion or outbox publication with dataset READY, duplicate PostgreSQL readiness policy, or put physical paths in Kafka. Static topology remains configuration; persisted JobRun membership is a frozen instance, not a second topology authority. |
| Ingestor        | [`apps/ingestor`](../../apps/ingestor)                               | Consumes stock/symbol sync jobs, talks to data providers, normalizes records, writes Parquet, publishes status/upsert events.                                                                                                                                                                                                                                                | Does not own scheduler state or Platform database schema.                                                                                                                                                                                                                       |
| Analyzer        | [`apps/analyzer`](../../apps/analyzer)                               | Consumes analytical jobs, computes indicators/signals/sector wave datasets, writes analytical Parquet, publishes status/notification events, and preserves failure meta.                                                                                                                                                                                                     | Does not own stock-price ingestion or Platform transactional database state.                                                                                                                                                                                                    |
| Query Service   | [`apps/query-service`](../../apps/query-service)                     | Resolves PostgreSQL catalog and work proofs, normalizes legacy date columns to canonical DuckDB types, and executes bounded read-only native DuckDB queries for Console consumers. OPS plans bounded manual EOD Data Health scan execution here.                                                                                                                             | Does not expose credentials/physical paths, mutate Parquet/READY, or persist Data Health results durably; the planned scan cache is bounded process-local Query Service memory, lost on restart.                                                                                |
| Omni Console    | [`apps/omni-console`](../../apps/omni-console)                       | Private operator UI. OPS plans the fixed order Job Operations, Data Health, then a small Market Review, with Dataset Explorer and Raw SQL as secondary tools.                                                                                                                                                                                                                | Does not read object storage directly, execute DuckDB in the browser, infer processing from ambiguous `RUNNING` rows, repair data, or publish directly to Kafka.                                                                                                                |
| py-common       | [`libs/py-common`](../../libs/py-common)                             | Provides shared Python config, messaging/runtime helpers, storage ports, canonical Parquet date/timestamp normalization, manifests, and safe versioned rewrite helpers.                                                                                                                                                                                                      | Does not contain service-specific business logic.                                                                                                                                                                                                                               |
| PostgreSQL      | [`database/migrations`](../../database/migrations)                   | Stores Platform-owned operational state such as job definitions, job executions, symbols, and sectors.                                                                                                                                                                                                                                                                       | Not the analytical data lake.                                                                                                                                                                                                                                                   |
| Kafka           | [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)     | Carries async job commands, worker status, symbol/sector upserts, signal notifications, and analytical job requests.                                                                                                                                                                                                                                                         | Topic and payload contract changes must update producers, consumers, tests, and docs together.                                                                                                                                                                                  |
| MinIO / Parquet | [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml) | Stores raw and analytical datasets as Parquet files in the `stock-data` bucket; OPS Data Health reads exact logical EOD versions without mutation.                                                                                                                                                                                                                           | Object paths are derived from shared path builders, not from Kafka message fields; scans do not repair data or change READY.                                                                                                                                                    |

## Project Map

```mermaid
flowchart LR
  Root["omni workspace"]
  Core["apps/core<br/>project: platform"]
  Ingestor["apps/ingestor<br/>project: ingestor"]
  Analyzer["apps/analyzer<br/>project: analyzer"]
  QueryService["apps/query-service<br/>project: query-service"]
  Console["apps/omni-console<br/>project: omni-console"]
  Common["libs/py-common<br/>project: py-common"]
  Configs["configs/shared"]
  DB["database/migrations"]
  Compose["docker-compose*.yaml"]

  Root --> Core
  Root --> Ingestor
  Root --> Analyzer
  Root --> QueryService
  Root --> Console
  Root --> Common
  Root --> Configs
  Root --> DB
  Root --> Compose
  Analyzer --> Common
  QueryService --> Common
  Ingestor --> Common
```

## Control Plane vs Data Plane

| Plane          | Owns                                                                                                                                                                               | Main components                                                                  |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Control plane  | Scheduling, static job topology, bounded dispatch planning, job metadata, PostgreSQL-backed dependency eligibility, execution/outbox state, orchestration decisions, API boundary. | Platform, PostgreSQL, Kafka status topics.                                       |
| Data plane     | Fetching external market data, transforming dataframes, reading/writing and bounded querying of Parquet datasets.                                                                  | Ingestor, Analyzer, Query Service, MinIO/S3, py-common storage abstractions.     |
| Contract plane | Topic names, payload fields, storage paths, shared runtime settings.                                                                                                               | `configs/shared`, py-common payload/settings models, Platform messaging records. |

## Main Flows

| Flow                 | Document                                                      | Summary                                                                                                                                             |
| -------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Job execution        | [../flows/job-execution.md](flows/001-job-execution.md)       | `JobScheduler` resolves producers by `JobType`, producers publish Kafka jobs, workers report status, and Platform policy registries notify.         |
| Stock sync           | [../flows/stock-sync.md](flows/002-stock-sync.md)             | Platform requests stock/symbol sync, Ingestor fetches provider data, updates Parquet, then reports status/upserts.                                  |
| Listing sync         | [VSDC listing sync](flows/002-stock-sync.md#listing-sync)     | Console requests sync through Platform, Ingestor fetches VSDC observations and Platform stores listing metadata in PostgreSQL.                      |
| Indicator and signal | [../flows/indicator-signal.md](flows/003-indicator-signal.md) | Analyzer reads EOD/indicator datasets, computes indicators/signals/evaluations, writes Parquet, and publishes status or signal notification events. |
| Sector wave          | [../flows/sector-wave.md](flows/004-sector-wave.md)           | Analyzer precomputes symbol features, sector aggregates, rankings, backtest outputs, and Sector Transition research datasets.                       |

## Static topology declaration

Platform owns one process-local topology API. DAG-03.a resolves source-controlled definition identities and typed predecessor sets in `StaticDefinitionDependencies`, exposed by `StaticJobTopologyProvider`. JSON `dependsOnJobs` remains catalog compatibility/parity data pending consumer removal; the provider does not read it. `RequiredPathResolver` accepts the same typed declaration without runtime admission or readiness authority. This checkpoint adds no database graph, JobRun schema, worker transport or dispatch policy. Unused topology adapters are removed and JSON baseline parsing is test-only. Parity, resolver and startup tests have local executed evidence; renewed coverage/build and whole-increment gates are recorded in [DAG](../plans/DAG-dispatch-and-listings/design.md#dag-03a-pre-cutover-source--2026-10-17).

DAG-03.b source adds a separate persisted **run instance**, not a topology authority:
`job_runs` and immutable scoped steps/predecessors preserve the resolved path
across restarts or later static-declaration changes. The new storage boundary is
used by a default-disabled DAG-03.c preparation route. V13 freezes execution/message
membership after bounded dependency-first preparation. Existing scheduler,
Kafka payloads and FIFO remain active; DAG-04 completion admission is required before
enabling the new route. DAG-03.c did not change cron/manual audit. DAG-03.d now defers operator triggering under TD-017: read-only job APIs remain, old trigger/poll routes return HTTP 410, and V14 removes its legacy audit table. JobRun/dispatch authority is preserved. See
[DAG-03.c preparation](../plans/DAG-dispatch-and-listings/design.md#dag-03c-bounded-preparation--2026-10-18).

## Source-of-truth Config

| Contract                 | Source                                                                     |
| ------------------------ | -------------------------------------------------------------------------- |
| Kafka topic names        | [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)           |
| S3/Parquet path patterns | [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml)       |
| Platform Nx targets      | [`apps/core/project.json`](../../apps/core/project.json)                   |
| Analyzer Nx targets      | [`apps/analyzer/project.json`](../../apps/analyzer/project.json)           |
| Ingestor Nx targets      | [`apps/ingestor/project.json`](../../apps/ingestor/project.json)           |
| Query Service Nx targets | [`apps/query-service/project.json`](../../apps/query-service/project.json) |
| Omni Console Nx targets  | [`apps/omni-console/project.json`](../../apps/omni-console/project.json)   |
| py-common Nx targets     | [`libs/py-common/project.json`](../../libs/py-common/project.json)         |
