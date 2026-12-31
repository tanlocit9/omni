# Plan 029 — Operator Trust Console

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

P14 review preparation (2026-10-30): [v2 SQL and offline dashboard](../../../database/diagnostics/p14/v2/README.md)
were extended at owner request into a Console Work Operations view with authenticated
Platform snapshot/publication/work GETs. This source delivery does not complete
Phase 13 or activate I10; worker processing, READY, metadata lag and query traces
remain unknown/planned. SQL/API/Console regression source is added but not run.

Current availability (I3.d owner decision, 2026-10-21): operator job triggering
is deferred under TD-017; read-only jobs/data inspection remains. Existing manual
service references below are historical or future reactivation context, not
current callable APIs. Do not enable manual/backfill routes from this plan alone.

Status: Owner-approved Phase 13 supporting implementation plan. Canonical increment status, dependencies, readiness, and execution order belong to the [increment registry](../registry.md). This planning document does not claim that Phase 13 runtime behavior exists.

Owner decisions recorded: 2026-10-06; revised 2026-10-07 for delivery priority and Query Service memory caching.

## Goal

Make Omni Console open with truthful answers to three operator questions, in this fixed order:

1. What is the pipeline doing now, how quickly is it progressing, and when will eligible scheduler-outbox backlog be published?
2. Is EOD data sufficient and trustworthy for the expected trading dates?
3. What small, fixed market review can be shown from existing trusted datasets?

Deliver this without conflating dispatch with processing, metadata readiness with row-level data health, or an estimate with an SLA. Establish the measurement baseline before Phase 12 chooses worker concurrency, Platform status batching, or an independent writer. Basic Job Operations and the fixed shell follow P14-I4/P13-I1 and do not wait for P14-I5; a JobRun-specific graph view consumes I5. Data Health retains its separate P3-I4/P7-I2 dependencies. The [increment registry](../registry.md) owns this scheduling boundary.

## Outcome

After Phase 13 is implemented and verified:

- Omni Console opens on fixed, code-owned sections ordered **Job Operations → Data Health → Market Review**;
- Job Operations distinguishes dependency wait, dispatch wait, worker wait, processing, status-application wait, and completion using authoritative evidence;
- operators can inspect current lag, outstanding work, daily throughput, processing and end-to-end duration, and scheduler-outbox publish-drain estimates;
- daily throughput uses jobs/minute as its primary unit while also showing jobs/hour and total jobs/day, separated by job type and service;
- EOD Data Health performs an explicit, manual, bounded read-only scan of actual Parquet and records exact result provenance;
- Data Health distinguishes never scanned, no issue, issues found, and stale scan results;
- a small Market Review reuses existing fixed widgets and bounded Query Service contracts after operational trust surfaces;
- Raw SQL remains available only as a de-emphasized secondary tool and is not expanded by this phase;
- no Phase 13 action repairs data, launches a backfill, rewrites execution history, mutates READY state, or automatically changes worker capacity.

## Verified Baseline and Conflicts

| Area                | Existing source capability                                                                                                                                                                                              | Missing capability                                                                                                                                                                          | Conflict resolved by this plan                                                                                                                                   |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Job operations      | Platform exposes read-only job catalog, execution status and recent parent history; operator triggering is deferred under TD-017. Console has a Jobs panel. Scheduler outbox persists dependency and publication state. | Authoritative stage timestamps, stage counts, queue/processing/end-to-end/status lag, daily throughput, stall heuristics, and publish-drain estimates.                                      | Child executions are currently marked `RUNNING` and receive `startedAt` during dispatch preparation. That state cannot truthfully mean active worker processing. |
| EOD inspection      | Query Service resolves logical READY identities and runs bounded DuckDB queries over Parquet. Existing dashboard endpoints expose selected EOD aggregates and manifest provenance.                                      | Manual row-level checks for expected dates, duplicates/conflicts, fields, OHLCV validity, corruption, and schema mismatch, with exact result provenance retained in a bounded memory cache. | Manifest readiness/freshness is not proof that every expected symbol/date row is present and valid.                                                              |
| Console composition | A compile-time widget registry and fixed EOD/signal widgets exist. Market Dashboard is currently the default section.                                                                                                   | Operator-first composition and shared filters across operations, health, and a small market review.                                                                                         | The owner-approved product order supersedes the prior market-first default while retaining reusable widget/query source.                                         |
| Capacity planning   | Phase 12 requires measurement before concurrency and batching.                                                                                                                                                          | A truthful operator-visible baseline whose stages and rates are comparable.                                                                                                                 | P12-I1 must depend on P13-I1 so concurrency, bulk-status, and writer decisions do not rely on ambiguous `RUNNING` rows.                                          |

Source presence is baseline evidence only. It does not make a Phase 13 increment implemented, verified, or completed.

## Operator Journeys

### Pipeline operations

```text
Open Omni Console
  -> Job Operations
  -> inspect outstanding work by truthful stage
  -> filter by date, job type, service, topic/group, stage, or status
  -> compare jobs/minute, jobs/hour, jobs/day, and duration percentiles
  -> inspect scheduler-outbox publishable backlog and estimated drain time
  -> distinguish idle, progressing backlog, suspected stall, and unknown evidence
```

### EOD trust review

```text
Open Data Health
  -> select supported exchange/date/symbol scope
  -> inspect previous scan state and exact provenance
  -> explicitly start a bounded manual scan
  -> review expected-date classifications and data-quality findings
  -> use Dataset Explorer for read-only evidence when needed
```

The scan offers no repair, backfill, readiness mutation, dependency bypass, or browser-to-Kafka action.

### Market review

