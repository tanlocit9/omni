# Sector Wave Flow

December 11 draft: [MSI](../../plans/MSI-market-structure/README.md) proposes structure-first entry research,
with optional wave context. Earlier wave-first descriptions are historical proposal
context, not the amended order. No scheduling or runtime change; owner review pending.

Dispatch guard repair (2026-11-04): Symbol Features requires exact-day EOD;
Sector Features requires every selected member's exact-day symbol features;
Backtest requires the selected sectors' exact-day features. Missing partitions or
dates wait before Kafka dispatch. Workers consume approved versions and reject
drift before writing. Feature metadata is discovery evidence with explicit empty
historical lineage, not scoped DAG-10 enrollment. See the
[repair matrix and gate](../../references/008-p14-i10-dispatch-guard.md).

Historical local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
This November 1 checkpoint predates the [DAG-10 session-scope completion](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).

Current outcomes correction (locally verified; activation remains separately gated): day D scans stored
predictions T < D, uses feature sessions through D and appends missing mature
outcomes. ANALYZE is independent; zero eligible/mature predictions is SUCCESS
with a reason and no write. Predictions and evaluated facts are not upserted.
See [contract, source matrix and rollout](../../plans/DAG-dispatch-and-listings/design.md#sector-transition-outcomes-as-of-correction--2026-10-30).

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Sector Wave precomputes symbol-level and sector-level analytical datasets so sector ranking and rotation backtests can run from stable Parquet inputs.

## Flow

```mermaid
flowchart TD
  EOD["EOD<br/>eod/{exchange}/{code}.parquet"]
  Symbols["Symbols/Sectors<br/>symbols and Platform sector metadata"]
  SymbolJob["topic-precompute-symbol-features"]
  SymbolFeatures["Symbol Features<br/>features/symbol/{timeframe}/{exchange}/{code}.parquet"]
  SectorJob["topic-precompute-sector-features"]
  SectorFeatures["Sector Aggregate<br/>features/sector/{timeframe}/lv{sector_level}/{sector_code}.parquet"]
  Ranking["Relative Strength<br/>Sector Ranking"]
  Wave["Sector Wave"]
  BacktestJob["topic-sector-rotation-backtest"]
  Backtest["Forward Return Backtest<br/>backtests/sector-rotation/{strategy}/{timeframe}/lv{sector_level}.parquet"]
  Status["topic-sync-job-status"]
  Platform["Platform"]

  Platform --> SymbolJob
  SymbolJob --> EOD
  SymbolJob --> Symbols
  EOD --> SymbolFeatures
  Symbols --> SymbolFeatures
  SymbolFeatures --> SectorJob
  Platform --> SectorJob
  SectorJob --> SectorFeatures
  SectorFeatures --> Ranking
  Ranking --> Wave
  Platform --> BacktestJob
  BacktestJob --> SectorFeatures
  BacktestJob --> EOD
  SectorFeatures --> Backtest
  EOD --> Backtest
  SymbolFeatures --> Status
  SectorFeatures --> Status
  Backtest --> Status
  Status --> Platform
```

## Compact Flow

```text
EOD
 → Symbol Features
 → Sector Aggregate
 → Relative Strength
 → Sector Ranking
 → Sector Wave
 → Forward Return Backtest
```

## Topics

| Topic                                                                                                         | Direction           | Purpose                                                                 |
| ------------------------------------------------------------------------------------------------------------- | ------------------- | ----------------------------------------------------------------------- |
| [`topic-precompute-symbol-features`](../../contracts/001-kafka-contracts.md#topic-precompute-symbol-features) | Platform → Analyzer | Build symbol-level feature files.                                       |
| [`topic-precompute-sector-features`](../../contracts/001-kafka-contracts.md#topic-precompute-sector-features) | Platform → Analyzer | Aggregate symbol features into sector-level metrics.                    |
| [`topic-sector-rotation-backtest`](../../contracts/001-kafka-contracts.md#topic-sector-rotation-backtest)     | Platform → Analyzer | Run sector rotation backtests from sector features and forward returns. |
| [`topic-sync-job-status`](../../contracts/001-kafka-contracts.md#topic-sync-job-status)                       | Analyzer → Platform | Report job execution outcome.                                           |

## Datasets

| Dataset                                                                                   | Producer | Consumer                         | Path                                                                        |
| ----------------------------------------------------------------------------------------- | -------- | -------------------------------- | --------------------------------------------------------------------------- |
| [`eod`](../../contracts/002-data-lake.md#eod)                                             | Ingestor | Symbol feature and backtest jobs | `eod/{exchange}/{code}.parquet`                                             |
| [`symbol-features`](../../contracts/002-data-lake.md#symbol-features)                     | Analyzer | Sector aggregation jobs          | `features/symbol/{timeframe}/{exchange}/{code}.parquet`                     |
| [`sector-features`](../../contracts/002-data-lake.md#sector-features)                     | Analyzer | Ranking/wave/backtest jobs       | `features/sector/{timeframe}/lv{sector_level}/{sector_code}.parquet`        |
| [`sector-rotation-backtests`](../../contracts/002-data-lake.md#sector-rotation-backtests) | Analyzer | Analytical/reporting consumers   | `backtests/sector-rotation/{strategy}/{timeframe}/lv{sector_level}.parquet` |

## Core Metrics

| Metric             | Meaning                                                                                   |
| ------------------ | ----------------------------------------------------------------------------------------- |
| T5/T10/T15/T20     | Forward return or holding windows used to evaluate sector strength and rotation outcomes. |
| Breadth            | Share/count of symbols in a sector contributing positively to the sector move.            |
| Contributors       | Symbols that materially influence sector aggregate movement.                              |
| Coverage           | Ratio of symbols with enough valid data to total eligible symbols in the sector.          |
| Contribution share | Per-symbol share of sector aggregate contribution.                                        |
| Relative strength  | Sector performance normalized against peer sectors or market baseline.                    |
| Ranking            | Ordered sector list by selected strength/quality score.                                   |

## Aggregation Model

```mermaid
flowchart LR
  S1["Symbol A features"]
  S2["Symbol B features"]
  S3["Symbol C features"]
  Coverage["Coverage filter"]
  Aggregate["Weighted sector aggregate"]
  Breadth["Breadth and contributors"]
  Strength["Relative strength"]
  Rank["Sector ranking"]

  S1 --> Coverage
  S2 --> Coverage
  S3 --> Coverage
  Coverage --> Aggregate
  Aggregate --> Breadth
  Aggregate --> Strength
  Breadth --> Rank
  Strength --> Rank
```

## Responsibilities

| Component | Does                                                                       | Does not do                                                                  |
| --------- | -------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Platform  | Schedules precompute/backtest jobs and tracks execution state.             | Does not calculate Sector Wave metrics.                                      |
| Analyzer  | Computes symbol features, sector features, rankings, and backtest outputs. | Does not ingest raw provider data or own Platform database projection state. |
| Ingestor  | Produces EOD and metadata inputs.                                          | Does not aggregate sector analytics.                                         |

## Seeded Dependency Tree

Platform seeds Sector Wave dependency metadata in [`JobDefinitionConfig.java`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/constants/JobDefinitionConfig.java). This is a documentation/visibility tree only and is not scheduler enforcement.

```mermaid
flowchart TD
  Symbols[(symbols)] --> PrecomputeSymbolFeatures["PRECOMPUTE_SYMBOL_FEATURES"]
  Sectors[(sectors)] --> PrecomputeSymbolFeatures
  EOD[(eod)] --> PrecomputeSymbolFeatures
  PrecomputeSymbolFeatures --> SymbolFeatures[(symbol-features)]
  SymbolFeatures --> PrecomputeSectorFeatures["PRECOMPUTE_SECTOR_FEATURES"]
  PrecomputeSectorFeatures --> SectorFeatures[(sector-features)]
  SectorFeatures --> SectorRotationBacktest["SECTOR_ROTATION_BACKTEST"]
  EOD --> SectorRotationBacktest
  SectorRotationBacktest --> SectorRotationBacktests[(sector-rotation-backtests)]
  SectorFeatures --> SectorTransitionAnalyze["SECTOR_TRANSITION_ANALYZE"]
  SectorTransitionAnalyze --> SectorTransitionPredictions[(sector-transition-predictions)]
  SectorTransitionAnalyze --> SectorTransitionDecisions[(sector-transition-decisions)]
  SectorTransitionPredictions --> SectorTransitionEvaluateOutcomes["SECTOR_TRANSITION_EVALUATE_OUTCOMES"]
  SectorTransitionDecisions --> SectorTransitionEvaluateOutcomes
  EOD --> SectorTransitionEvaluateOutcomes
  SectorTransitionEvaluateOutcomes --> SectorTransitionOutcomes[(sector-transition-outcomes)]
```

## Deferred Research: Sector Transition and Recommendation

[MSI — Market Waves and Technical Setups](../../plans/MSI-market-structure/README.md)
proposes reusing per-symbol computations for sectors, named ecosystems and
ad hoc baskets, with an explicit benchmark for relative strength. Within the
optional Market Wave track, current wave classification and group ranking
come before historical transition frequencies. The structure-first proposal
can proceed independently of that track. Sector Transition remains parked.

Status: **parked research prototype**. This track is not part of the locked Signal V1 delivery sequence and must not silently expand Signal V1 scope. Existing Sector Wave components can be reused after Signal V1 stabilization, but transition decisions remain private/internal research outputs unless product/legal approval explicitly makes them user-facing.

### Activation Boundary

| Boundary               | Decision                                                                                                                                                                           |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Roadmap position       | Deferred research track until explicitly assigned to a roadmap phase.                                                                                                              |
| Signal V1 relationship | Do not merge with Signal V1 `DecisionResult`, `MarketSignal`, or `TradeRecommendation` ownership.                                                                                  |
| Visibility             | Keep transition decisions internal by default. Public BUY/SELL/HOLD wording requires explicit product/legal review.                                                                |
| Reuse                  | Reuse symbol features, sector aggregation, ranking, state classification, contributors, rotation history, Kafka topics, and Parquet paths only after calculation issues are fixed. |

### T-Anchored Request Contract

Every run starts from an explicit trading date T. Inputs must describe the analysis universe, not a preselected transition pair.

```json
{
  "evaluationDate": "2026-08-07",
  "sectorLevel": 2,
  "sectorCodes": [],
  "focusSectorCodes": ["BANKS"],
  "timeframe": "1d",
  "predictionHorizons": [1, 5, 10]
}
```

Rules:

- ANALYZE `evaluationDate` is the anchor for what was knowable at T. For EVALUATE_OUTCOMES it is as-of scan day D; stored predictions retain origin T and only horizons mature by D are scored.
- `sectorLevel` defines the taxonomy boundary.
- `sectorCodes` remains a list and defines the Sector Transition universe filter only for Sector Transition jobs; an empty list resolves to all eligible sectors at `sectorLevel` before Kafka publication.
- `focusSectorCodes` controls focused prediction, decision, and outcome rows only; an empty list resolves to the full universe and a non-empty list must be a subset of the resolved universe.
- `fromSector` and `toSector` are derived outputs, not request parameters.
- The historical transition model is always calculated across the full resolved universe; focus must not become a focus-only training subset.
- `predictionHorizons` is runtime configuration and must not become hard-coded `T1`, `T5`, or `T10` schema columns.
- Horizon dates are resolved by trading sessions, not calendar-day offsets.
- Current-state features must use data available at or before T only.
- Forward return and future state belong to outcome evaluation, not state calculation.

### Target Research Flow

```mermaid
flowchart TD
  EODT["EOD at T"]
  SymbolState["Symbol features at T"]
  IntraState["Intra sector state at T"]
  InterRank["Inter sector ranking at T"]
  TransitionModel["Historical transition model"]
  Horizons["Dynamic session horizons"]
  Predictions["Persist predictions by horizon"]
  Decision["TransitionDecision private research"]
  FutureEOD["Future EOD target date"]
  Outcomes["Attach actual state and return"]
  Evaluation["Evaluate model quality"]

  EODT --> SymbolState
  SymbolState --> IntraState
  IntraState --> InterRank
  InterRank --> TransitionModel
  TransitionModel --> Horizons
  Horizons --> Predictions
  Predictions --> Decision
  FutureEOD --> Outcomes
  Predictions --> Outcomes
  Outcomes --> Evaluation
```

### Layer Boundaries

| Layer    | Owns                                                                                                                                         | Must not own                                                    |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| FACT     | Symbol and sector state at T, breadth, sector return, relative strength, volume ratio, MA20 position, contributors, ranking.                 | Future labels, forward returns, or BUY/SELL/HOLD actions.       |
| MODEL    | Historical intra-sector state transition probabilities and inter-sector leadership/ranking transition probabilities by configurable horizon. | User-facing recommendations or immutable decision records.      |
| DECISION | Multi-horizon prediction interpretation, action, score, strategy, model version, reasons, and links to persisted predictions.                | Signal V1 `DecisionResult` naming or automatic public exposure. |

### Data Readiness Contract

Analyzer should validate prerequisites for T and return one of these statuses:

| Status    | Meaning                                                                                                                             |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `SUCCESS` | Analysis completed and outputs were persisted.                                                                                      |
| `BLOCKED` | Request is valid, but prerequisite data is missing. Analyzer declares missing data; Platform decides how to schedule upstream work. |
| `FAILED`  | Processing, code, storage, or provider error.                                                                                       |

Example `BLOCKED` response:

```json
{
  "status": "BLOCKED",
  "evaluationDate": "2026-08-07",
  "missingData": [
    {
      "dataset": "SYMBOL_FEATURE",
      "key": "HOSE-VCB",
      "requiredDate": "2026-08-07"
    },
    {
      "dataset": "SECTOR_FEATURE",
      "key": "REAL_ESTATE",
      "requiredDate": "2026-08-07"
    }
  ]
}
```

### Persistence Model

Predictions and probabilities should use row-based horizon storage:

| Field              | Purpose                                                                                           |
| ------------------ | ------------------------------------------------------------------------------------------------- |
| `evaluation_date`  | Anchor trading date T.                                                                            |
| `horizon_sessions` | Runtime horizon such as 1, 5, or 10 sessions.                                                     |
| `target_date`      | Real trading date resolved from horizon.                                                          |
| `from_sector`      | Source sector for transition probability/prediction.                                              |
| `to_sector`        | Candidate destination sector; self-transitions such as `BANKS -> BANKS` remain normal candidates. |
| `probability`      | Full-universe transition probability.                                                             |
| `sample_count`     | Historical sample count for the `(from_sector, horizon_sessions)` row distribution.               |
| `strategy`         | Strategy identifier.                                                                              |
| `model_version`    | Model/version identifier.                                                                         |

For each `(from_sector, horizon_sessions)`, probabilities across all `to_sector` rows should sum to approximately `1.0` when historical samples exist. `TransitionDecision` records should be immutable private research outputs with fields for evaluation date, source sector, target sector, horizon sessions, action, score, confidence, strategy, model version, reasons, and linked predictions. Later actual outcomes attach to outcome rows instead of rewriting original prediction probabilities or decisions.

### Known Calculation Fixes Before Trusting Outputs

Before using Sector Wave outputs as transition-model input, revisit these prototype issues:

| Area                        | Required correction                                                                                            |
| --------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Relative strength           | Use a real benchmark or explicitly defined peer-universe baseline.                                             |
| Coverage                    | Correct the coverage denominator to eligible members for the requested sector and taxonomy level.              |
| MA20 readiness              | Missing MA20 history must not be interpreted as below MA20.                                                    |
| Contributor influence       | Rank influence by absolute contribution.                                                                       |
| Contribution reconciliation | Ensure contributor weights reconcile with sector return.                                                       |
| Taxonomy consistency        | Compare all requested sectors at the same sector level.                                                        |
| Universe size               | Single-sector runs can validate intra-sector state only; inter-sector rotation requires multiple sector codes. |

### Recommended Execution Order When Resumed

1. Freeze current prototype behavior and finish Signal V1 first.
2. Refactor Sector Wave research around explicit `evaluationDate = T`.
3. Add runtime `predictionHorizons` and trading-session target-date resolution.
4. Add Analyzer `SUCCESS` / `BLOCKED` / `FAILED` readiness responses.
5. Stabilize symbol features, intra-sector state, and inter-sector ranking.
6. Fix known Sector Wave calculation issues.
7. Build intra-sector and inter-sector transition matrices by horizon.
8. Persist multi-horizon prediction rows.
9. Add `TransitionDecision` engine and persist private/internal reasons.
10. Add incremental outcome evaluation that fills actual state and return.
11. Measure accuracy by action, sector, probability bucket, horizon, and strategy version.
12. Add correlation later as a separate model feature dimension.

### Shared Contract Candidates

Generic contracts such as `MissingData`, `PredictionHorizon`, and `TransitionProbability` can move to `py_common` if reused across Analyzer features. Domain-scoped outputs such as `TransitionDecision` should remain in the sector-transition research module unless they become genuinely reusable.

Sector Wave `date` and Sector Transition `evaluation_date`, `target_date`,
`resolved_date`, and `generated_from_date` use the shared Parquet `date32`
contract. This permits direct joins with EOD/Indicator dates without timestamp or
string coercion. Event timestamps, when present, use UTC microsecond precision.

## Source Links

| Area                           | Path                                                                                                                                                      |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Sector-wave calculations       | [`apps/analyzer/app/sector_wave/calculations.py`](../../../apps/analyzer/app/sector_wave/calculations.py)                                                 |
| Sector-wave handler            | [`apps/analyzer/app/sector_wave/handler.py`](../../../apps/analyzer/app/sector_wave/handler.py)                                                           |
| Sector-wave Kafka worker       | [`apps/analyzer/app/sector_wave/kafka.py`](../../../apps/analyzer/app/sector_wave/kafka.py)                                                               |
| Sector-wave messages           | [`apps/analyzer/app/sector_wave/messages.py`](../../../apps/analyzer/app/sector_wave/messages.py)                                                         |
| Platform sector-wave producers | [`apps/core/src/main/java/com/omni/platform/modules/scheduler/producers`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/producers) |
| Shared path config             | [`configs/shared/s3-paths.yaml`](../../../configs/shared/s3-paths.yaml)                                                                                   |
