# Plan 024 — MVP Polyglot Correlation and Sync Failure Logging

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

Future tracing extension, reserved by P14-I10 (2026-10-30): retain existing correlationId/requestId and header names. Canonical work identity is atomicWorkId; graph attempt is atomicAttemptId; query identity is existing queryId. Reserve optional traceContext with W3C traceparent/tracestate, future traceId/spanId/parentSpanId and durable query-level input-version/provenance snapshots. Shared work/batches use multiple links; query traces remain distinct from producer traces. No trace instrumentation, exporter, metadata migration or P11 reactivation is implemented/required here; existing no-trace MVP scope below remains unchanged.
See [identity and query tracing reservation](../DAG-dispatch-and-listings/design.md#end-to-end-work-identity-and-reserved-query-tracing).

## Current scheduling override — 2026-10-07

This plan is retained design/historical evidence, deferred under [TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md). It is not an automatic next phase. The canonical registry preserves implementation/evidence states but requires owner reactivation. Delivery/dependency wording below is historical proposal context, not authorization to start. Correctness/offset/provider risks remain separately eligible focused fixes; do not require a full logging rollout before data-loss remediation.

Plan ID: `024`
Status: Deferred Phase 11 supporting design; evidence states remain owned by the roadmap
Canonical increments: `P11-I1` through `P11-I5`
Primary outcome: know which sync failed, when it failed, where it failed, and why
Scope: Java Platform, Python workers, Kafka, jobs, scheduler outbox, HTTP support lookup, Fluent Bit, and VictoriaLogs
Delivery rule: implement the five canonical increments sequentially after `P4-I3` and `P8-I5` complete; production hardening remains technical debt

Canonical status, dependencies, execution order, and readiness are owned by
[`docs/plans/registry.md`](../registry.md)
and
[`docs/plans/LOG-polyglot-logging/README.md`](README.md).
This document supplies implementation detail and must not define a competing schedule.

Selected stack:

```text
structured JSON stdout -> Fluent Bit -> VictoriaLogs
```

Loki is not required. Grafana, Prometheus, VictoriaMetrics, OpenTelemetry, S3/MinIO log archive, Kubernetes, and HA are not MVP dependencies.

## Goal

Make a failed sync diagnosable without searching unrelated console output across services.

Starting from a job, symbol/work item, timestamp, or support ID, the operator must be able to answer:

1. Which sync operation failed?
2. When did it start and fail?
3. Which service and processing stage failed?
4. Which job execution, work item, Kafka record, and retry attempt were involved?
5. What normalized error category/code was reported?
6. What exception and safe diagnostic message explain the failure?
7. Is the failure retryable, and did a later attempt succeed?
8. Which Java -> Kafka -> Python -> Kafka -> Java events belong to the same flow?

This is a debugging MVP, not a complete observability platform.

## Outcome

After the MVP:

- Java and Python emit compatible single-line JSON logs;
- one `correlationId` follows the complete sync flow and survives outbox delay/retry;
- HTTP-triggered work also carries a `requestId`;
- every sync boundary emits a small set of stable lifecycle events;
- failures contain normalized, searchable diagnostic fields;
- Java MDC and Python `ContextVar` scopes are cleared after each request/record/task;
- Fluent Bit collects service stdout and sends it to one VictoriaLogs instance;
- an operator can query one `correlationId` and see the ordered failure trail;
- logging/collector/backend failure never changes the sync business result.

## Dataset Outputs

No analytical dataset output.

Operational logs are not market datasets and are not consumed by trading algorithms.

## Metadata Outputs

No dataset metadata output.

DatasetManifest, READY publication, and `dataVersion` lineage are unchanged.

## Algorithm Feature Outputs

No direct algorithm feature output.

## Algorithms Unlocked

No trading algorithm is unlocked. The MVP makes ingestion and analysis failures easier to diagnose.

## MVP Boundary

### Included

- shared `correlationId`, `requestId`, and existing job/execution identifiers;
- Java scoped MDC and Python scoped `ContextVar`;
- structured JSON for Platform, Analyzer, Ingestor, and Query Service;
- sync lifecycle events and a small error taxonomy;
- HTTP ingress/response header propagation needed for support lookup;
- Kafka producer/consumer header propagation;
- durable correlation on new job execution and scheduler-outbox rows;
- retry/failure/status propagation;
- minimal browser TypeScript header propagation and support-ID display;
- optional local/VM Compose profile with Fluent Bit and VictoriaLogs;
- saved debug queries and a short failure-investigation runbook.

### Explicitly excluded from MVP

- Kubernetes and Helm deployment;
- `VLCluster`, replicated VictoriaLogs, or multi-zone HA;
- VictoriaLogs snapshot backup/restore and disaster-recovery objectives;
- production SLO, RPO, RTO, capacity certification, and long outage testing;
- `vmauth`, multitenancy, mTLS, and enterprise RBAC;
- S3/R2/MinIO raw log archive;
- Grafana dashboards and a new alerting subsystem;
- OpenTelemetry traces, `traceId`, and `spanId`;
- dynamic sampling and advanced cardinality analysis;
- historical database backfill and immediate `NOT NULL` enforcement;
- Node/Pino implementation while no Node backend exists;
- browser log ingestion;
- automated privacy deletion workflow.

Excluded work is recorded under the production logging section of
`docs/technical-debt/004-post-mvp-roadmap-work.md`. None of it blocks the MVP.

## Identifier Semantics

| Field               | Lifetime                               | Source                             | MVP persistence                   | Purpose                                          |
| ------------------- | -------------------------------------- | ---------------------------------- | --------------------------------- | ------------------------------------------------ |
| `correlationId`     | Entire business flow                   | Accepted/generated at root         | New job execution and outbox rows | Primary end-to-end debug key                     |
| `requestId`         | Originating HTTP request/trigger chain | Accepted/generated at HTTP ingress | Outbox when available             | Support/request lookup                           |
| `executionId`       | One job execution                      | Existing scheduler domain          | Already durable                   | Job state and retry lineage                      |
| `parentExecutionId` | Parent/fan-out relationship            | Existing scheduler domain          | Already durable                   | Relate child executions                          |
| `triggerRequestId`  | Existing manual-trigger audit request  | Existing job operations API        | Existing audit persistence        | Distinguish domain request from HTTP `requestId` |

Do not alias these values. They are diagnostic metadata, never authentication, authorization, ownership, idempotency, or deduplication keys.

Canonical wire names:

```text
HTTP:
  X-Correlation-ID
  X-Request-ID

Kafka:
  x-correlation-id
  x-request-id
```

The existing manual-job API field and route parameter named `requestId` remain wire-compatible. Structured logs call that value `triggerRequestId`; HTTP transport context remains `requestId`.

## Current-State Findings

Scan base: `main` at `476d61d692525e484a28bb9c5ffe903b11faa3be`.

- Platform Logback references MDC `traceId`, but no shared context populates it.
- Kafka publishers/consumers do not propagate application correlation headers.
- Job execution and scheduler outbox rows do not persist correlation.
- Python services have no shared `ContextVar` logging context.
- TypeScript is currently browser-only.
- Core error handling creates a failure-only request ID that is disconnected from preceding logs.
- Logs cannot currently be queried in one place by business flow.

## Contract Ownership

Add:

```text
libs/contracts/observability/
  correlation-context.schema.json
  log-event.schema.json
  README.md
```

The contract defines:

- canonical field names and JSON types;
- HTTP and Kafka header names;
- ID validation and maximum length;
- required MVP lifecycle/error fields;
- `schemaVersion: 1`;
- prohibited fields and basic truncation/redaction rules.

Runtime code remains language-specific:

```text
Java   -> apps/core/.../shared/infrastructure/observability
Python -> libs/py-common/py_common/observability
Web    -> apps/omni-console HTTP client helper
```

Do not add correlation fields to every Protobuf payload. Headers carry transport context; jobs/outboxes carry durable context.

## Cross-Service Blast Radius

Code-review-graph analysis over representative Platform Kafka/persistence boundaries,
Python Kafka/runtime boundaries, Analyzer and Ingestor consumers, Query Service HTTP,
and Console source reports a high-risk radius with 43 directly selected nodes, 47
impacted nodes, and 33 additional files within two hops. This bounded result is only a
starting point: it does not prove safety across Kafka, HTTP, Compose, generated-contract,
or log-collection boundaries. The following reconciliation against
[`docs/README.md`](../../README.md), the system overview, Kafka contracts, database,
deployment, ownership, and flow documents is authoritative for planning.

| Area                       | Impact decision and reason                                                                                                                                                                                                                                                                                                                                                                                                                     |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform / Core            | **Impacted.** Add Java correlation context, scoped MDC, HTTP filter, Kafka header injection/extraction, structured lifecycle events, durable job/outbox snapshots, migrations, error mapping, and tests. Review scheduler, manual trigger, producer registry, status/upsert/signal consumers, scheduler outbox, notification outbox, exception mapping, Logback, and application configuration.                                                |
| Analyzer                   | **Impacted.** Every Analyzer Kafka consumer and status/derived-event publisher must install, propagate, and reset context; indicator, signal, evaluation, sector-wave, and sector-transition worker entry/failure boundaries require lifecycle/error instrumentation and isolation tests. Analytical calculations and feature meaning are unchanged.                                                                                           |
| Ingestor                   | **Impacted.** Stock-price, symbol, intraday-EOD, metadata, provider, storage, status, and upsert paths require Kafka context propagation, lifecycle/error instrumentation, provider taxonomy mapping, cleanup, and tests. Provider fetching and normalization semantics remain unchanged.                                                                                                                                                      |
| Query Service              | **Impacted for HTTP only.** Add ASGI correlation middleware, response headers, structured JSON logs, mapped-error reuse, CORS behavior, concurrent-request isolation, and tests. DuckDB query semantics, READY resolution, dataset paths, and storage ownership are unchanged.                                                                                                                                                                 |
| Omni Console               | **Impacted minimally.** Its shared HTTP client sends canonical headers, reads returned IDs, and displays a support ID. There is no browser log shipping, Node logging runtime, Kafka participation, direct storage access, or persistence change.                                                                                                                                                                                              |
| `libs/py-common`           | **Impacted.** Own shared `ContextVar`, JSON formatter/filter, ASGI middleware where reusable, aiokafka header helpers, lifecycle/failure helpers, validation, sanitization, and concurrency/cancellation tests used by all Python services. Service-specific stage/error mapping remains in each app.                                                                                                                                          |
| `libs/contracts`           | **Impacted, but not through Protobuf payload fields.** Add language-neutral observability JSON schemas and fixtures under `libs/contracts/observability`; review contract packaging/tests. Existing Proto3 business messages and generated files remain unchanged because transport context uses headers.                                                                                                                                      |
| Kafka topics/configuration | **Semantically impacted, literal topic names unchanged.** Every active Java/Python producer and consumer boundary must support additive canonical headers and legacy headerless records. `configs/shared/topics.yaml` needs review but no topic addition or rename is planned. Producer, consumer, retry, status, derived-event, tests, and [`docs/contracts/001-kafka-contracts.md`](../../contracts/001-kafka-contracts.md) change together. |
| PostgreSQL/persistence     | **Impacted.** Add nullable correlation/request columns and indexes as justified for job execution and scheduler outbox; include notification-outbox snapshot semantics if it exists at implementation time. Existing rows remain nullable and no destructive history backfill is planned. Migrations and repository/integration tests are required.                                                                                            |
| Object storage/manifests   | **No contract impact.** Correlation does not alter DatasetManifest JSON, READY-last publication, `dataVersion` lineage, Parquet schemas, logical dataset references, or `configs/shared/s3-paths.yaml`. Storage failures are logged with identifiers, but credentials, bucket names, physical paths, and payload bodies remain prohibited.                                                                                                     |
| Dataset writers/readers    | **Instrumentation impact only.** Ingestor/Analyzer writers and Query Service readers emit correlated lifecycle/failure logs around existing ports. Writer ownership, validation, immutable publication, and reader query behavior do not change.                                                                                                                                                                                               |
| Deployment/operations      | **Impacted in P11-I5.** Compose gains optional pinned Fluent Bit/VictoriaLogs services, private binding, bounded filesystem buffering, persistent volume, retention, health/restart behavior, example queries, and runbook updates. Applications continue through collector/backend failure. No Kubernetes, HA, production authentication, backup/RPO/RTO, or public binding is included.                                                      |
| Tests/CI                   | **Impacted across all participating projects.** Add schema fixtures, Java/Python context isolation, HTTP/CORS, Kafka propagation/legacy compatibility, persistence/restart, lifecycle ownership, redaction, Compose parsing/buffering, backend-unavailable, and end-to-end Java→Kafka→Python→Kafka→Java coverage. Use only confirmed project targets.                                                                                          |
| Documentation/guidance     | **Impacted.** Synchronize architecture, Kafka, database, deployment, job/stock/indicator/intraday flows, service READMEs, docs indexes, runbook, `AGENTS.md`, `CLAUDE.md`, and Zoo rules where implementation changes workflow or contracts.                                                                                                                                                                                                   |

Cross-language reconciliation must explicitly enumerate every active topic producer and
consumer from [`docs/contracts/001-kafka-contracts.md`](../../contracts/001-kafka-contracts.md), not
sample only indicator and stock-price paths. Each increment records either its touched
participants or a specific no-impact reason for deferred participants.

## Contract Impact

| Surface                  | MVP impact                                                                                  |
| ------------------------ | ------------------------------------------------------------------------------------------- |
| Kafka/service Protobuf   | No payload change; additive headers only; generated Proto3 remains unchanged                |
| Object-storage manifests | No change to JSON schema, READY, or lineage                                                 |
| Dataset paths/ownership  | No change; only correlated instrumentation around readers/writers                           |
| Java API                 | Internal observability helpers and transport boundary adapters                              |
| Python API               | Shared `py-common.observability` helpers                                                    |
| HTTP                     | Additive request/response headers in Platform and Query Service; Console client propagation |
| Database                 | Nullable correlation/request columns for new job/outbox rows                                |
| Configuration            | JSON log mode plus optional collector/backend settings; Kafka topic literals unchanged      |

Consumers must continue accepting Kafka records without headers during rollout.

## Sync Lifecycle Events

Use a stable `eventName`, not free-text messages, as the primary query field.

| Event                    | Level | Required timing                                     | Purpose                                |
| ------------------------ | ----- | --------------------------------------------------- | -------------------------------------- |
| `sync.started`           | INFO  | When a worker begins one logical work item          | Establish start time and attempt       |
| `sync.completed`         | INFO  | After output/status persistence succeeds            | Establish success and duration         |
| `sync.failed`            | ERROR | At the boundary that owns the failed work item      | Primary failure record                 |
| `sync.retry_scheduled`   | WARN  | When another attempt will occur                     | Explain retry delay/attempt            |
| `sync.blocked`           | WARN  | When a dependency prevents execution                | Separate dependency state from failure |
| `outbox.dispatch_failed` | ERROR | When scheduler outbox publish fails                 | Locate pre-worker Kafka failure        |
| `kafka.consume_failed`   | ERROR | When record processing fails before a domain result | Locate transport/decoding failure      |

One boundary owns the canonical `sync.failed` event for a work item. Lower layers may log supporting errors, but must not emit multiple canonical failure events for the same attempt.

### Required failure fields

```text
schemaVersion
timestamp
level
service
environment
eventName
message
correlationId
requestId                  # when available
executionId
parentExecutionId          # when available
jobDefinitionId            # when available
workType
workKey
stage
attempt
retryable
errorCategory
errorCode
exceptionType
exceptionMessage
durationMs                 # when start time is known
topic partition offset     # Kafka consumer failure
```

### MVP error taxonomy

| `errorCategory`       | Example causes                                              |
| --------------------- | ----------------------------------------------------------- |
| `PROVIDER_RATE_LIMIT` | HTTP 429, provider throttle                                 |
| `PROVIDER_AUTH`       | Invalid/expired provider credentials                        |
| `PROVIDER_TIMEOUT`    | Provider read/connect timeout                               |
| `PROVIDER_RESPONSE`   | Invalid response shape or provider error                    |
| `NETWORK`             | DNS, connection reset, unreachable host                     |
| `VALIDATION`          | Invalid command/payload/data                                |
| `DEPENDENCY_BLOCKED`  | Required upstream state/data unavailable                    |
| `KAFKA`               | Publish, consume, serialization, or deserialization failure |
| `DATABASE`            | Job/outbox/status persistence failure                       |
| `STORAGE`             | MinIO/S3/Parquet read/write failure                         |
| `INTERNAL`            | Unclassified application failure                            |

`errorCode` is a stable application/provider code where available. Do not use the full exception message as a code.

The first implementation may map unknown errors to `INTERNAL`; it must preserve `exceptionType`, a sanitized `exceptionMessage`, and stack trace so the taxonomy can be refined later.

## Canonical Log Example

```json
{
  "schemaVersion": 1,
  "timestamp": "2026-09-18T10:00:00.000Z",
  "level": "ERROR",
  "service": "ingestor",
  "environment": "local",
  "eventName": "sync.failed",
  "message": "Stock price sync failed",
  "correlationId": "4a948e9b-3c3d-47e3-aaf9-8409df7b3256",
  "requestId": "6d0de49c-c31d-4f87-b750-72bc258e1f71",
  "executionId": "598d1db0-5e97-45a4-bfaa-dcff35069563",
  "workType": "SYMBOL",
  "workKey": "FPT",
  "stage": "provider.fetch_eod",
  "attempt": 3,
  "retryable": true,
  "errorCategory": "PROVIDER_RATE_LIMIT",
  "errorCode": "HTTP_429",
  "exceptionType": "RetryError",
  "exceptionMessage": "Provider request exhausted retry policy",
  "durationMs": 30124,
  "topic": "sync-stock-prices-job",
  "partition": 0,
  "offset": 100
}
```

Optional fields are omitted rather than filled with misleading placeholders.

## Runtime Context

### Java

Add:

- immutable `CorrelationContext`;
- ID generation/validation helpers;
- `MdcScope implements AutoCloseable`;
- HTTP request filter;
- Kafka header helpers at shared publisher/consumer boundaries;
- explicit snapshot/task decorator only where an executor boundary requires it.

Use SLF4J MDC. Do not add another raw `ThreadLocal<Map<...>>`. Always restore/clear scope in `finally` or try-with-resources.

Remove the misleading `traceId:-system` Logback placeholder and emit JSON in production/observability mode.

### Python

Add under `libs/py-common/py_common/observability`:

- token-based `ContextVar` install/reset;
- JSON logging formatter/filter;
- aiokafka header extraction/injection;
- shared failure-event helper;
- optional ASGI middleware for services exposing HTTP.

Reset context after success, exception, cancellation, and consumer shutdown.

### TypeScript

The browser console only:

- sends `X-Correlation-ID` and `X-Request-ID`;
- reads returned IDs;
- shows the IDs in a support/error detail.

Do not add Pino, `AsyncLocalStorage`, or browser log shipping in the MVP.

## Propagation and Persistence

### HTTP

- accept one valid canonical UUID per header;
- generate missing/invalid values;
- never log rejected raw header values;
- return both IDs on success and mapped errors;
- never use IDs for authorization;
- propagate only to approved internal Omni HTTP destinations.

### Kafka

- producer removes duplicate canonical keys and adds one value per header;
- consumer validates headers before processing;
- missing/invalid legacy headers generate safe values and do not fail the record;
- retry/status/derived-event publishers preserve active IDs;
- every consumer closes context before the next record.

### Jobs and outbox

Add nullable columns:

```sql
job_execution_histories.correlation_id UUID
job_execution_histories.request_id VARCHAR(128)
scheduler_outbox_messages.correlation_id UUID
scheduler_outbox_messages.request_id VARCHAR(128)
```

MVP migration rules:

- all new root executions receive a correlation ID;
- children inherit the parent's correlation ID;
- new outbox rows snapshot the current durable IDs;
- dispatcher reads the row snapshot, never ambient MDC;
- retries preserve the same IDs;
- existing historical rows may remain null;
- no historical backfill or immediate `NOT NULL` constraint is required for MVP.

The future notification outbox must adopt the same snapshot semantics when implemented, but notification-outbox implementation does not block this plan.

## Minimal Collection

Applications emit one JSON object per line to stdout.

Fluent Bit:

- runs as a separate Compose service;
- reads container logs without mounting the Docker socket;
- parses Docker wrapping and application JSON;
- uses bounded filesystem buffering;
- adds trusted `service`, `environment`, and `instance` fields;
- sends records to VictoriaLogs;
- does not block application readiness.

VictoriaLogs:

- runs as one `VLSingle` Compose service with persistent local storage;
- binds only to the private Compose network or localhost;
- uses explicit time and disk retention suitable for local/home-lab use;
- provides the initial query UI;
- is not described as HA or fully production-ready.

MVP VictoriaLogs stream fields:

```text
service
environment
eventName
```

Do not make `correlationId`, `requestId`, `executionId`, `workKey`, exception text, or raw HTTP paths stream fields or metrics labels.

## Debug Queries and Runbook

Document equivalent LogsQL queries for:

```text
one correlationId ordered by timestamp
all sync.failed events in a time range
failures by service and stage
failures by workType/workKey
provider rate-limit failures
retryable failures with no later sync.completed
outbox dispatch failures
Kafka record by topic/partition/offset
```

Failure investigation:

1. Start from `executionId`, `workKey`, timestamp, or support ID.
2. Find the canonical `sync.failed` event.
3. Copy its `correlationId`.
4. Query all records with that correlation ID ordered by time.
5. Identify the last successful stage and first failed stage.
6. Inspect `errorCategory`, `errorCode`, `retryable`, attempt, and exception fields.
7. Check whether a later `sync.completed` exists for the same execution/work item.
8. Use Kafka coordinates only when record-level inspection/replay is required.

## Implementation Increments

The canonical roadmap owns all statuses and dependencies. At the time of this plan
revision, all five increments are `pending`; that statement is descriptive only and
must not be used to bypass roadmap readiness checks.

### P11-I1 — Correlation contract and structured logging

Canonical dependencies: `P4-I3` and `P8-I5`.

- Add observability JSON schemas and field glossary.
- Implement Java MDC and Python `ContextVar` scopes.
- Configure one-line JSON output.
- Add lifecycle-event helper and MVP error taxonomy.
- Add redaction/truncation rules for exception messages and stack traces.
- Add isolation, cleanup, schema, and error-mapping tests.

Exit: representative Java/Python `sync.started`, `sync.completed`, and `sync.failed` events validate against one schema with no context leakage.

### P11-I2 — HTTP and Console correlation propagation

Canonical dependency: `P11-I1`.

- Add HTTP request filter/middleware and response headers.
- Add minimal Console header propagation and support-ID display.
- Configure CORS to allow canonical request headers and expose canonical response headers.
- Reuse active identifiers in mapped error responses.
- Add missing, valid, invalid, duplicate, and concurrent identifier coverage.

Exit: a Console request can be located in Platform or Query Service logs by its returned correlation and request IDs without leaking context to another request.

### P11-I3 — Durable job and outbox correlation

Canonical dependency: `P11-I2`.

- Add nullable job-execution and scheduler-outbox correlation/request columns.
- Populate new root rows and inherit correlation for child executions.
- Snapshot durable identifiers when new outbox rows are created.
- Make dispatch and retry use the stored snapshot rather than ambient MDC.
- Preserve process-restart and retry behavior while keeping historical null rows compatible.

Exit: delayed dispatch and retry after restart retain the original stored identifiers.

### P11-I4 — Kafka correlation propagation and sync diagnostics

Canonical dependency: `P11-I3`.

- Inventory every active producer/consumer pair in `docs/contracts/001-kafka-contracts.md` and update all shared Java/Python Kafka boundaries; record explicit no-impact reasons for any deferred topic.
- Preserve identifiers through status, retry, and derived-event publication.
- Keep legacy headerless records compatible and clear context after every record.
- Instrument sync entry, completion, retry, blocking, and failure boundaries in Platform, Ingestor, and Analyzer.
- Map provider, Kafka, database, storage, validation, and dependency failures.
- Record stage, attempt, retryability, duration, work identity, and Kafka coordinates.
- Ensure exactly one canonical `sync.failed` per work-item attempt.
- Add integration coverage for provider 429/timeout/bad response, validation, storage, Kafka, and unknown exception paths.

Exit: Java -> Kafka -> Python -> Kafka -> Java keeps one correlation ID, and every tested failure answers which sync, when, where, why, retryability, and correlation trail.

### P11-I5 — Fluent Bit and VictoriaLogs deployment

Canonical dependency: `P11-I4`.

- Add an optional Compose profile with pinned Fluent Bit and VictoriaLogs images.
- Add bounded Fluent Bit filesystem buffering and a persistent VictoriaLogs volume.
- Add local/home-lab retention and private binding.
- Add saved/example LogsQL queries and the failure runbook.
- Test collector/backend unavailability and restart behavior without failing sync processing.

Exit: an operator finds a failed sync in VictoriaLogs and reconstructs the Java/Python/Kafka flow from one correlation ID.

## Verification

Required coverage:

- Java MDC nesting, cleanup, and reused-thread isolation;
- Python `ContextVar` reset, concurrent-task isolation, and cancellation;
- structured-log schema and prohibited-field fixtures;
- HTTP missing/invalid/duplicate ID handling;
- Kafka inject/extract, missing legacy headers, retry preservation, and cleanup;
- new job/outbox row persistence and restart/retry behavior;
- lifecycle event success/failure ordering;
- one canonical failure per attempt;
- error taxonomy mapping and safe unknown fallback;
- Fluent Bit parsing/buffering and VictoriaLogs search smoke test;
- collector/backend failure does not change business processing.

Required end-to-end scenario:

```text
manual/scheduled trigger
  -> Platform job execution
  -> scheduler outbox
  -> Kafka
  -> Python sync handler
  -> forced provider/storage failure
  -> status Kafka
  -> Platform
  -> VictoriaLogs correlation query
```

Assert:

- one `correlationId` across all boundaries;
- correct `executionId`, `workType`, and `workKey`;
- one canonical `sync.failed` for the failed attempt;
- failure timestamp, stage, attempt, retryability, category, code, exception, and Kafka coordinates;
- a clean context for the next unrelated request/record.

Candidate Nx targets must be confirmed from each `project.json` before execution:

```text
nx run contracts:test
nx run platform:build
nx run py-common:lint
nx run py-common:test
nx run analyzer:lint
nx run analyzer:test
nx run ingestor:lint
nx run ingestor:test
nx run query-service:lint
nx run query-service:test
nx run omni-console:lint
nx run omni-console:typecheck
nx run omni-console:test
```

Executable checks are **not run** for this documentation-only revision.

## Acceptance Criteria

- [ ] Java and Python logs validate against one schema.
- [ ] Every backend log is one JSON line and contains no prohibited payload/credential fields.
- [ ] Java uses scoped MDC without a second raw ThreadLocal store.
- [ ] Python uses token-reset `ContextVar`.
- [ ] HTTP returns correlation/request IDs on success and error.
- [ ] Kafka producers/consumers preserve or safely create canonical headers.
- [ ] New job executions and scheduler-outbox rows persist correlation.
- [ ] Retry and restart preserve the same correlation ID.
- [ ] Every sync attempt emits start plus either completed or one canonical failed event.
- [ ] Failed events contain when, service, stage, work identity, attempt, retryability, category/code, and safe exception details.
- [ ] Java -> Kafka -> Python -> Kafka -> Java is queryable by one correlation ID.
- [ ] Fluent Bit/VictoriaLogs are optional and never affect application readiness.
- [ ] A documented query/runbook locates the cause of a failed sync.
- [ ] Production hardening remains explicitly deferred and does not block MVP completion.

## Technical Debt Boundary

Move to post-MVP technical debt:

- Kubernetes/Helm and cluster operations;
- VictoriaLogs HA or `VLCluster`;
- production authentication proxy beyond private/localhost MVP binding;
- backup/restore, RPO/RTO, and disaster recovery;
- numeric SLOs, formal load/capacity certification, and long outage tests;
- full alerting/dashboards stack;
- raw S3/R2/MinIO log archive;
- OpenTelemetry tracing;
- advanced sampling/cardinality governance;
- historical DB backfill and enforced non-null correlation;
- full privacy deletion automation;
- future Node logging runtime.

These items may be promoted independently after the MVP proves useful failure diagnostics.

## Repository Guidance Updates

MVP implementation must review and update where applicable:

```text
docs/INDEX.md
docs/README.md
docs/architecture/001-system-overview.md
docs/contracts/001-kafka-contracts.md
docs/contracts/002-data-lake.md
docs/contracts/003-database.md
docs/operations/ and applicable Compose documentation
docs/architecture/flows/001-job-execution.md
docs/architecture/flows/002-stock-sync.md
docs/architecture/flows/003-indicator-signal.md
docs/architecture/flows/005-intraday-eod.md
docs/development/001-where-to-change.md
apps/core, Analyzer, Ingestor, Query Service, Console, and py-common READMEs
AGENTS.md
CLAUDE.md
.roo/rules/
```

For each reviewed canonical area, the implementing increment updates it or records a
specific no-update reason. A graph-hop result alone is not acceptable evidence that a
Python worker, Kafka participant, storage boundary, migration, configuration surface,
or operational document is unaffected.

This documentation-only revision reconciles this supporting plan with the existing
canonical Phase 11 schedule. Runtime, canonical flow/data documentation, and
repository guidance change when implementation begins.

## Non-Goals

- No direct application appender to VictoriaLogs, S3, or MinIO.
- No Loki dependency.
- No PostgreSQL log storage.
- No browser log shipping.
- No logging of payload bodies, authorization values, cookies, credentials, provider tokens, SQL text, or arbitrary headers.
- No trace IDs in business payloads.
- No production-ready or HA claim for the MVP Compose stack.
- No blocking the MVP on deferred production-hardening work.

## Field/DTO Inventory and Bounded Delivery — 2026-10-07

Design inventory, not a claim that fields are missing from source or already implemented. [Cross-plan register](../../references/002-planned-field-dto-impact.md) defines ADD/REUSE/SEMANTIC/DERIVED/UNRESOLVED and LOW/MEDIUM/HIGH impact. Exact names/types/nullability/defaults/transport must be reconciled with source before code or migration. Existing statuses, dependencies and owner gates remain unchanged.

| Surface                     | Field/DTO change                                                                                                                                                                                                                 | Impact and behavior                                                                                                                              |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| HTTP/Kafka context          | correlationId/requestId via named headers; reuse executionId/parentExecutionId/triggerRequestId                                                                                                                                  | MEDIUM additive propagation; preserve manual API requestId meaning, do not alias identifiers.                                                    |
| Job/outbox persistence      | Diagnostic correlationId and requestId where specified                                                                                                                                                                           | HIGH additive DB and delayed-message compatibility; never ownership or dedup identity.                                                           |
| Structured failure envelope | schemaVersion/timestamp/level/service/environment/eventName/message, IDs, workType/workKey/stage/attempt, retryable/errorCategory/errorCode/exceptionType/exceptionMessage, durationMs and topic/partition/offset when available | MEDIUM logging contract; nullable/omitted optional evidence, sanitized messages, bounded cardinality. Exact types freeze before adapter rollout. |
| Collector deployment        | Existing application's structured output plus collector/backend settings                                                                                                                                                         | MEDIUM operations; collector failure must not fail business processing.                                                                          |

Small tasks: local shared logger/schema adapter → HTTP propagation → persistence/outbox context → Kafka propagation → collector deployment. Keep diagnostics distinct from P13 execution evidence: a log line alone is not an authoritative state transition. Scope remains deferred/owner-gated.