```text
Open Market Review
  -> inspect a small fixed set of existing trustworthy widgets
  -> apply bounded exchange/date/symbol filters
  -> see effective dates and data versions
  -> return to Job Operations or Data Health when a source is stale or unavailable
```

## Stage and Timestamp Semantics

Phase 13 must not redefine one overloaded execution status into several inferred stages. It must expose stage evidence explicitly and preserve compatibility for historical rows.

| Stage                  | Meaning                                                                                     | Minimum authoritative evidence                                                                            |
| ---------------------- | ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `PREPARED`             | Stable execution and durable dispatch intent exist.                                         | Execution/outbox transaction committed.                                                                   |
| `WAITING_DEPENDENCY`   | Dispatch intent exists but an enforced dependency is not ready.                             | Current scheduler-outbox dependency decision and retry time.                                              |
| `WAITING_DISPATCH`     | Message is eligible or retryable but Kafka publication is not durably acknowledged.         | Scheduler-outbox state, eligibility, lease, attempts, and availability time.                              |
| `WAITING_WORKER`       | Scheduler outbox publication is acknowledged and worker processing has not started.         | `publishedAt` and a covered attempt path that can distinguish missing start from missing instrumentation. |
| `PROCESSING`           | A worker has started the represented work.                                                  | Worker-originated processing-start evidence.                                                              |
| `WAITING_STATUS_APPLY` | Worker completed processing and published terminal status, but Platform has not applied it. | Independent terminal-publication evidence for the attempt and no applied terminal transition.             |
| `COMPLETED`            | Platform durably applied the terminal result.                                               | Platform terminal transition timestamp.                                                                   |
| `UNKNOWN`              | Available legacy or partial evidence cannot identify a truthful stage.                      | Explicit classification; never inferred as processing.                                                    |

Required timestamp semantics:

- `triggeredAt` remains request/schedule intent time;
- dispatch preparation supplies preparation evidence; worker processing uses `processingStartedAt`;
- **Legacy (planned for removal):** `startedAt` / `started_at` may represent preparation, receipt, or the start time in a worker result. It serves compatibility during the transition. Stage projections and baseline metrics use explicit evidence and return `UNKNOWN` where a required timestamp is missing;
- additive stage timestamps must identify preparation, dependency wait, outbox publication, worker receipt/start, worker terminal-status publication, and Platform status application as applicable;
- all timestamps remain UTC at rest and on the wire;
- old rows without evidence remain `UNKNOWN` or use an explicitly named legacy field; they are not silently backfilled from creation/update timestamps;
- stage evolution must preserve the existing PENDING/RUNNING/terminal compatibility policy until coordinated readers and writers are deployed.

### P13-I1 timing metadata design

The initial scope is daily/EOD. Sector Transition is checked for compatibility
with shared status handling. Telegram and intraday are deferred from this
slice. P13-I1.b adds optional UTC ISO 8601 timestamp strings to a structured
`metaJson.timing` object. Kafka carries only the worker-owned portion in its
existing legacy status and enrolled completion paths. PostgreSQL stores the
accepted worker timing and Platform timing in the existing execution JSONB.

| Path                                                        | Owner    | Meaning                                                                                                                       |
| ----------------------------------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `timing.worker.commandReceivedAt`                           | Worker   | Time the worker accepts the command for handling.                                                                             |
| `timing.worker.processingStartedAt`, `processingFinishedAt` | Worker   | Start and finish of handler processing.                                                                                       |
| `timing.platform.terminalStatusReceivedAt`                  | Platform | Time Platform receives the terminal event it subsequently accepts.                                                            |
| `timing.platform.terminalStatusAppliedAt`                   | Platform | Time Platform applies the terminal transition, persisted in the same transaction. Rollback discards the application evidence. |

Persist timing only for the matched execution and attempt. Merge recognized worker
fields as a JSON object. Discard worker-supplied Platform keys or invalid optional
timing while applying the existing business-status validation. Preserve accepted
evidence on duplicate or late events. A retry with a new attempt starts a separate
timeline. Absent or untrusted timestamps use missing evidence. Exclude invalid or
clock-skewed samples from durations.
When application waits for output readiness, carry receipt evidence from the
accepted event through the wait. Record application only on the committed
terminal transition.
Read existing `triggeredAt` and scheduler-outbox `publishedAt` from their
authoritative fields. Worker finish is separate from terminal status publication.
Report `UNKNOWN` for unsupported fine stages, including
`WAITING_STATUS_APPLY` until independent publication evidence exists.

#### Retire legacy execution startedAt

P13-I1.d targets removal of `startedAt` from active scheduler execution APIs
and current worker status payloads, and removal of
`job_execution_histories.started_at` through a forward Flyway migration.
Sequence the cutover as follows:

1. Ship additive timing. Inventory writers and readers across Platform, Analyzer,
   Ingestor, Console, shared status code, SQL diagnostics and external consumers.
   Include deferred job families before removing their shared contract or column.
2. Move active readers to the right evidence. Request age uses the request clock,
   the watchdog uses the outbox publication deadline, and processing duration uses
   explicit worker timestamps. Update execution history, graph elapsed time and
   Console request details. Keep historical processing `UNKNOWN` unless an
   authoritative event proves the timestamp for that attempt.
3. Switch active status producers and the legacy/enrolled completion validators
   in a compatible rollout. Test pending completion, mixed versions and replay.
   Accept retained payloads through a bounded compatibility decoder for as long as
   replay requires it. Historical migration files preserve the schema history.
4. After the final dependency and replay inventory, rehearse upgrade and recovery
   with representative historical rows, preserve the required rollback evidence,
   and obtain authorization for the column drop. Verify the post-cutover API,
   scheduler, watchdog, completion and operator views.

