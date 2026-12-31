# Where to Change

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

[TD-020](../technical-debt/020-session-runtime-operations.md) governs operation by
session. Use the [approved readiness contract](../references/020-i10-postgres-only-cutover.md)
for affected-scope proof/byte validation, write safety and bounded recovery.
The earlier 56-partition checklist predates the
[November 20 physical baseline verification](../references/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance).

Current DAG-10 authority amendment (November 16): [PostgreSQL-only defaults, V27 JPA
schema and retained evidence](../references/020-i10-postgres-only-cutover.md).
Start at SchedulerConfig/OutputReadinessProvider, shared Python settings/readers
and V27. Active readers require PostgreSQL evidence. TD-020 governs deferred
continuous rollout and scheduled reconciliation.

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

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

For DAG Work Operations, inspect Platform AtomicWorkDiagnosticsService,
GraphWorkOperationsController and src/main/resources/diagnostics/p14, then Console
src/operations and App navigation. psql entrypoints include the same packaged SQL.
No scheduler repair or READY mutation is part of this surface. See
[ownership, API and local gates](../../database/diagnostics/p14/v2/README.md).

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: For pending DAG-08, start with common expansion and all producer/creation-route adapters plus dated worker semantics. For DAG-09.a/b/c, compose static mapping, implement shared work, then consolidate definitions only after parity. Outbox publication must not expand stored work twice.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

Use this guide after reading [System overview](../architecture/001-system-overview.md). It maps common product or architecture changes to the first place to inspect.

## Quick Navigation

