# Indicator and Signal Flow

[Plan 032](../../plans/IND-indicators/README.md) records the
Indicators increments for replay parity, backfill efficiency and query
caching. [TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale)
holds the deferred multi-replica work.

December 11 draft: [Plan 031](../../plans/MSI-market-structure/README.md) proposes structure-first entry research,
with optional wave context. Earlier wave-first descriptions are historical proposal
context, not the amended order. No scheduling or runtime change; owner review pending.

## I10 output publication

Enrolled Indicator, Signal and Outcome workers validate write scope before
replacing Parquet and check read-back. Newly declared work sends one completion
with terminal status and output evidence. Older commands retain the two-stream
protocol. Platform commits eligible PostgreSQL READY last. Inputs retain exact
approved work, attempt, version and business date. Signal row proofs distinguish
non-null model versions and legacy NULL coordinates.

Outcome registration includes changed origin rows T. Approved OUTPUT_UNCHANGED
grants no new pointer. Historical unknown provenance cannot establish an enrolled
work identity. See the [end-to-end flow](007-p14-end-to-end.md) and
[completion contract](../../references/018-i10-worker-completion.md).

Historical local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
This November 1 checkpoint predates the [P14-I10 session-scope completion](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).

Atomic indicator execution (2026-10-30) requires the matching EOD approval in
command metadata. Metadata and the fingerprint of the exact bytes decoded must
match before calculation/output. Changed inputs produce ERROR with no new output;
retry/replay retain the original approval and never relabel newer input as approved.

Historical P14 source delivery (2026-10-30): **I8/I9 verification_pending**.
I9.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and I8 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../plans/DAG-dispatch-and-listings/design.md#i9-full-source-delivery-and-review-handoff--2026-10-30).

Analyzer owns technical-indicator calculation, signal calculation, signal evaluation, and signal notification production.

## Flow

```mermaid
flowchart TD
  EOD["EOD Parquet<br/>eod/{exchange}/{code}.parquet"]
  IndicatorJob["topic-sync-indicators"]
  Indicators["Indicators<br/>indicators/{source}/{timeframe}/{exchange}/{code}.parquet"]
  SignalJob["topic-sync-signals"]
  Intraday["Intraday confirmation requires a supported PostgreSQL proof"]
  Signals["Signal History<br/>signals/{strategy}/{timeframe}/{exchange}.parquet"]
  EvalJob["topic-evaluate-signals"]
  Evaluation["Evaluation<br/>forward outcome metrics"]
  NotifyTopic["topic-signal-notifications"]
  Status["topic-sync-job-status"]
  Platform["Platform"]

  Platform --> IndicatorJob
  IndicatorJob --> EOD
  EOD --> Indicators
  Indicators --> Status
  Platform --> SignalJob
  SignalJob --> EOD
  SignalJob --> Indicators
  Indicators --> Signals
  EOD --> Signals
  Intraday -.-> Signals
  Signals --> Status
  Signals --> NotifyTopic
  Platform --> EvalJob
  EvalJob --> Signals
  EvalJob --> EOD
  Signals --> Evaluation
  Evaluation --> Status
  NotifyTopic --> Platform
  Status --> Platform
```

## Compact Flow

```text
EOD
 → Indicators
 → Signals
 → Signal History
 → Evaluation
 → Notification
```

## Topics