**P13-I1.a design checkpoint closed on 2026-12-06.** This closes the daily/EOD
inventory and design slice. The recorder `P13-I1a-daily-eod-20261206` passed 6/6
checks against current behavior, including Sector Transition status compatibility.
P13-I1.b is the next implementation slice. Its verification must exercise:

- old events without timing and new events through both status ingestion paths;
- JSON shape preservation and rejection of unauthorized Platform timing keys
  without losing a valid terminal result;
- matching execution/attempt identity, duplicate and out-of-order delivery;
- first accepted receipt across a READY wait, transaction rollback and replay;
- missing or skewed timing and the distinction between receipt, processing and
  terminal broker publication.

### P13-I1 timing evidence inventory

| Boundary                       | Current owner and evidence                                                                                                                                                                                                                                                       | Baseline treatment                                                                                                                                             |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Prepare and wait               | Platform commits the execution and scheduler outbox intent; dependency admission and retry decisions belong to Platform. Graph parents and legacy execution preparation can populate history `startedAt` before work runs.                                                       | Use transaction and outbox evidence for preparation and wait. Mark worker processing unknown for those history values.                                         |
| Dispatch                       | Platform's scheduler outbox records `publishedAt` after broker acknowledgement.                                                                                                                                                                                                  | Use this time for acknowledged dispatch. Require complete worker receipt instrumentation before deriving a waiting-worker state from missing receipt evidence. |
| Worker processing              | Analyzer and Ingestor stamp worker status. The shared Python receipt path emits `RUNNING` with `workerStarted`; terminal worker events have their own start and finish times.                                                                                                    | Inventory emitters by job type and bind samples to the execution and attempt. Worker finish, broker acknowledgement and Platform receipt are separate events.  |
| Status receipt and application | Platform's status consumer traces receipt and calls transactional `JobService.applyStatus`. History copies the worker's times; the trace does not establish a durable application timestamp. JobRun, completion listeners and watchdog paths share the status/terminal boundary. | Report receipt and application lag only where both ends have authoritative evidence. Classify unsupported historical cells as `UNKNOWN`.                       |

The December 6 inventory and scoped verification covered daily/EOD and the
Sector Transition status boundary. The six recorded checks passed, with 185
tests including five isolated PostgreSQL cases. This evidence covers current
behavior. Implementation and the representative baseline are later tasks.
Review shared status compatibility before widening to the notification
listeners/outbox (P8-I1/I2/I5) or intraday ingestion (P9-I1).

