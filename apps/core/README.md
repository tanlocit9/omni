# Platform / Core Service

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../docs/references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

## Current operation - November 19

Platform owns bounded goal discovery/creation, graph admission, independent atomic
attempts, execution/outbox state and accepted PostgreSQL output proofs. Use
`nx run platform:serve --configuration=dev` from the workspace root; the root
`omni:dev` target includes this service. Configure its database, Kafka, storage and
trusted operator/private reader credentials through local environment files.

`GET /api/v1/jobs/backfills/goals` and `POST /api/v1/jobs/backfills` support
SYNC_SYMBOLS, SYNC_INDICATORS and SYNC_SIGNALS. Read-only
`GET /api/v1/jobs/backfills/sectors?sectorLevel=2` supplies Console options from
active symbol membership, with optional ICB names; it defaults to level 2 and
rejects levels outside 1-4. Symbols is one configured exchange's
current snapshot; analytical goals retain sector/date guards and writer-drain
requirements. `dataPolicy` is PREFER_EXISTING by default or REFRESH; new HTTP
requests reject rerun/force. Compatible live attempts share across requests;
promotion to REFRESH requires never-dispatched EOD without frozen inputs/bases.
Sealed intent and upstream bindings remain immutable; terminal attempts are new.
The local Calendar prototype adds [two read-only operator endpoints](../../docs/references/009-indicators-backfill.md#backfill-calendar-prototype).

Admission defaults to PostgreSQL-only readiness without JSON fallback. V27 supplies
the existing Modulith JPA publication registry. Proofs cover exact work rows, not
whole Parquet files. Physical version safety and per-scope recovery still apply.
TD-020 defers continuous fleet qualification and 12-hour activation;
TD-018 separately defers watchdog expiry during owner observation.

Start with the [Console/API walkthrough](../omni-console/README.md),
[policy and current local evidence](../../docs/references/013-backfill-attempt-and-data-policy.md),
[PostgreSQL-only contract](../../docs/references/020-i10-postgres-only-cutover.md) and
[session operations](../../docs/technical-debt/020-session-runtime-operations.md).
These source/local checkpoints are not a deployment or live-job claim.

Platform is the Java/Spring Boot control-plane service for Omni. Its Nx project name is `platform` and its source path is [`apps/core`](.).

## Responsibility

Platform owns API boundaries, scheduler orchestration, Platform-local dependency evaluation, job definitions, execution/outbox history, Platform PostgreSQL state, Kafka job production, and Kafka status/upsert consumption.

Static topology declaration is Platform-local: `StaticJobTopologyProvider` exposes typed definition-level dependencies from `StaticDefinitionDependencies`; `RequiredPathResolver` consumes the same declaration. DAG-03.a pre-cutover retains seed JSON for catalog compatibility/parity, pending consumer-removal gates; unused topology adapters are removed and JSON baseline/custom-fixture parsing is test-only. This checkpoint adds no JobRun persistence or runtime planner admission. See [DAG](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-03a-pre-cutover-source--2026-10-17).

## Owns

DAG-03.b source adds an inactive JobRun persistence boundary and forward-only V12
migration for frozen scoped paths and nullable execution links. Apply V12 before
the updated entity mapping starts. Snapshot persistence alone creates no
execution/outbox intent. Scheduled work keeps its existing path while preparation
is disabled; operator manual routes are withdrawn under DAG-03.d below.
See [DAG-03.b scope and evidence](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-03b-persistence-foundation--2026-10-18).

DAG-03.c adds bounded target-path preparation and V13 closed execution/message
membership. `app.scheduler.job-run.preparation-enabled` is **false** by default;
keep it disabled until DAG-04 proves predecessor-completion admission. Apply V13 before
using the new service. The scheduler and cron definitions remain active. DAG-03.d
defers operator-triggered runs under TD-017: old routes return HTTP 410, and V14
removes the old audit table. Internal MANUAL preparation remains a tested,
non-exposed port. See [DAG-03.c scope and gates](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-03c-bounded-preparation--2026-10-18).

- Scheduler job definitions and execution history.
- Parent/child job aggregation.
- Platform PostgreSQL migrations and entities.
- Kafka job producers for ingestion and analytical workers.
- Kafka consumers for worker status, symbol upserts, sector upserts, and notifications.
- Platform-facing API and operational state.
- Private read-only job catalog and execution-status API; operator triggering is deferred.

Historical DAG-04.a checkpoint: added `JobRunDispatchSnapshotReader`, immutable progress records and a pure
`JobRunDispatchPlanner`. At that checkpoint they had no runtime scheduler/dispatcher caller; current integration is described below.
The inactive checkpoint passes a local seven-check gate (377 Platform tests,
20 focused cases and attributable coverage); existing FIFO/guard/claims
and disabled preparation remain unchanged. See [DAG-04.a checkpoint](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-04a-bounded-snapshot-and-planner--2026-10-24).

Current DAG-04.c integrates `JobRunDispatchCoordinator`, the snapshot/planner and
`JobRunDispatchStore` with the existing dispatcher. Legacy rows retain strict
identity handling; linked rows revalidate closed predecessors through claim.
DependencyRegistry is evaluated for every visited candidate; per-send live-fence
renewal and fenced retry/ack retain at-least-once delivery. Preparation stays off.
The earlier DAG-04.a inactive description is checkpoint history. See
[DAG-04 completion](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-04c-integrated-admission-and-completion--2026-10-24) and the
[rollout runbook](../../docs/operations/004-job-run-admission-rollout.md).

## Does Not Own

- External stock data fetching.
- Indicator, signal, or Sector Wave calculation logic.
- Parquet analytical dataset implementation.
- S3 object path routing inside Kafka messages.

## What this service DOES

- Creates and schedules jobs.
- Publishes job commands to Kafka.
- Tracks child and parent execution status.
- Stores operational state in PostgreSQL.
- Consumes worker status and projection events.

## What this service DOES NOT do

- It does not fetch provider data directly.
- It does not compute analytical datasets.
- It does not write Analyzer/Ingestor Parquet outputs.
- It does not put bucket or object path fields in worker-routing messages.

## Entry Points

| Entry point                                                                                                                                                                                | Purpose                              |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------ |
| [`src/main/java/com/omni/platform/PlatformApplication.java`](src/main/java/com/omni/platform/PlatformApplication.java)                                                                     | Spring Boot application entry point. |
| [`src/main/java/com/omni/platform/modules/scheduler/JobScheduler.java`](src/main/java/com/omni/platform/modules/scheduler/JobScheduler.java)                                               | Scheduled job trigger.               |
| [`src/main/java/com/omni/platform/modules/scheduler/services/JobService.java`](src/main/java/com/omni/platform/modules/scheduler/services/JobService.java)                                 | Job orchestration service.           |
| [`src/main/java/com/omni/platform/modules/scheduler/controllers/JobOperationsController.java`](src/main/java/com/omni/platform/modules/scheduler/controllers/JobOperationsController.java) | Private job operations HTTP API.     |

## Private job operations API

`/api/v1/jobs` exposes a redacted read-only catalog, definition detail and execution
status to Omni Console. The trusted reverse proxy
must replace `X-Omni-User` with the authenticated operator identity. The browser
must not manufacture this header.

Operator-triggered jobs are deferred under TD-017. Old POST trigger and GET audit
routes return authenticated HTTP 410 `manual_trigger_deferred` without creating
work. Remove obsolete allow-list settings. Stop old application readers before
V14 drops the old audit table; audit history is intentionally not migrated and
requires backup for rollback. Scheduler claims, producers, cron cadence, FIFO
guard and outbox remain active. No force/bypass or alternate manual dispatch path.

## Main Modules

| Module                                                                                                           | Purpose                                                                                                                                                |
| ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [`src/main/java/com/omni/platform/modules/scheduler`](src/main/java/com/omni/platform/modules/scheduler)         | Job definitions, dependency evaluation and READY/WAITING/BLOCKED outbox policy, execution/outbox history, Kafka producers/consumers, symbols, sectors. |
| [`src/main/java/com/omni/platform/modules/notifications`](src/main/java/com/omni/platform/modules/notifications) | Notification handling.                                                                                                                                 |
| [`src/main/java/com/omni/platform/modules/storages`](src/main/java/com/omni/platform/modules/storages)           | Platform storage integration.                                                                                                                          |
| [`src/main/java/com/omni/platform/shared`](src/main/java/com/omni/platform/shared)                               | Shared Java entities, ports, repositories, utilities.                                                                                                  |

## Consumes

See [Kafka contracts](../../docs/contracts/001-kafka-contracts.md).

| Topic                        | Purpose                                                                 |
| ---------------------------- | ----------------------------------------------------------------------- |
| `topic-sync-job-status`      | Worker status updates.                                                  |
| `topic-upsert-symbols`       | Symbol projection updates from Ingestor.                                |
| `topic-sync-listings`        | Operator listing sync requests dispatched through the scheduler outbox. |
| `topic-import-listings`      | Normalized observations and ordered sync completion from Ingestor.      |
| `topic-upsert-sectors`       | Sector projection updates from Ingestor.                                |
| `topic-signal-notifications` | Signal transition notifications from Analyzer.                          |

## Produces

See [Kafka contracts](../../docs/contracts/001-kafka-contracts.md).

| Topic                              | Purpose                              |
| ---------------------------------- | ------------------------------------ |
| `topic-sync-stock-prices`          | Request EOD price sync.              |
| `topic-sync-symbols`               | Request symbol sync.                 |
| `topic-sync-indicators`            | Request indicator calculation.       |
| `topic-sync-signals`               | Request signal calculation.          |
| `topic-evaluate-signals`           | Request signal evaluation.           |
| `topic-precompute-symbol-features` | Request Sector Wave symbol features. |
| `topic-precompute-sector-features` | Request Sector Wave sector features. |
| `topic-sector-rotation-backtest`   | Request sector rotation backtest.    |

## Telegram Notification Filtering

Platform consumes signal notification events from Analyzer and routes them to Telegram. Comprehensive filters control which notifications are sent:

### Filter Configuration

Configure filters via environment variables or [`application.yaml`](src/main/resources/application.yaml):

```yaml
app:
  notifications:
    telegram:
      signal-filter:
        allowed-strategies: CONFIRMED_TREND_EQUALS,TREND_MOMENTUM_V1
        allowed-symbols: HOSE-FPT,HOSE-VNM
        symbol-patterns: HOSE-*,HNX-*
        allowed-directions: BUY,SELL
        allowed-timeframes: 1d
        min-score: 0.7
        enable-new-signal-date: true
```

### Available Filters

| Filter                   | Purpose                               | Example                                    | Default                  |
| ------------------------ | ------------------------------------- | ------------------------------------------ | ------------------------ |
| `allowed-strategies`     | Filter by strategy                    | `CONFIRMED_TREND_EQUALS,TREND_MOMENTUM_V1` | `CONFIRMED_TREND_EQUALS` |
| `allowed-symbols`        | Exact symbol match                    | `HOSE-FPT,HOSE-VNM,HNX-ACB`                | Empty (all symbols)      |
| `symbol-patterns`        | Glob pattern match                    | `HOSE-*,HNX-*`                             | Empty (no patterns)      |
| `allowed-directions`     | Filter by signal                      | `BUY,SELL` (excludes HOLD)                 | Empty (all directions)   |
| `allowed-timeframes`     | Filter by timeframe                   | `1d,4h`                                    | Empty (all timeframes)   |
| `min-score`              | Minimum score threshold               | `0.7` (only >= 0.7)                        | Empty (no threshold)     |
| `enable-new-signal-date` | Include daily confirmed first-persist | `true` or `false`                          | `true`                   |

### Filter Behavior

- **Empty list = allow all**: An empty `allowed-symbols` or `allowed-directions` matches everything
- **Case insensitive**: Strategies/directions normalized to uppercase, timeframes to lowercase
- **Glob patterns**: Use `*` for any characters, `?` for single character
  - `HOSE-*` matches `HOSE-FPT`, `HOSE-VNM`, etc.
  - `H*-F*` matches `HOSE-FPT`, `HNX-FLC`, etc.
- **Early filtering**: Applied at Kafka consumption before rendering
- **Debug logging**: Filtered notifications logged at DEBUG level

### Example Configurations

**BUY signals only from HOSE stocks with high confidence:**

```bash
TELEGRAM_SIGNAL_FILTER_SYMBOL_PATTERNS=HOSE-*
TELEGRAM_SIGNAL_FILTER_ALLOWED_DIRECTIONS=BUY
TELEGRAM_SIGNAL_FILTER_MIN_SCORE=0.7
```

**Specific symbols across multiple strategies:**

```bash
TELEGRAM_SIGNAL_FILTER_ALLOWED_STRATEGIES=CONFIRMED_TREND_EQUALS,TREND_MOMENTUM_V1,ICHIMOKU_V1
TELEGRAM_SIGNAL_FILTER_ALLOWED_SYMBOLS=HOSE-FPT,HOSE-VNM,HOSE-HPG
```

**Daily timeframe only:**

```bash
TELEGRAM_SIGNAL_FILTER_ALLOWED_TIMEFRAMES=1d
```

See [`.env.example`](../../.env.example) for complete environment variable documentation.

## Durable notification delivery

Immediate signal notifications are committed to
`notification_outbox_messages` before the Kafka listener returns. Manual
`POST /api/v1/notifications/manual/signal` requests also insert a durable row and
return `202 ACCEPTED` with the delivery identity; they do not claim synchronous
Telegram delivery. Manual latest-signal requests ask Analyzer to publish the existing
Kafka notification and rely on the same Platform consumer for one durable enqueue.
There is no direct async signal event listener; operational events remain on their
existing incremental-migration path. A separate leased
dispatcher resolves Telegram credentials and logical-channel destinations only in
memory, enforces a database-coordinated provider rate gate, honors `Retry-After`, and
moves permanent or exhausted failures to visible `DEAD` state. Parent signal digests
are enqueued inside the guarded parent terminal transaction and use deterministic
`<parentExecutionId>:<page>` deduplication keys; there is no parallel
`AFTER_COMMIT` digest sender.

Configure polling, claims, attempts, retry bounds, and provider pacing with the
`NOTIFICATION_OUTBOX_*` and `TELEGRAM_RATE_LIMIT` variables in
[`.env.example`](../../.env.example). Actuator exposes pending/dead current counts,
oldest-pending age, sent/retry/dead/rate-limited counters, and delivery duration.
Payloads, bot tokens, and concrete chat identifiers are not metric labels or logs.
`DEAD` delivery is terminal; this increment intentionally provides no manual replay.

## Storage

| Storage    | Purpose                                                                                                                                                            |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| PostgreSQL | Platform operational state. See [Database](../../docs/contracts/003-database.md).                                                                                  |
| MinIO/S3   | Platform may integrate with object storage, but analytical dataset ownership belongs to Ingestor/Analyzer. See [Data lake](../../docs/contracts/002-data-lake.md). |

## Important Flows

- [Job execution](../../docs/architecture/flows/001-job-execution.md)
- [Stock sync](../../docs/architecture/flows/002-stock-sync.md)
- [Indicator and signal](../../docs/architecture/flows/003-indicator-signal.md)
- [Sector wave](../../docs/architecture/flows/004-sector-wave.md)

## Run locally

Inspect targets first:

```bash
nx show project platform
```

Run with the dev profile:

```bash
nx run platform:serve
```

## Format

```bash
# Changed Platform Java files only
nx run platform:format
# Changed files across the workspace, including Platform Java
nx run omni:format
```

The Java target uses pinned google-java-format 1.29.0 with the existing JDK 21
toolchain, AOSP 4-space indentation and an isolated build-tool configuration.
Imports, string literals and Javadoc are preserved. It respects changed-file
selection and ignore rules; no compilation, tests or runtime dependency is added.
See [formatting scope](../../docs/development/001-where-to-change.md#formatting-scope).

## Test

For the dedicated shared-ancestor/replay safety scenario:

```bash
nx run platform:test-overlap
```

It creates separate PostgreSQL/Kafka/MinIO containers and deterministically
interleaves two real runs on one EOD partition. The current source fails its safety
assertion: successful indicator output uses a different version from admission's
approved input. See the [reproduction and limits](../../docs/operations/004-job-run-admission-rollout.md#shared-ancestor-integration--2026-10-27).
This opt-in regression is intentionally red; normal tests skip it unless
`OMNI_P14_E2E=1`. The original `test-integration` target remains separately scoped.

For the opt-in real cross-service workflow:

```bash
nx run platform:test-integration
```

This starts disposable PostgreSQL/Kafka/MinIO and real Python workers with a
fixture market provider. It requires the root Python environment for all three
Python apps in addition to Docker and JDK 21. It checks scheduled JobRun completion,
READY/lineage, Query Service reads and metadata failure preservation; normal test
runs skip this scenario. See the [setup, matrix and limitations](../../docs/operations/004-job-run-admission-rollout.md#disposable-cross-service-integration--2026-10-26).

Run the complete test suite or the build (which also runs tests):

```bash
nx run platform:test
nx run platform:build
```

The suite includes PostgreSQL Testcontainers tests and requires a working Docker
runtime. For the isolated application startup/restart regression:

```bash
nx run platform:test --args="--tests com.omni.platform.PlatformStartupPostgresTest"
```

This test boots the actual application twice on an ephemeral PostgreSQL database,
runs Flyway and seeding, checks HTTP readiness and typed dependency parity, and
preserves definition IDs/runtime fields across restart. Scheduled work, Kafka
listeners and external storage/notification calls are disabled in test-only wiring.
It does not test the production Docker image or live broker/object-storage behavior.
The owner-approved focused run passed on 2026-10-18: 1 test, zero failures/errors/skips.
The same startup test passed again after removing unused adapters; see [cleanup evidence](../../docs/plans/DAG-dispatch-and-listings/design.md#unused-compatibility-adapter-cleanup--2026-10-18).
This does not close the full DAG-03.a coverage/regression/build gate; see [DAG evidence](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-03a-testcontainers-startup-regression--2026-10-18).
Commands require the verification approval specified in the repository AGENTS.md.

The affected topology/planning/seed and Telegram/notification unit tests also passed
on 2026-10-18: 109 tests across 13 classes, zero failures/errors/skips. This was a
filtered Platform test run, not the full suite or an attributable coverage/build pass.

The later unfiltered `platform:test` run passed 293 tests across 50 suites with
zero failures/errors/skips (`WINDOWS-HIDDEN-CONSOLES-20261018`). It generated
JaCoCo reports but does not close the separate DAG-03.a coverage/build gate. Three
cached-context PostgreSQL shutdown timeouts remain a test-teardown follow-up.

## DAG-07 canonical outbox identity

V15 validates and normalizes legacy outbox execution aliases before strict
candidate readers start. NULL-JobRun scheduling remains supported; only the
parent-FK/payload-child compatibility branch is retired. Identity/lock failures
preserve intent and fail closed. Follow the [V15 cutover procedure](../../docs/operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07)
before retained deployment. Local evidence is recorded separately from rollout.

## Unused blocked-job tracker retirement - 2026-11-05

The pre-outbox BlockedJob entity/repository/tracker are removed. V24 refuses to
drop blocked_jobs if rows remain; export/resolve that history before deployment.
Active WAITING/BLOCKED state stays in scheduler outbox/execution records. The
legacy dispatch compatibility boundary remains separate from current PostgreSQL-only
readiness; retired JSON manifest authority is not supported by the active reader. See
[TD-013](../../docs/technical-debt/013-legacy-dependency-guard-residue.md).

## Historical implementation checkpoints

The dated notes below preserve their original source and verification boundaries.
The current operation/contracts section above supersedes older manifest-default,
shadow authority, retired API-policy and increment-status descriptions. Historical
passes do not certify the present checkout, runtime or deployment.

[November 16 PostgreSQL-only default and JPA schema](../../docs/references/020-i10-postgres-only-cutover.md):
V27 supplies the existing Modulith active/archive event tables. Admission defaults
to PostgreSQL (reader-enabled=true); do not select legacy JSON after retirement.
Strict JPA and the scoped retained probe pass locally; full DAG-10 rollout is open.

The private work-proof GET accepts optional atomicAttemptId; V26 records actual
VERSIONED READY history so a refresh cannot erase frozen upstream availability.
Default discovery remains current/latest. Registration/SUCCESS does not substitute
for promotion evidence. See [review and gates](../../docs/references/019-i10-review-20261111.md).

For terminal VERSIONED completion, preserve the first accepted result and use
[V26 rejection audit](../../docs/references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11)
before acknowledging valid late/conflicting output. The new handler requires the
amended V26 schema. Active and legacy/CANONICAL processing retain their existing gates.

Keep APP_OUTPUT_REGISTRATION_WATCHDOG_ENABLED=false during owner observation;
automatic expiry is [deferred to TD-018](../../docs/technical-debt/018-execution-watchdog-observation.md).
Source and diagnostics remain available; missing completion may require manual recovery.

For [new DAG-10 commands](../../docs/references/018-i10-worker-completion.md), one completion
carries status and registration. The execution transaction commits evidence, status
and eligible READY together. Queued legacy commands remain supported.

DAG-10 [physical version safety](../../docs/references/017-i10-versioned-storage.md)
adds V26, frozen claim-time merge bases, monotonic accepted heads and the fenced
physical-baseline endpoint. The versioned flag remains default-off; local test
evidence does not activate retained storage/readers.

Signals backfill source extension: goal=SYNC_SIGNALS, optional targetDefinitionId
for canonical strategy selection; ambiguous selection returns 409. See
[current closure/verification scope](../../docs/references/016-i10-signals-backfill-closure.md).

Request discovery for polling: `GET /api/v1/jobs/atomic-work/requests` returns
camelCase summaries with active/history filters, cursor pagination, timings and
per-job counts, without graph payloads. See [API and UI flow](../../docs/references/014-atomic-request-polling.md).

Backfill accepts rerun/force, both false by default. Rerun creates attempts while
preferring covered EOD; force implies rerun plus provider refresh. Default sharing
remains IN_FLIGHT_ONLY with live owners. See [policy and local E2E evidence](../../docs/references/013-backfill-attempt-and-data-policy.md).

Closed-owner reconciliation excludes orphan attempts from reuse and closes only
proven never-dispatched commands. Request members expose executionStatus separately
from current work outputReady/readyOutputs, plus orphaned/review diagnostics.
See [scope, activation behavior and focused PostgreSQL evidence](../../docs/references/012-i10-closed-owner-reconciliation.md).

Atomic request lifecycle: children prepare as PENDING; worker receipt establishes
RUNNING. Requests remain PREPARED while any member is unfinished, so a failed
target does not revoke healthy siblings' admission. Read diagnostics expose
memberCounts, unfinishedMembers, hasFailure and isSettled. See [paired lifecycle
rollout](../../docs/references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

Indicators backfill: default-off `POST /api/v1/jobs/backfills` accepts bounded
sector/date requests, enrolls EOD/Indicators and promotes only backfill work with
global flags off. Requires V25, registration consumer and paused legacy writers.
See [request, rollout and checks](../../docs/references/009-indicators-backfill.md).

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

The private output-readiness GET is bounded to 200 items and 4 MiB UTF-8 bytes.
A byte-shortened page returns `nextOffset = offset + items.size()` and `hasMore`;
a single oversized item returns HTTP 413. Consumers keep the revision fixed and
advance by the returned count. The shared Java/Python page fixture and fresh
verification are in the [current handoff](../../docs/references/006-p14-i10-ready-integration.md#contract-review--2026-11-03-utc7).

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../docs/references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../../docs/references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../docs/references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

## DAG-09 shared-attempt worker integration

Run `nx run platform:test-atomic-sharing` for the opt-in graph-enabled workflow:
four requests share catalog/stock/indicator attempts, each on a one-step JobRun;
two owners complete while cancellation before dispatch and after publication leaves
their shared work running. Actual
Kafka/MinIO/Python workers exercise barriers, input approval, replay, committed
offsets and Query Service output. Separate disposable containers are required.
The existing `test-integration` and `test-overlap` fixtures explicitly retain the
many-step route. See [scenario and execution evidence](../../database/diagnostics/p14/v2/i9-atomic-sharing-evidence.md).

## DAG Work Operations diagnostics

Add authenticated GET /api/v1/jobs/atomic-work/snapshot, /published-unfinished and
/work for Console. Shared packaged SQL also powers psql diagnostics; fixed named
parameters, <=7-day request windows, bounded pages and read-only repeatable-read
transactions with query/lock timeouts. Missing schema/query failures return safe 503,
invalid input 400. No schema migration, scheduler state/flags or Kafka contract change.
See [full contract and bounded verification](../../database/diagnostics/p14/v2/README.md).
The [expanded DAG-09 evidence](../../database/diagnostics/p14/v2/i9-verification-20261031.md)
records later HTTP/Console checks separately from activation and increment closure.

DAG-09 entry correction: all active scheduled non-retired non-signal presets retain
independent schedules because JobType reachability cannot prove complete upstream
work coverage. Existing signal/evaluation strategy, timeframe, exchange and request
checks remain. More entries are claimed through the same bounded batches; graph
acquisition still owns work reuse. No fixed seven-entry expectation or flag change.
See [correction and verification](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-09-scheduled-coverage-correction--2026-10-30).

The 2026-10-30 repair checks aggregate work budgets before child/outbox writes,
materializes accepted work without expanding again, preserves first input approvals
on publish/replay, and projects metadata-child partial warnings onto parent diagnostics.
Use `SchedulerOutboxService.boundPayload` for explicit replay of a stored intent.

DAG-09.a internal planning: `JobRunPreparationService.planGraphExpansion` uses active
definitions and real producer previews in a repeatable-read, read-only transaction.
Planning opens its own transaction even inside a writable caller; it sees committed
configuration, suspends the caller transaction and restores it afterward.
It returns immutable atomic work/dependencies without execution, outbox or Kafka
writes. Existing scheduled/manual preparation is not switched to this planning API.

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: Pending DAG-08/DAG-09 are planning extensions, not current runtime. Common expansion comes before graph-driven ancestors/shared ownership and definition consolidation; existing definitions remain config/presets and DAG-09.a/b/c are internal gates.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../../docs/plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

Output admission retries use APP_SCHEDULER_OUTPUTWRITERETRYMS (Spring property
app.scheduler.output-write-retry-ms, default 2000 ms, minimum 1000 ms). Set 30000
to restore the previous timer. Other dependency waits retain 30 seconds.
READY advancement also moves one matching unclaimed first-attempt writer forward
in the same transaction. Dispatch rechecks admission and ownership. Polling covers
locked rows, failures and missed wakeups. Monitor database load with [request diagnostics](../../database/diagnostics/requests/README.md).

### Listings evidence API

The authenticated GET /api/v1/jobs/listings reads VSDC observations on PostgreSQL 16.
Optional q (120 characters), exchange (HOSE, HNX, UPCOM), transfers (boolean)
and page (zero-based, 25 rows) scope the table. Totals and the last 20 VSDC
executions are independent of table filters. See [Listings](../../docs/architecture/flows/002-stock-sync.md#listing-sync).

### Online dispatch performance

GET /api/v1/jobs/atomic-work/snapshot adds performance for the same distinct attempt IDs
(up to 1,000) under repeatable read. PostgreSQL 16 reads contracts and outbox records.
The offline V18 SQL export remains unchanged. No worker payloads or raw reasons are returned.

- Outputs group exact required output objects. Show at most 20 with multiple writers or a retained output wait, ordered by pending writers first. Partition labels are clipped to 240 characters. For multi-output writers, the reason cannot identify a particular blocker.
- Latency is in milliseconds from attempt creation to first publish ACK. The residual median excludes attempts without complete upstream finishes and starts at the later of attempt creation and last upstream finish. Negative intervals are excluded. Neither metric establishes READY or worker start.
- Waiting counts distinct executions per allowlisted reason. Pending means an outbox message is still pending with that reason. Delayed requires a future availability time and no live lease. Historical retries and total blocked duration cannot be reconstructed.

### Local Requests API latency

The `omni_requests_api_latency_seconds` Prometheus histogram covers
GET `/api/v1/jobs/atomic-work/requests`.
Grafana estimates the server-side p95 over five minutes from the histogram,
including both successful and failed responses.