| Topic                                                                                             | Direction           | Purpose                                                             |
| ------------------------------------------------------------------------------------------------- | ------------------- | ------------------------------------------------------------------- |
| [`topic-sync-indicators`](../../contracts/001-kafka-contracts.md#topic-sync-indicators)           | Platform → Analyzer | Compute indicator Parquet from EOD input.                           |
| [`topic-sync-signals`](../../contracts/001-kafka-contracts.md#topic-sync-signals)                 | Platform → Analyzer | Compute signal history/current transition metadata.                 |
| [`topic-evaluate-signals`](../../contracts/001-kafka-contracts.md#topic-evaluate-signals)         | Platform → Analyzer | Evaluate prior signal outcomes after forward windows are available. |
| [`topic-signal-notifications`](../../contracts/001-kafka-contracts.md#topic-signal-notifications) | Analyzer → Platform | Publish signal transition notifications.                            |
| [`topic-sync-job-status`](../../contracts/001-kafka-contracts.md#topic-sync-job-status)           | Analyzer → Platform | Report job execution status.                                        |

## Datasets

| Dataset                                                               | Producer                | Consumer                                    | Path                                                                                                         |
| --------------------------------------------------------------------- | ----------------------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| [`eod`](../../contracts/002-data-lake.md#eod)                         | Ingestor                | Analyzer indicator/signal/evaluation jobs   | `eod/{exchange}/{code}.parquet`                                                                              |
| [`indicators`](../../contracts/002-data-lake.md#indicators)           | Analyzer indicator jobs | Analyzer signal jobs                        | `indicators/{source}/{timeframe}/{exchange}/{code}.parquet`                                                  |
| [`intraday-trades`](../../contracts/002-data-lake.md#intraday-trades) | Ingestor                | Analyzer confirmed-signal V2                | `intraday/trades/provider={provider}/exchange={exchange}/trading_date={date}/symbol={symbol}/trades.parquet` |
| [`signals`](../../contracts/002-data-lake.md#signals)                 | Analyzer signal jobs    | Analyzer evaluation jobs, notification path | `signals/{strategy}/{timeframe}/{exchange}.parquet`                                                          |

## Responsibilities

| Component | Does                                                                                                                                | Does not do                                                |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Platform  | Schedules jobs, publishes analytical job requests, consumes status/notification events.                                             | Does not compute technical indicators or signal decisions. |
| Analyzer  | Reads EOD/indicator Parquet, computes indicators/signals/evaluations, writes Parquet outputs, publishes status/notification events. | Does not own stock ingestion or Platform database state.   |

EOD and Indicator joins use the shared `date32` business-date contract. Signal
history retains the semantic key `signal_date` with the same physical type;
`generated_at`, `last_recalculated_at`, and `actual_updated_at` are UTC
microsecond event timestamps. Legacy files are normalized at the shared Parquet
read boundary before joins or outcome evaluation.
| Ingestor | Produces EOD input dataset. | Does not compute analytical outputs. |

## Dependency Enforcement

Platform seeds Indicator and Signal dependency metadata in [`JobDefinitionConfig.java`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/constants/JobDefinitionConfig.java). The scheduler loads `_metadata/metadata.json` and resolves exact logical dataset partitions. Because a signal job expands its configured universe into symbol-level children, the signal producer checks this identity before creating each child:

```text
indicators { source=ad_close, timeframe, exchange, code }
```

A symbol is dispatched only when the partition exists and is valid in the global
document. A missing or unreadable partition defers that symbol without creating a
child execution; other available symbols continue normally.

For each dispatched Indicator job, Analyzer resolves exact EOD metadata for
`exchange` and `code`, reads Parquet from its trusted internal path, and persists
that EOD `dataVersion` in the indicator Parquet `eod_data_version` column. A missing
or invalid EOD partition fails the child before output is written. Signal Parquet
persists both `eod_data_version` and `indicators_data_version`; the later
`SYNC_METADATA` operation reconstructs exact lineage from those authoritative
columns and is the only metadata writer.

```mermaid
flowchart TD
  EOD[(eod)] --> SyncIndicators["SYNC_INDICATORS"]
  SyncIndicators --> Indicators[(indicators)]
  EOD --> SyncSignals["SYNC_SIGNALS"]
  Indicators --> SyncSignals
  Intraday[(intraday-trades)] --> SyncSignals
  SyncSignals --> Signals[(signals)]
  EOD --> EvaluateSignals["EVALUATE_SIGNALS"]
  Signals --> EvaluateSignals
  EvaluateSignals --> SignalEvaluations[(signal-evaluations)]
```

## Signal Lifecycle

[Plan 031](../../plans/MSI-market-structure/README.md#december-11-proposed-amendment-structure-first-entry-research)
proposes offline short-term rebound setups using point-in-time structure,
with Market Wave as optional context. It freezes levels at EOD confirmation
and evaluates first touch in the next X trading sessions. The
[ownership map](../../plans/MSI-market-structure/design.md#existing-plan-coverage-and-remaining-work)
points Indicator replay and Query caching to Plan 032. Existing Signal
History keeps its fixed-horizon return semantics and publishing lifecycle.
The [offline early-alert follow-up](../../plans/MSI-market-structure/design.md#december-18-early-alerts-and-indicator-context)
uses MA and point-in-time Ichimoku values as context for support and resistance
proximity alerts. Plan 031 owns the alert and replay research.

```mermaid
stateDiagram-v2
  [*] --> NoDecision
  NoDecision --> Bullish: strategy conditions met
  NoDecision --> Bearish: bearish conditions met
  NoDecision --> Neutral: neutral conditions met
  Bullish --> Bullish: no transition
  Bullish --> Neutral: trend weakens
  Bullish --> Bearish: reversal
  Bearish --> Neutral: bearish trend weakens
  Bearish --> Bullish: reversal
  Neutral --> Bullish: bullish transition
  Neutral --> Bearish: bearish transition
```

## Contract Notes

- `ICHIMOKU_V1` scores current values only: price versus cloud (+/-2), Tenkan versus Kijun (+/-1), and Span A versus Span B (+/-1). Scores at least +3 are bullish, at most -3 bearish, and intermediate scores neutral.
- Chikou is chart-shifted output and is explicitly excluded from `ICHIMOKU_V1` signal generation.
- Signal jobs persist upstream EOD and indicator versions per row. Platform records accepted output evidence, and `SYNC_METADATA` validates registered outputs against exact Parquet bytes.
- Indicator jobs identify symbol, source, timeframe, requested indicators, and execution identity, and persist the exact EOD version used.
- Signal jobs should identify symbol, timeframe, strategy, and job execution identity.
- Enrolled Signal dispatch requires approved exact-work Indicator proofs for the requested scope, attempt and version.
- Analyzer treats a missing indicator object after dispatch as a metadata/data race safeguard: it returns a non-persisted `NO_DECISION` transition with reason `MISSING_INDICATOR_OBJECT` instead of failing the child job.
- `CONFIRMED_TREND_EQUALS_V2_INTRADAY` computes the two-component daily candidate. In PostgreSQL-only mode, confirmation reports `MISSING_POSTGRES_INTRADAY_PROOF` until the supported proof contract exists. A directional candidate with unavailable confirmation yields `NO_DECISION`.
- The historical Intraday manifest model used `(provider, exchange, trading_date, symbol)` partition identity. Those artifacts do not supply active PostgreSQL confirmation proofs.
- Reconciliation `WARNING` remains consumable and is exposed in reasons/metadata; missing, stale, rejected, or invalid intraday input makes a directional candidate `NO_DECISION` with no previous-date or other-symbol fallback.
- Signal transitions can produce notification events through the existing route, while all jobs should publish job status. A defensive `NO_DECISION` does not write signal history or publish a transition notification.
- Evaluation jobs should use stable forward-return windows and avoid mutating historical signal meaning.

## Source Links

| Area                   | Path                                                                                                    |
| ---------------------- | ------------------------------------------------------------------------------------------------------- |
| Indicator calculations | [`apps/analyzer/app/calculations/indicators.py`](../../../apps/analyzer/app/calculations/indicators.py) |
| Indicator worker       | [`apps/analyzer/app/indicators`](../../../apps/analyzer/app/indicators)                                 |
| Signal worker/rules    | [`apps/analyzer/app/signals`](../../../apps/analyzer/app/signals)                                       |
| Shared storage         | [`libs/py-common/py_common/storage`](../../../libs/py-common/py_common/storage)                         |
| Shared topics          | [`configs/shared/topics.yaml`](../../../configs/shared/topics.yaml)                                     |
| Shared paths           | [`configs/shared/s3-paths.yaml`](../../../configs/shared/s3-paths.yaml)                                 |