For the baseline, distinguish the [Ingestor Symbols and price consumer loops](../WRK-worker-throughput/design.md#december-6-ingestor-concurrency-baseline)
when attributing elapsed time or lag. Select a bounded daily/EOD observation window with normal
completion, dependency wait, and a retry. Record samples by job type and service,
the window, counts with and without evidence for each stage, lag/duration
percentiles, throughput, failures, and resource context. Keep identifiers in
correlation records and use bounded metrics labels. The Diagnostics execution
backlog count is a point-in-time PostgreSQL count; the baseline needs attempt-level
timing evidence before it can explain a stall or support capacity decisions.
Capture this baseline after the owner boundary is reconciled and the timestamps are
verifiable. P13-I1 remains pending.

## Job Operations Metrics

### Current outstanding work

The dashboard reports snapshot counts and oldest age for:

- dependency-waiting work;
- publishable scheduler-outbox backlog;
- claimed scheduler-outbox work;
- retryable work not yet eligible;
- published commands waiting for worker start;
- active worker processing;
- terminal statuses waiting for Platform application;
- completed, failed, suspected-stalled, and unknown work.

Counts are separated by job type and service. Topic, partition, and consumer group are included where authoritative Kafka evidence exists. Metrics must not use unbounded execution, symbol, message, or data-version labels.

### Daily throughput and duration

For a selected day or bounded date range, show:

- jobs/minute as the primary rate;
- jobs/hour;
- total jobs/day;
- prepared, published, processing-started, completed, successful, and failed absolute counts;
- processing-duration p50/p95/p99;
- end-to-end-duration p50/p95/p99;
- queue lag and status-application lag distributions where stage evidence exists;
- breakdown by day, job type, and service;
- sample count, measurement window, snapshot time, and evidence completeness.

Provider-bound ingestion must not be averaged into CPU/storage-bound analysis without a visible breakdown. Missing stage evidence must reduce the sample count rather than invent a zero duration.

### Scheduler-outbox publish backlog and ETA

The basic view uses existing scheduler-outbox evidence and does not require Plan 030. After P14-I5 delivers accepted JobRun metrics/read models, an optional graph-specific presentation may group or trace bounded backlog by run/step/topology. The UI must not construct topology or completion independently, infer READY from graph position, or delay basic Job Operations until I5.

Scheduler-outbox visibility reports separately:

- currently publishable `PENDING` messages;
- `WAITING_DEPENDENCY` messages;
- currently claimed messages;
- retryable messages and their next eligibility time;
- oldest age by category;
- recent successful publication rate in jobs/minute and jobs/hour;
- total messages published by day;
- estimated time and timestamp at which the current publishable backlog will drain.

The estimate is:

```text
publishableBacklog = PENDING messages eligible for dispatch at snapshot time
recentPublishRate = successfully PUBLISHED messages / minutes in the stated window
publishDrainDuration = publishableBacklog / recentPublishRate
publishDrainAt = snapshotTime + publishDrainDuration
```

The UI may show the estimate only when:

1. the rate window has a configured minimum sample count;
2. the rate is greater than zero;
3. the dispatcher made sufficiently recent progress;
4. dependency-waiting and future-retry messages are excluded from `publishableBacklog`;
5. the snapshot time, sample count, rate window, rate, duration, and `ESTIMATE` label are visible.

Otherwise return a typed state such as `INSUFFICIENT_SAMPLE`, `NO_RECENT_PROGRESS`, `BLOCKED_BY_DEPENDENCY`, or `UNKNOWN`. The estimate predicts only publication of the currently eligible scheduler-outbox snapshot. It does not predict worker completion and is not an SLA.

### Idle and stalled heuristics

| Classification      | Required meaning                                                                                                |
| ------------------- | --------------------------------------------------------------------------------------------------------------- |
| `IDLE`              | No queued, claimed, processing, or status-application work in the selected scope.                               |
| `BACKLOGGED`        | Outstanding work exists and authoritative progress is recent.                                                   |
| `SUSPECTED_STALLED` | Outstanding work exceeds configured age and no qualifying progress/heartbeat occurred in the configured window. |
| `UNKNOWN`           | Evidence is incomplete, incompatible, or too sparse for a safe classification.                                  |

Thresholds are configuration, not product truths. P13-I1 baseline evidence must validate conservative defaults. A suspected stall is a warning only and cannot rewrite status, commit an offset, replay a message, or change concurrency.

## EOD Data Health Scan Contract

P13-I3 adds an explicit operator-started, bounded, read-only scan of actual EOD Parquet through trusted logical dataset resolution. It does not treat the global metadata document as row-level proof.

### Checks

For the requested supported scope, inspect:

- expected trading dates per symbol using approved trading-calendar and symbol-lifecycle evidence;
- duplicate rows and conflicting rows for the same logical key;
- required fields and nullability;
- date, symbol, and exchange identity consistency;
- OHLCV validity, including finite/non-negative values where applicable and coherent high/low/open/close relationships;
- Parquet readability/corruption;
- physical schema versus the supported canonical schema;
- exact file set inspected and scan truncation/bounds.

### Missing-date classifications

| Classification           | Meaning                                                                      |
| ------------------------ | ---------------------------------------------------------------------------- |
| `HOLIDAY`                | An approved exchange calendar proves the date is not a trading session.      |
| `PRE_LISTING`            | Approved symbol-lifecycle evidence proves the date precedes listing.         |
| `SUSPENSION_OR_NO_TRADE` | Approved evidence proves suspension or another supported no-trade condition. |
| `SUSPECTED_MISSING`      | A trading row is expected but absent and no approved exception explains it.  |
| `UNKNOWN`                | Evidence is insufficient to decide safely.                                   |

Absence alone must never be classified as pre-listing or suspension. The canonical sources for exchange calendars and listing/suspension evidence remain an unresolved owner decision and are a stop condition for those classifications. Until resolved, the scanner uses only `SUSPECTED_MISSING` or `UNKNOWN` where appropriate.

### Result provenance

Every result includes:

- dataset name;
- normalized logical partition;
- exact `dataVersion` read;
- inspected logical file/object identities without exposing unrestricted physical paths to the browser;
- requested scope and applied bounds;
- checks and check versions;
- scan start/completion time;
- scanner version;
- finding counts and typed findings;
- truncation, cancellation, timeout, and failure state.

### UI states

| State           | Meaning                                                                                            |
| --------------- | -------------------------------------------------------------------------------------------------- |
| `NEVER_SCANNED` | No completed scan exists for the exact requested identity/scope.                                   |
| `NO_ISSUE`      | The latest completed scan found no issue within its declared checks and bounds.                    |
| `ISSUES_FOUND`  | The latest completed scan produced one or more warnings/errors.                                    |
| `STALE`         | A prior result exists but its age, dataset version, or requested scope no longer satisfies policy. |

`NO_ISSUE` is not a universal guarantee beyond the displayed checks, files, bounds, and version.

## Data Health In-Memory Cache

Owner decision (2026-10-07): Query Service owns an ephemeral, process-local cache of scan runs and results. No PostgreSQL table, SQLite scan store, Redis, disk persistence, or durable scan history is required.

- Cache key: normalized dataset, partition, exact dataVersion, requested date/symbol scope, applied bounds, check/rule versions, scanner version, and calendar/lifecycle evidence version (or explicit unknown marker). Authorize every request; include authorization scope where findings differ by access.
- Cache bounded findings and provenance summaries, not complete Parquet frames. Configure TTL, maximum entries, maximum total bytes, findings per result, and concurrent scans.
- Exact-key unexpired completed results may be reused. Explicit refresh rescans; ordinary duplicate requests share one in-flight scan. Cancellation/timeout must release admission and in-flight keys safely.
- A retained result with changed identity, rules, evidence, scope, or freshness is STALE and cannot prove the current dataset healthy. TTL eviction or restart yields NEVER_SCANNED in the current cache, not a claim that no historical scan occurred.
- Failed, cancelled, timed-out, and truncated scans expose typed incomplete states and cannot become NO_ISSUE. NO_ISSUE requires a completed, non-truncated scan of the declared scope.
- Restart clears completed and in-flight state. Unknown/expired scan IDs return a typed unavailable result and offer a new manual scan; no phantom run is resumed.
- Initial deployment uses one Query Service process for scans. Cache and in-flight deduplication are not shared across processes or replicas. Multi-process/multi-instance continuity is deferred.
- Resolve the current exact logical identity before lookup. Pin or verify inspected object versions/checksums; changes during a scan invalidate results rather than caching under obsolete provenance.
- Return cache hit/miss, scannedAt, expiresAt, scope, dataVersion, rule/evidence versions, and completeness. Existing authentication and operational logs apply; memory caching is not a durable audit ledger.

Calendar/listing/suspension evidence remains unresolved. Until approved, disable unsupported exception classifications; use SUSPECTED_MISSING only for evidence-supported expected dates, otherwise UNKNOWN. Duplicate, schema, readability, and OHLCV checks do not require a full calendar integration.

The registry retains requires_owner_decision=true for full calendar/lifecycle classification. A separately approved narrowed scope can proceed without unsupported classifications. Missing calendar decisions do not block Job Operations or the dashboard shell.

## Dashboard Order and Filters

The fixed code-owned order is:

1. **Job Operations** — pipeline stage, lag, throughput, duration, backlog, publish ETA, and warning state;
2. **Data Health** — manual EOD scans, classifications, findings, and provenance;
3. **Market Review** — a deliberately small reuse of supported freshness, breadth, movers, and signal widgets.

Filters are allowlisted and bounded. Applicable filters include day/date range, job type, service, topic/consumer group, stage, status, exchange, symbol, and EOD trading date. Each panel declares which filters it honors; the browser does not construct arbitrary SQL.

Dataset Explorer remains a secondary diagnostic tool. Raw SQL is de-emphasized from primary navigation and remains deferred functionality; Phase 13 neither deletes it nor expands Saved Queries, export, personalization, or arbitrary analytical workflows.

## Dataset Outputs

No analytical dataset output.

The Data Health result is operational evidence, not a market/analytical dataset and not a replacement for EOD Parquet.

## Metadata Outputs

No dataset metadata output.

Data Health scans do not write `_metadata/metadata.json`, immutable version manifests, or `READY.json`, and do not alter readiness or lineage.

## Algorithm Feature Outputs

No direct algorithm feature output.

## Algorithms Unlocked

No new trading algorithm is unlocked. Phase 13 improves human confidence in existing daily/EOD pipeline operation and input quality.

## Contract Impact

| Contract area                        | Decision                                                                                                                                                                                                                                                                                                                 |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Kafka or service-to-service protobuf | P13-I1.b adds optional worker timing under `metaJson.timing.worker` in the existing status JSON and enrolled completion. Cover Python publishers, Java readers, fixtures, Kafka docs and mixed-version tests. The design uses existing topics and protobuf schemas.                                                      |
| Object-storage JSON manifests        | Unchanged. Scans consume exact logical identity/version and never mutate metadata or READY.                                                                                                                                                                                                                              |
| Storage paths or dataset ownership   | Unchanged. Ingestor remains EOD producer; Query Service resolves trusted logical reads. No new browser-visible physical path.                                                                                                                                                                                            |
| Public Java or Python APIs           | Additive Platform operational stage/aggregate API and bounded Query Service scan execution API are expected. Query Service owns bounded process-local scan caching; no durable result store is introduced.                                                                                                               |
| Configuration or environment         | Add bounded metric windows, minimum ETA samples, idle/stall thresholds, scan row/byte/file/time limits, and cache TTL/entry/byte bounds and scan concurrency settings. Defaults fail conservatively.                                                                                                                     |
| PostgreSQL/persistence               | Initial timing uses existing execution JSONB with a Platform-owned branch. P13-I1.d plans a forward migration to drop the legacy execution column after cutover and recovery verification. Later aggregate query measurements determine indexing and projection needs. Data Health results stay in Query Service memory. |

## Service Impact Matrix

| Surface          | Impact                                                                                                                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Platform         | P13-I1/P13-I2 stage evidence, scheduler-outbox metrics, aggregate API, compatibility, migrations, and tests. It does not own scan-result persistence; existing operator access controls remain in scope.           |
| Analyzer         | Emit authoritative worker receive/start/status-publication evidence for affected jobs; no concurrency, calculation, dataset, or writer change.                                                                     |
| Ingestor         | Emit equivalent authoritative timing evidence; retain sole EOD production and validation ownership; no provider concurrency or repair path.                                                                        |
| Query Service    | Execute bounded read-only EOD scans using logical resolution and DuckDB; expose typed findings/provenance; own bounded in-memory result/in-flight caching. Reuse existing fixed dashboard reads for Market Review. |
| Omni Console     | Make Job Operations the landing section, add operations and health states/filters/provenance, keep a small Market Review, and de-emphasize Raw SQL.                                                                |
| `libs/py-common` | Add reusable timing/status helpers only if cross-worker behavior is genuinely shared; preserve storage and READY-last abstractions.                                                                                |
| `libs/contracts` | Change only if P13-I1 selects a language-neutral transport contract. Never hand-edit generated output.                                                                                                             |
| PostgreSQL       | Expected additive Platform operational-stage storage/indexes. No Data Health storage or migration. No analytical cache.                                                                                            |
| Configuration    | Add bounded windows, thresholds, and scan limits with documented defaults and deployment impact.                                                                                                                   |
| Tests            | Platform migration/API/aggregation/ETA tests; worker timing compatibility tests; Query Service scan tests; Console state/filter/accessibility tests; cross-service impact-to-test matrix.                          |
| Operations       | Cardinality-safe metrics, cache sizing/TTL and restart behavior, threshold tuning from baseline, and explicit no-SLA estimate wording.                                                                             |

## Implementation Increments

Canonical statuses and dependencies remain in the increment registry.

### P13-I1 — Truthful execution stage model and baseline instrumentation

**Dependencies:** P14-I4, P7-I3.

**Blocks:** P13-I2 and P12-I1.

Outcome:

- first ship worker processing-start/terminal timestamps, Platform receipt/application timestamps, and truthful unknown handling;
- split tasks into instrumentation, lifecycle/API migration, and representative measurement; reuse existing outbox timestamps;
- add finer stages only when their evidence transport is proven: WAITING_STATUS_APPLY requires independently observable worker terminal-publication evidence, not merely absence of a Platform terminal row;
- project truthful worker stages using explicit timing evidence and retire legacy `startedAt` through the coordinated cutover;
- preserve explicit compatibility for historical/partial rows as `UNKNOWN`;
- measure stage counts, lags, rates, durations, and evidence completeness by job type/service;
- capture a representative baseline before concurrency, bulk status application, or writer decisions.

P13-I1 does not implement worker concurrency, bulk Platform status application, independent writer behavior, replay, or ad hoc status repair.

### P13-I2 — Job Operations dashboard and stall heuristics

**Dependencies:** P13-I1, which depends on P14-I4/P7-I3. Basic operations do not wait for I5; graph-specific JobRun presentation consumes the I5 handoff.
**Blocks:** P13-I4.

Outcome:

- expose current outstanding counts and oldest age by truthful stage;
- provide jobs/minute, jobs/hour, total jobs/day, absolute outcomes, and p50/p95/p99 durations by day/job type/service;
- show scheduler-outbox publishable, dependency-waiting, claimed, and retryable backlog separately;
- calculate guarded publish-drain duration/timestamp for only the eligible snapshot;
- classify idle, progressing backlog, suspected stall, and unknown without automatic remediation;
- keep graph-specific JobRun grouping/tracing as a separable presentation task consuming P14-I5, without delaying basic operations after the P14-I4/P13-I1 prerequisites.

### P13-I3 — Manual EOD Parquet Data Health scan

**Dependencies:** P3-I4, P7-I2.  
**Blocks:** None; Data Health activation is independent of the dashboard shell.

Outcome:

- run operator-started bounded scans of actual EOD Parquet;
- detect expected-date gaps, duplicate/conflicting rows, required-field and OHLCV violations, corruption, and schema mismatch;
- present exact dataset/partition/version/file/check/time provenance and four UI states;
- remain warning-only and read-only.

Query Service memory caching is approved. Full calendar/listing/suspension classification remains an owner decision, or scope must explicitly narrow to evidence-supported suspected/unknown findings. This does not block P13-I2/P13-I4.

### P13-I4 — Operator-first fixed dashboard shell

**Dependencies:** P13-I2. Data Health activation follows P13-I3 separately.

Outcome:

- make Job Operations the default landing section without waiting for P13-I3;
- render Data Health as unavailable until its API is implemented; unavailable is distinct from NEVER_SCANNED;
- order sections Job Operations, Data Health, then small Market Review;
- apply code-owned bounded filters and provenance presentation;
- keep Dataset Explorer secondary and Raw SQL de-emphasized/deferred;
- reuse existing widgets and Query Service contracts rather than introducing user-owned SQL or remote widget definitions.

## Plan 030 JobRun handoff revision — 2026-10-15

Plan 030 P14-I2 only freezes static graph/ancestor-path contracts. P14-I3 introduces durable target-driven JobRun path creation with existing FIFO outbox; P14-I4 integrates JobRun-aware outbox admission; P14-I5 delivers SQL/metrics baselines and bounded read projections for graph-specific Job Operations. **Basic** stage/throughput/Data Health/shell work in this plan does not wait for I5. The **graph-specific** visualization consumes I5 evidence; run scope may be per-symbol while metrics labels remain bounded, never infers actual worker RUNNING from preparation-time child RUNNING, and never treats outbox PUBLISHED as finished processing.

I5 now provides a [v1 observation dictionary](../../../database/diagnostics/p14/v1/metrics.md)
and [source-bound local measurements](../../../database/diagnostics/p14/v1/benchmark-results.md).
These define limits/UNKNOWN semantics and synthetic workload observations only;
I5 supplies the [bounded operator read contract](../../../database/diagnostics/p14/v1/read-model.md)
and [PostgreSQL expectation fixtures](../../../database/diagnostics/p14/v1/read-model-fixtures.json),
including path identity, run/step progress, backlog, unknown reasons and capture
freshness. Its acceptance evidence remains owned by Plan 030 and the canonical
increment registry. Plan 029 must gate version/completeness/freshness, preserve
null worker/throughput/READY evidence, and add authorization if an API is later
approved. This handoff implements no Plan 029 presentation. No UI/API, actual
worker processing timestamp, ETA/SLA or dataset READY is inferred from these artifacts.

## Relationship to Plan 030

- P13-I1 truthful stage evidence and baseline instrumentation depend on completed P14-I4 and P7-I3, as recorded in the canonical registry.
- P13-I2 basic counts, rates, durations, publishable backlog, ETA, and warning states depend only on P13-I1 and existing scheduler-outbox evidence.
- A JobRun-specific P13-I2 presentation slice consumes P14-I5's accepted snapshot/metric semantics and consumes one Platform-owned read projection; it must not recreate graph rules in Console.
- P13-I3 Data Health is independent of P14.
- P13-I4 shell/navigation follows P13-I2 and therefore inherits the P13-I1/P14-I4 prerequisite; it renders graph views as unavailable until I5 handoff is complete.
- Basic Job Operations does not wait for I5. This does not waive its existing P14-I4 prerequisite. P13-I3 Data Health retains its separate P3-I4/P7-I2 dependencies.

## Technical Debt Kept Separate

Phase 13 excludes:

- bounded worker concurrency and manual Kafka offset ownership;
- Platform bulk status consumption/parent aggregation;
- the independent dataset-writer service and writer batching;
- scheduled/automatic Data Health scans;
- repair, backfill, READY mutation, automatic replay, or automatic remediation;
- new provider fallback/rotation or provider-limit bypass;
- arbitrary Raw SQL expansion, Saved Queries, exports, persisted layouts, personalization, or plugin loading;
- broad Market Dashboard growth, expensive hidden precomputation, and research/advice surfaces;
- a new alerting platform, multi-instance workers/writers, distributed locks, or HA promotion;
- independently persisted scheduler topology, provider-aware dispatch policy, advanced planner fairness, or Console-owned graph reconstruction.

Those items remain owned by Phase 12 or existing technical-debt records and require their own dependencies and approval.

## Repository Guidance Updates

At implementation, review and update as applicable:

- `AGENTS.md`, `CLAUDE.md`, and `.roo/rules/` only if architecture, workflow, contract, or coding guidance changes;
- `docs/README.md` and `docs/INDEX.md`;
- `docs/ROADMAP.md` and `docs/plans/registry.md`;
- `docs/architecture/001-system-overview.md`;
- `docs/architecture/flows/001-job-execution.md`;
- `docs/contracts/001-kafka-contracts.md` only if transport semantics change;
- `docs/contracts/002-data-lake.md` only if scan/read semantics need canonical clarification;
- `docs/contracts/003-database.md` to state that Data Health adds no persistence;
- Platform, Analyzer, Ingestor, Query Service, and Console READMEs for changed runtime/API ownership;
- Plans 008, 009, and 027 plus technical debt 004 and 009 to remove competing scope claims.

This planning-only consolidation changes no runtime architecture or coding rule, so no immediate `AGENTS.md`, `CLAUDE.md`, or `.roo/rules/` edit is required.

## Verification

No build, test, lint, format, coverage, load, deployment, or runtime command was run for this planning change.

Before implementation, inspect declared project targets and apply the [repository verification policy](../../../AGENTS.md#verification-approval-gate). Implementation verification must include:

- code-review-graph impact analysis before contract/API/persistence changes and change detection after edits;
- explicit reconciliation of Platform, Analyzer, Ingestor, Query Service, Console, shared contracts/libraries, persistence, configuration, tests, and operations;
- an impact-to-test matrix for every changed or directly impacted production path and acceptance criterion;
- attributable line and branch coverage for critical components, defaulting to at least 80% each unless an instrumentation limitation remains explicit;
- migration and compatibility coverage for legacy execution rows and mixed-version producer/consumer rollout;
- stage transition success, wait, retry, duplicate, regression, failure, restart, and out-of-order timing coverage;
- daily grouping, timezone, sparse sample, rate-zero, changing-backlog, ETA exclusion, and percentile tests;
- scan success, no-row, duplicate/conflict, missing fields, OHLCV boundaries, corruption, schema mismatch, timeout, cancellation, changed data version, stale result, and provenance tests;
- UI coverage for every stage, estimate state, health state, filter, loading/empty/error path, accessibility, and partial-source failure;
- contract tests on both sides of any changed Kafka/HTTP boundary;
- focused Nx checks before broader checks, with all unrun or inconclusive checks left unresolved.

## Acceptance Criteria

### P13-I1

- [ ] Dispatch preparation no longer represents unstarted worker work as active processing.
- [ ] Daily/EOD timing survives both status ingestion paths as structured JSON, enforces field ownership, and preserves accepted evidence on replay.
- [ ] Legacy execution `startedAt` retirement is verified across active APIs, writers, SQL readers and retained Kafka replay. The forward column drop has upgrade and recovery evidence.
- [ ] Legacy/partial evidence is visibly `UNKNOWN`, not inferred.
- [ ] A representative baseline reports absolute counts, stage lag, processing and end-to-end durations, rates, failures, resource context, sample size, and observation window by job type/service.
- [ ] P12-I1 cannot proceed without completed P13-I1 baseline evidence.

### P13-I2

- [ ] Operator can select a day or bounded date range and see jobs/minute, jobs/hour, total jobs/day, absolute outcomes, and duration percentiles by job type/service.
- [ ] Operator can see how many jobs remain in every truthful stage and the oldest age in each stage.
- [ ] Scheduler-outbox publication backlog is separate from worker-processing and status-application backlog.
- [ ] Publish ETA excludes dependency-waiting and not-yet-eligible retry rows.
- [ ] Rate zero, sparse evidence, stale progress, and changing snapshots produce typed honest states rather than division-by-zero or fabricated ETA.
- [ ] Every estimate exposes snapshot time, rate window, sample count, rate, estimated duration/time, and non-SLA wording.
- [ ] Idle/stall classification is configurable, evidence-based, cardinality-safe, and warning-only.
- [ ] Basic Job Operations ships after P14-I4/P13-I1 without waiting for I5; graph-specific JobRun grouping/tracing consumes the accepted I5 read-model handoff and remains unavailable beforehand rather than inferred in Console.

### P13-I3

- [ ] Manual scan reads the exact logical EOD partition and `dataVersion` it reports.
- [ ] Checks cover expected-date evidence, duplicates/conflicts, required fields, OHLCV validity, corruption, and schema mismatch within explicit bounds.
- [ ] Holiday, pre-listing, and suspension/no-trade are used only with approved evidence; otherwise the result is suspected missing or unknown.
- [ ] Results expose exact scope, files, checks, versions, times, bounds, and truncation/failure state.
- [ ] UI distinguishes never scanned, no issue, issues found, and stale without overstating `NO_ISSUE`.
- [ ] No scan action repairs data, triggers backfill, rewrites Parquet, or changes metadata/READY.
- [ ] Query Service cache covers TTL, entry/byte/finding bounds, exact-key reuse, authorization, in-flight deduplication, refresh, eviction, and restart.
- [ ] Cache loss is visible and never implies durable history, successful scanning, or shared replica state.
- [ ] Calendar/lifecycle evidence is approved before exception classifications are enabled, or scope explicitly narrows to suspected/unknown.

### P13-I4

- [ ] Omni Console opens in the fixed order Job Operations, Data Health, then Market Review without waiting for P13-I3; unavailable panels are explicit.
- [ ] Filters are allowlisted, bounded, and declare their applied scope.
- [ ] Market Review reuses supported existing widgets/contracts and remains smaller than the two trust surfaces.
- [ ] Dataset Explorer remains available as a secondary diagnostic tool.
- [ ] Raw SQL is de-emphasized and not expanded, silently removed, or used to bypass fixed contracts.
- [ ] Partial failures do not hide healthy sibling panels, and all states remain accessible and truthful.

### Documentation and completion

- [ ] Canonical roadmap, supporting plans, technical debt, architecture, flow, data, service, and repository guidance are synchronized or have explicit no-update reasons.
- [ ] Contract impact and rollout are documented before any cross-service field changes.
- [ ] Required approved checks, impact reconciliation, attributable coverage, and applicable runtime evidence are recorded before any increment is marked completed.

## Owner Decisions and Stop Conditions

Resolved:

- all three priorities are approved active roadmap scope;
- Phase 13 uses four small increments;
- P13-I1 is a prerequisite for P12-I1;
- jobs/minute is the primary throughput unit, with jobs/hour and jobs/day also shown;
- throughput is separated by job type and service;
- scheduler-outbox publish-drain ETA is required and applies only to the current eligible backlog snapshot;
- dashboard order is Job Operations, Data Health, then a small Market Review;
- Raw SQL is de-emphasized/deferred;
- Query Service owns bounded in-memory Data Health caching, with no durable scan store;
- the active Milestone 1 order prioritizes P14-I1/P14-I2/P14-I4; superseded P4-I3 evidence is retained in TD-014 and final dispatcher safety is proved by P14-I4; P13 follows P14-I4 while calendar decisions do not block the shell.

Unresolved and blocking the applicable implementation decision:

1. canonical exchange calendar, listing-date, and suspension/no-trade evidence for full classifications;
2. initial stall, freshness, ETA sample, and recent-progress thresholds after P13-I1 baseline measurement;
3. evidence transport for independently observable terminal publication, if needed to expose `WAITING_STATUS_APPLY`.

Stop rather than guessing when any unresolved decision would change service ownership, persistence, compatibility, or classification truthfulness.

## Field/DTO Inventory and Bounded Delivery — 2026-10-07

Design inventory, not a claim that fields are missing from source or already implemented. [Cross-plan register](../../references/002-planned-field-dto-impact.md) defines ADD/REUSE/SEMANTIC/DERIVED/UNRESOLVED and LOW/MEDIUM/HIGH impact. Exact names/types/nullability/defaults/transport must be reconciled with source before code or migration. Existing statuses, dependencies and owner gates remain unchanged.

The detailed [Phase 13 register and small delivery slices](../../references/002-planned-field-dto-impact.md#phase-13-fielddto-register) distinguish reused IDs/outbox fields, additive timing evidence, candidate read/scan DTOs, and the migration of legacy startedAt readers.

| Boundary                                   | Candidate fields / DTO                                                                                        | Impact and behavior                                                                                                                                                         |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P13-I1 timing                              | Structured `metaJson.timing.worker` and Platform-owned `metaJson.timing.platform`                             | HIGH cross-service and persistence. See the [timing metadata design](#p13-i1-timing-metadata-design).                                                                       |
| Existing timestamps                        | `triggeredAt`, outbox `publishedAt`, and legacy compatibility `startedAt`                                     | [P13-I1.d](#retire-legacy-execution-startedat) removes the legacy execution field after compatibility gates.                                                                |
| ExecutionStageView / JobOperationsSnapshot | stage, timestamps/durations, counts/ages/rates/percentiles, scope, samples/window/snapshot/evidence           | MEDIUM read projections; these candidate DTO names do not imply new persisted status enums.                                                                                 |
| PublishDrainEstimate                       | publishableBacklog/recentPublishRate/publishDrainDuration/publishDrainAt plus sampling/state                  | MEDIUM derived estimate; publication only, not processing-completion ETA.                                                                                                   |
| Idle observation proposal                  | classification, idleObservedSince/idleObservedDuration, observationStartedAt, completeness                    | MEDIUM, UNRESOLVED; first qualifying continuously observed empty snapshot, not exact idleSince. Polling can miss intervening activity; unknown/restart breaks the interval. |
| DataHealthScanRequest/Result               | Scope/checks/bounds/refresh; exact provenance/findings/state/completeness; scannedAt/expiresAt/cache hit/miss | MEDIUM candidate API; memory only, authorize every request; no new Data Health table or repair action.                                                                      |
| Dashboard shell                            | Existing read DTOs plus unavailable/UNKNOWN/stale presentation                                                | LOW presentation change; preserve scanner owner gate.                                                                                                                       |

Task boundaries: P13-I1.a contract inventory → .b additive worker/Platform timing → .c stage read projection → .d legacy execution timestamp retirement → .e baseline; P13-I2.a aggregate API → .b ETA → .c warning/idle observation contract → .d optional graph presentation after P14-I5; P13-I3.a scan contract → .b check families → .c memory cache/lifecycle → .d evidence-gated missing dates; P13-I4.a navigation/unavailable shell → .b binding accepted DTOs.

These task suffixes are review units under existing IDs, not new scheduled increments. Keep canonical dependencies and all original acceptance criteria. A shared producer/consumer compatibility slice is coherent; it must not be split into unsafe independent deployments.

### Idle duration contract gap

The original IDLE state does not define duration. This review proposes observed duration only: require a complete, fresh selected-scope snapshot with no queued/claimed/processing/status-application work; start at the first qualifying observation; end/invalidate on observed work or loss of evidence. A continuous polling interval is a lower-bound observation, not proof of uninterrupted historical idle. Do not derive it from lastJobCompletedAt or zero Kafka lag. Exact idleSince needs authoritative transition history and a separately frozen persistence/restart policy. Until the contract is approved, display duration as unavailable; do not invent a default.