| Change                               | Start here                                                                                                                                                                                   | Also check                                                                                                                                                                                                                                                                                                                                 |
| ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Data provider integration            | [`apps/ingestor/app/stocks`](../../apps/ingestor/app/stocks)                                                                                                                                 | [`apps/ingestor/app/handlers`](../../apps/ingestor/app/handlers), [Data lake](../contracts/002-data-lake.md)                                                                                                                                                                                                                               |
| Stock price ingestion                | [`apps/ingestor/app/handlers/stock_prices.py`](../../apps/ingestor/app/handlers/stock_prices.py)                                                                                             | [`topic-sync-stock-prices`](../contracts/001-kafka-contracts.md#topic-sync-stock-prices), [`eod`](../contracts/002-data-lake.md#eod)                                                                                                                                                                                                       |
| Symbol ingestion                     | [`apps/ingestor/app/handlers/symbols.py`](../../apps/ingestor/app/handlers/symbols.py)                                                                                                       | [`topic-sync-symbols`](../contracts/001-kafka-contracts.md#topic-sync-symbols), [`topic-upsert-symbols`](../contracts/001-kafka-contracts.md#topic-upsert-symbols)                                                                                                                                                                         |
| Listing metadata                     | [`Ingestor VSDC acquisition`](../../apps/ingestor/app/handlers/vsdc_listings.py) and [`Platform listing module`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/listings) | [Listing sync flow](../architecture/flows/002-stock-sync.md#listing-sync)                                                                                                                                                                                                                                                                  |
| Indicator calculation                | [`apps/analyzer/app/indicators`](../../apps/analyzer/app/indicators), [`apps/analyzer/app/calculations/indicators.py`](../../apps/analyzer/app/calculations/indicators.py)                   | [Indicator/signal flow](../architecture/flows/003-indicator-signal.md), [`indicators`](../contracts/002-data-lake.md#indicators)                                                                                                                                                                                                           |
| Signal rule                          | [`apps/analyzer/app/signals`](../../apps/analyzer/app/signals)                                                                                                                               | [Indicator/signal flow](../architecture/flows/003-indicator-signal.md), [`signals`](../contracts/002-data-lake.md#signals)                                                                                                                                                                                                                 |
| Sector Wave model                    | [`apps/analyzer/app/sector_wave`](../../apps/analyzer/app/sector_wave)                                                                                                                       | [Sector wave flow](../architecture/flows/004-sector-wave.md), [`features/symbol`](../contracts/002-data-lake.md#symbol-features), [`features/sector`](../contracts/002-data-lake.md#sector-features)                                                                                                                                       |
| Sector Transition research           | [`apps/analyzer/app/sector_transition`](../../apps/analyzer/app/sector_transition)                                                                                                           | [Sector wave deferred research](../architecture/flows/004-sector-wave.md#deferred-research-sector-transition-and-recommendation), [`topic-sector-transition-analyze`](../contracts/001-kafka-contracts.md#topic-sector-transition-analyze), [`sector-transition-predictions`](../contracts/002-data-lake.md#sector-transition-predictions) |
| Scheduler or job orchestration       | [`apps/core/src/main/java/com/omni/platform/modules/scheduler`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler)                                                           | [Job execution flow](../architecture/flows/001-job-execution.md), [`JobProducerRegistry`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/producers/JobProducerRegistry.java), [Database](../contracts/003-database.md)                                                                                                  |
| Dependency dispatch policy           | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies)                                 | Scheduler outbox candidate/claim code, PostgreSQL readiness guard, exact run/work identity, metadata barrier, [job flow](../architecture/flows/001-job-execution.md)                                                                                                                                                                       |
| Static topology or dispatch planning | [`apps/core/src/main/java/com/omni/platform/modules/scheduler`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler)                                                           | [DAG](../plans/DAG-dispatch-and-listings/README.md), job-definition seeds, scheduler-outbox snapshot/candidate repositories, existing dependency registry/guard, claim/fencing tests. Keep topology/planning separate from input readiness.                                                                                                |
| Kafka topic or payload contract      | Producer + consumer + [`libs/py-common/py_common/messaging`](../../libs/py-common/py_common/messaging) + [`configs/shared/topics.yaml`](../../configs/shared/topics.yaml)                    | [Kafka contracts](../contracts/001-kafka-contracts.md), status metadata preservation, tests on both sides                                                                                                                                                                                                                                  |
| Notification policy                  | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/notifications`](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/notifications)                               | [Job execution flow](../architecture/flows/001-job-execution.md), notification templates, job service tests, policy registry tests                                                                                                                                                                                                         |
| Notification delivery/outbox         | [`apps/core/src/main/java/com/omni/platform/modules/notifications`](../../apps/core/src/main/java/com/omni/platform/modules/notifications)                                                   | [`database/migrations`](../../database/migrations), [Notification Outbox plan](../plans/NOTIF-notifications/references/notification-outbox.md), [Database](../contracts/003-database.md), transport/claim/retry/configuration tests                                                                                                        |
| S3 path or dataset layout            | [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml) + path builders in [`libs/py-common/py_common/config`](../../libs/py-common/py_common/config)                           | [Data lake](../contracts/002-data-lake.md), all producers and consumers of the dataset                                                                                                                                                                                                                                                     |
| Shared Python abstraction            | [`libs/py-common`](../../libs/py-common)                                                                                                                                                     | Analyzer and Ingestor imports/tests                                                                                                                                                                                                                                                                                                        |
| Database schema                      | [`database/migrations`](../../database/migrations) + owning Platform module                                                                                                                  | [Database](../contracts/003-database.md), Platform tests                                                                                                                                                                                                                                                                                   |
| Local runtime command                | Relevant [`project.json`](../../apps/analyzer/project.json)                                                                                                                                  | Use Nx targets only                                                                                                                                                                                                                                                                                                                        |

## Decision Tree

```mermaid
flowchart TD
  Change["What are you changing?"]
  Provider["External data provider or raw data ingestion"]
  Analytics["Analytical calculation"]
  Orchestration["Scheduler, job state, Platform API"]
  Notification["Job notification behavior"]
  Contract["Kafka payload/topic or S3 path"]
  Shared["Reusable Python infrastructure"]
  DB["Platform database schema"]

  Change --> Provider
  Change --> Analytics
  Change --> Orchestration
  Change --> Notification
  Change --> Contract
  Change --> Shared
  Change --> DB

  Provider --> Ingestor["Start in apps/ingestor"]
  Analytics --> Analyzer["Start in apps/analyzer"]
  Orchestration --> Platform["Start in apps/core scheduler module"]
  Notification --> Policy["Start in scheduler notifications policies"]
  Contract --> Both["Update producer + consumer + tests + docs"]
  Shared --> Common["Start in libs/py-common"]
  DB --> Migration["Add database/migrations/V<N>__*.sql"]
```

## Adding a Job Type

1. Add or reuse a `JobDefinition.JobType` value in Platform.
2. Add a `JobProducer` that returns the value from `getJobType()`.
3. Do not edit `JobScheduler` dispatch for the new type; `JobProducerRegistry` resolves the registered producer.
4. Add the seed identity/producer configuration in `JobDefinitionConfig` and its typed definition-level predecessor declaration in `StaticDefinitionDependencies`. `StaticJobTopologyProvider` exposes that declaration through the existing process-local topology API. Multiple definitions can map to one `JobType` node; preserve strategy-specific predecessor sets. Retain matching seed `dependsOnJobs` JSON for the catalog compatibility reader and parity tests until its documented removal gate passes; parity/startup already have local executed evidence in DAG. JSON is not the active topology authority.
5. Add producer and registry tests, worker consumer tests for the Kafka payload, and topology tests for new or changed edges/mappings.
6. Update [Job execution flow](../architecture/flows/001-job-execution.md) and [Kafka contracts](../contracts/001-kafka-contracts.md) when payload semantics change.
7. Keep dataset readiness decisions in Platform's dependency registry and scheduler-outbox dispatch; `dependsOnJobs` topology does not replace `dependsOnDatasets`, PostgreSQL proofs, or exact-version checks.
8. Do not add a producer-local graph, persisted graph table, or infer readiness from topology position.

## Safe-write mechanics

JobRun persistence starts in scheduler `runs/FrozenJobRunPath`, `runs/JobRunSnapshot`
and `repositories/JobRunRepository`; V12 owns its frozen scoped instance schema.
DAG-03.c preparation lives in `runs/JobRunPreparationService` and `JobRunWorkContext`,
the producer overloads and `SchedulerOutboxService.enqueueRunStep`. V13 owns closed
execution/message membership. The route defaults off; preserve legacy entry points,
nullable links, bounded expansion and the DAG-02 resolver/capability boundary. Writing
a snapshot or enqueuing before a target does not authorize completion admission;
DAG-04 must prove that before activation.

When changing prepared SYNC_SYMBOLS membership, review `SymbolUpsertConsumer`
together with `JobService.isRunPreparedExecution` and V13 parent guards. Result
symbols must not append execution children to a closed EXCHANGE work set.

Reusable writer mechanics may share immutable intent identity, fenced lease/claim,
atomic conditional transitions, bounded retry, idempotent completion, and the rule
that input is not acknowledged before output is durable. These mechanics do not
include dependency eligibility. Future Python writer adoption remains separate
roadmap work; do not create a generic dispatcher or move manifest dependency policy
into a writer while reusing safe-write primitives. The inactive DAG-02 source is
backlog-only scaffolding. The owner-approved [DAG](../plans/DAG-dispatch-and-listings/README.md)
revision requires execution-centered summaries and parent membership grouped by
business group/date/run, with closed-membership completion barriers before advancing.
Do not infer completion from an empty outbox or correlate runs by trigger timestamps.
The planner returns node/cohort/parent scope and quota without SQL or manifest reads;
BANKS and REAL_ESTATE remain independent, and symbol-level grouping is deferred.
Incomplete evidence fails closed; the cursor remains caller-owned, not persisted state.
`DependencyGuard` remains the required-input readiness
authority and atomic outbox claims remain the execution fence. Do not call the planner
from runtime dispatch. Completed DAG-04 uses the separate JobRun snapshot/planner/coordinator, scoped candidate queries and guarded fallback.
DAG-02 owns the static contract; DAG-03 persists JobRun and immutable scoped step membership.
Use jobRunId for cross-step correlation; runtime state is PostgreSQL-first, not an authoritative RAM cache.

## Adding a Notification Policy

Use the default policy for generic job success/failure notifications. Add a custom `JobNotificationPolicy` only when a job type needs domain-specific wording, metadata rendering, or event type selection. Keep notification decisions in the policy layer, not in `JobService`, `JobScheduler`, or producers.

For delivery behavior, start in the notifications module instead. Keep
`scheduler_outbox_messages` and `notification_outbox_messages` separate; share only
claim/lease/fencing mechanics. Persist typed requests and logical channels, resolve
credentials and concrete destinations only at dispatch, and update the migration,
configuration examples, focused tests, [job flow](../architecture/flows/001-job-execution.md), and
[database reference](../contracts/003-database.md) together.

## Kafka Contract Rule

Do not update a Kafka producer or consumer in isolation. When changing a topic, event schema, field semantics, serialization, validation, or error-handling contract:

1. Find the producer.
2. Find the consumer.
3. Update shared payload/config abstractions if used.
4. Update tests for both sides.
5. Update [Kafka contracts](../contracts/001-kafka-contracts.md).
6. Check impact radius before merging.

## Storage Contract Rule

Do not add bucket names or object names to Kafka job messages for routing. Workers derive object paths from shared path builders backed by [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml).

When changing storage layout:

1. Update [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml).
2. Update path builders and tests.
3. Update all producers and consumers of that dataset.
4. Update [Data lake](../contracts/002-data-lake.md).

## Verification

For failed Python CI jobs, use the source-bound
[CI repair runner](../../tools/ci_fix.md), exposed as `nx run omni:ci-fix`.
It reuses declared Nx targets/check_result, isolates each package environment and
does not turn a local repair into hosted CI or increment-completion evidence.

### Formatting scope

Repository tooling regressions run through `nx run omni:tools-test`,
`nx run omni:ci-policy-test` and `nx run omni:format-test`. CI runs all three
before stack selection; local `omni:verify` includes them in its required manifest.

On Windows, the formatter and Gradle launchers request hidden child consoles;
`tools/check_result.py` uses `CREATE_NO_WINDOW` while preserving captured logs and
exit codes. These options address console flashes from repository launchers, not
external terminal hosts or test CPU/RAM consumption. Interactive console input is
not supported through the check-result runner.

```bash
# Changed files: staged + unstaged + untracked, relative to the current Git index
nx run omni:format

# All tracked files and untracked files not excluded by Git
nx run omni:format --all
```

Both modes apply `.prettierignore`, skip deleted/non-regular files and leave the Git
index untouched. Prettier formats supported files; Python files in each project's
existing lint roots receive Ruff fixes and formatting through that project's
`lint-fix --configuration=changed`. Unchanged files are not added to the default
scope; a clean worktree is a no-op. Commit-range/branch comparisons are not implied.
File contents are formatted as a whole, including unstaged content in partially
staged files. Review and stage the resulting edits explicitly before committing.

The root target uses [format-workspace.cjs](../../tools/format-workspace.cjs).
`omni:format-test` covers Git selection, Python ownership and Java routing, including
unknown Prettier parser retention, ignore rules, safe batching and error propagation. Direct Python
`lint-fix` and `python-lint-fix` retain their existing full-project scope.
Both full-project and changed-file Python fixes run `ruff check --fix-only`, then
`ruff format`, then a strict `ruff check --no-fix --no-fix-only`. Leftover lint
diagnostics cannot prevent the formatter from running merely because they are not
auto-fixable. The final check still fails on remaining E501 or other violations.
Ruff makes a best-effort attempt to wrap code at 88 columns; long prose comments
and string literals may still require manual wrapping. No E501 suppression or
line-length increase is configured. This pipeline change has not yet been executed.
Platform Java files under `apps/core/src/main/java` and `src/test/java` are routed
through `nx run platform:format`. This uses the isolated Gradle `javaFormatter`
configuration with pinned `google-java-format:1.29.0`, the existing JDK 21 toolchain
and AOSP 4-space indentation. It does not reorder/remove imports, rewrite string
literals or reformat Javadoc. Runtime/test classpaths and root Prettier are unchanged.
Files remain in the selected Git inventory, respect `.prettierignore`, and are
passed in bounded JSON batches rather than interpolated shell arguments. Gradle
validates real paths against Platform Java source roots before writing. Generated
Java outside these roots is excluded. Formatter syntax/download/toolchain failures
fail the Nx command instead of silently reporting success. The first run may need
Maven Central access to populate the isolated formatter dependency cache.

`nx run platform:format` directly formats changed Platform Java files. Root
`omni:format --all` includes all eligible Platform Java sources; direct invocation
of the Gradle task without an explicit file inventory fails closed. No Java compile
or test task is a dependency of formatting. Protobuf is not handled by this target;
use its existing contract-specific targets. Other unknown Prettier types are skipped.
The `--all` mode uses Git inventory rather than recursively scanning ignored
dependency, cache or external directories.

This developer-tooling change affects root formatting and Platform's build-tool-only
Java formatter target. Analyzer, Ingestor, Query Service and py-common retain their
existing Ruff routing; Console and contracts retain their source behavior. Platform
Java formatting changes layout in selected files, not application behavior or APIs.
Kafka, lake, database, shared runtime configuration,
dataset ownership, persistence and operations have no behavioral impact. CI runs
the selection regression tests. No roadmap increment status or runtime contract
changes; canonical architecture, flow, data, deployment and agent policy need no
updates for this command-scope change. The new Java route and regression tests are
source-present; their current execution status is recorded in ReleaseNotes. The
earlier Prettier-only PASS did not cover Java. This feature does not add Java
format-check enforcement to CI or change the root Prettier lint target.

### Service checks

For workflow selection, immutable contract baselines, locked Python environments
and required-check semantics, see [CI Quality Gate](004-ci-quality-gate.md).

Use Nx targets from the workspace root. Inspect a project before running unfamiliar operations:

```bash
nx show project analyzer
nx show project ingestor
nx show project platform
nx show project py-common
```

Common checks:

```bash
nx run analyzer:test
nx run analyzer:lint
nx run ingestor:test
nx run ingestor:lint
nx run py-common:test
nx run py-common:lint
nx run platform:build
```

## JobRun-aware admission — DAG-04

JobRun snapshot/planner/store/coordinator live under `scheduler/planning`.
`SchedulerOutboxDispatcher` evaluates DependencyRegistry, claims through the
coordinator, renews the live fence before each send, then fences retry/ack.
`SchedulerOutboxService` owns ordered poison-safe batch loading and approved
versions after claim; repository SQL owns status/availability/lease/token checks.
Keep the locked reread on the same connection and Kafka outside admission locks.
Preparation stays disabled; use [DAG-04 completion](../plans/DAG-dispatch-and-listings/design.md#dag-04c-integrated-admission-and-completion--2026-10-24) and
the [rollout runbook](../operations/004-job-run-admission-rollout.md) before changes.

## Legacy outbox normalization — DAG-07

V15 under database/migrations validates and normalizes historical parent-FK aliases
transactionally, then guards future FK/payload execution identity. Applied migrations
and JobRun membership guards must not be rewritten or disabled. SchedulerOutboxService
uses the canonical work FK and rejects mismatching identities; JobRunDispatchStore
locks that work row without waiting before approved-input metadata updates.
SchedulerOutboxIdentityMigrationPostgresTest exercises V14 upgrade/fresh install,
preservation, failure rollback, strict writers, linked/closed membership, lock
timeout and actual post-upgrade claim/retry/ack/status services. Legacy diagnostic
poison fixtures explicitly target V14; normal admission/preparation runs V15.
Retained deployment follows the [cutover/recovery runbook](../operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07).

## Scheduler diagnostics and read-model handoff — DAG-05

Versioned SELECT-only SQL, parameter/bound/safety instructions and the observation
dictionary live in [database/diagnostics/p14/v1](../../database/diagnostics/p14/v1/README.md).
JobRunDiagnosticsPostgresTest executes the actual SQL; SchedulerDiagnosticsFixture
is disposable test data, not a runtime service or a retained-data cleanup tool.
JobRunDispatchBenchmarkPostgresTest and JdbcMeasurementProbe record actual
JDBC/pool behavior only in tests; PlatformStartupPostgresTest exposes an optional
test initializer and preserves its existing default isolation. Reproduction and
source-bound results live beside the SQL. Production admission/status ownership
remains unchanged.

DAG-05's [operator contract and fixtures](../../database/diagnostics/p14/v1/read-model.md)
extend run_steps.sql additively. JobRunReadModelPostgresTest exercises the contract
against actual PostgreSQL for frozen paths, per-run counts, wait/unknown reasons,
capture clocks and unavailable evidence. OPS owns any future API/UI consumer;
do not introduce runtime DTOs or infer worker processing from these observations.

## Deferred operator job triggers — DAG-03.d

JobOperationsController keeps catalog/detail/execution reads and HTTP 410
tombstones for retired manual trigger/audit routes. Execution lookup belongs to
JobOperationsCatalogService. No ManualJobTrigger entity/repository/service or
manual allow-list remains. V14 removes only its old audit table after old readers
stop. Console JobsPanel/DatasetExplorer retain read-only behavior. See TD-017 and
DAG before reintroducing operator triggering; internal MANUAL preparation is
not a public feature. Automatic scheduling and data-plane contracts are unchanged.
