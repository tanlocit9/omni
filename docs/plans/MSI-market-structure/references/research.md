# MSI optional wave research

This historical design preserves the wave-first definition, metrics and acceptance criteria. Current scoped research starts with the structure-first proposal in the [plan summary](../README.md). Keep this work and its release decisions optional.

## Original wave/context workstream (retained)

The following original sections describe the optional wave workstream and
existing common research semantics. The proposed amendment above takes precedence
for internal research ordering only, pending owner approval.

## Goal

Identify the current wave and leading groups from daily EOD data across
industry sectors, named
ecosystems (e.g. a versioned Vin ecosystem group) and user-selected baskets.
Measure what follows each wave, then use the group result as context when
evaluating a short-term rebound entry setup.

## Outcome

1. **Establish the current Market Wave offline.** Build a
   point-in-time group assembler. Reuse available symbol features when a
   basket grows from A/B/C to A/B/C/D/E and compute the new basket's
   aggregates and denominators. Include strength, excess return versus a
   declared benchmark, breadth, coverage and contribution concentration. Define
   a versioned, deterministic wave classification and group ranking, with
   explicit insufficient-coverage and no-clear-leader results. Keep the
   weights, eligible universe and group membership known at T versioned. If groups overlap,
   count each symbol once within any benchmark built from their union.
2. **Measure which wave follows.** Replay the same point-in-time wave
   classification across historical sessions. For each state at T, report
   how often each state was observed at T+X, the sample count, and missing
   or immature outcomes. Use X = 5 trading sessions for the first short-horizon
   trial. Use direct historical frequencies as the baseline for a later
   comparison with Markov. Defer 30-session path forecasting.
3. **Evaluate the short-term stock setup with wave context.** Define one
   deterministic rule for a short-term low and rebound confirmation. Freeze
   the target (e.g. a known prior high) and invalidation level (e.g. the known
   low) at confirmation. Compare baseline outcome rates with those conditioned
   on the wave observed at T. Report resolved counts, target-hit, invalidation
   and expiry rates, sessions to resolution, and ambiguous and incomplete
   counts. Consider logistic regression after measuring the rule baseline.
   Defer the separate medium-term bottom profile.

### As-of and backfill semantics

- T is the as-of trading session for each wave snapshot and the confirmation
  session for each setup. Use only data available at the T EOD cutoff. If the
  stock pattern formed earlier, retain its
  pattern date and its confirmation separately. Issue the setup at
  confirmation. Any simulated entry must follow the confirmation cutoff.
- Research backfill selects anchor D and Y exchange trading sessions ending
  at D inclusive. Read earlier sessions for feature warm-up. Emit only
  anchors in the selected range. Show an effective anchor if a later product
  surface offers non-trading-day adjustment. The owner must choose the
  resolution policy before that surface ships.
- Evaluate wave transitions against the exact T+X session in the same
  comparison scope. Keep incomplete or unavailable observations outside the
  transition-rate denominator and report their count.
- Resolve setup outcomes using the first touching bar from T+1 through T+X
  against the frozen target and invalidation levels. Use `TARGET_HIT`,
  `INVALIDATED` and `EXPIRED`.
  Use `AMBIGUOUS` when one daily bar touches both barriers and ordering is
  unknown. Apply expiry only after all required sessions through T+X are
  available. An unreached session is `PENDING`. A missing required EOD bar
  is `WAITING_FOR_EOD` while its absence could change first-touch ordering.
- Record each outcome against the original issued setup and frozen input
  versions. Repeated replay of identical inputs must be deterministic.
  Historical input changes may require a new version of the result and
  stale-result reporting. Forward repair and invalidation for existing
  pipelines remain covered by [TD-019](../../../technical-debt/019-historical-recalculation-and-outcome-invalidation.md).

## Dataset Outputs

No analytical dataset output. The first delivery uses disposable offline
research outputs for per-symbol features and group wave snapshots. Historical
transition observations and stock setup snapshots follow in separate slices.
A decision on canonical datasets and
reader compatibility is required before persistence or publication.

## Metadata Outputs

No dataset metadata output. Retain a reproducible offline run record of the
as-of range, input versions, rule and feature versions, benchmark, group
membership and weights, horizon and coverage. Any later publication must
use exact upstream `dataVersion` lineage, registered output proofs and
READY-last, preserving the previous accepted result if publication fails.
See [ADR-008](../../../adr/008-postgres-output-readiness.md).

## Algorithm Feature Outputs

- Per symbol/date (`DERIVED`): setup inputs, recent low, resistance or prior high,
  confirmation, return contribution and coverage. Reuse computation when the
  symbol/date, feature definition and input versions match.
- Per group/date (`DERIVED`): eligible and observed member counts, breadth, weighted
  strength, benchmark-relative strength and concentration. Carry missing
  benchmark and insufficient-coverage states explicitly.
- Per issued setup/horizon (`DERIVED`): frozen setup reference, observation status,
  outcome, resolution session and elapsed sessions when available.

The existing [Sector Wave flow](../../../architecture/flows/004-sector-wave.md) and
[ADR-006](../../../adr/006-sector-wave-precompute-model.md) supply the symbol/group
precompute boundary. The current Analyzer
[handler](../../../../apps/analyzer/app/sector_wave/handler.py) omits the
`market_frame` argument, so
[aggregation](../../../../apps/analyzer/app/sector_wave/calculations.py) falls back
to raw sector return. Require an explicit benchmark before using relative
strength in this research.

## Algorithms Unlocked

- Empirical outcome rates for the entry rule by horizon and group context.
- Optional logistic regression for the defined entry outcome. Promote only
  if a chronological holdout improves probability quality over the empirical
  rule baseline. Include calibration, class counts and uncertainty.
- Direct T+X counts for group-state or leader transitions. Define
  the state, eligible universe and horizon before fitting. Report conditional
  frequencies and sample sizes for transitions from the current state to
  each measured future state. Compare a Markov model with these counts on
  the same holdout. Consider a hybrid only if it improves on both standalone
  baselines. Keep the existing Sector Transition prototype parked.

## Stock-level use case: today's state and the next close

An investor selects a symbol, a close date T and a horizon h in 1, 3, 5,
10 or 20 trading sessions. Show the matched sample size, unconditional
frequency, empirical estimate, first-order Markov estimate and historical
out-of-sample scores. Use the same eligible origins for all comparison arms.
Keep these two questions separate:

- **Session direction:** Is the close at T+h above the close at T+h−1?
  Label each daily adjusted close change down, flat or up. Compare direct
  counts conditional on today's label with the up column of the one-step
  transition matrix raised to h. At h=1 unsmoothed estimates must agree.
- **Holding-period gain:** Is the close at T+h above today's close?
  Compare direct endpoint counts with compounded simulated returns. From
  each current state sample a historical outgoing edge together with its
  realized log return, then continue from the sampled destination. Report
  path count and seed. Matrix powers alone answer only the first question.

For an offline replay, freeze the source snapshot, adjustment convention
and calendar. Require positive matched volume throughout T−1 to T+h.
Report exclusions and never bridge gaps. Refit on an expanding window
before each test year using only outcomes already observed. Keep the final
immature dates out of scoring. For a live estimate require only observable
inputs, label the historical eligibility condition and suppress missing
states. Never treat a suspended day as evidence of a flat trade.

Compare binary Brier scores (lower is better) with the unconditional
training rate for the same target. Report reliability by probability bin,
counts and paired uncertainty using shared calendar blocks to account for
overlapping windows and market-wide shocks. Keep the results exploratory
until independently replicated. Future extensions can condition on trend,
volume, support and sector context frozen at T. Test logistic, hidden-state
or Bayesian variants separately before combining models. An observed
close-to-close probability alone establishes neither execution nor profit.

This experiment stays offline. It changes no runtime contracts, stores,
service configuration or trading actions.

## Contract Impact

The offline research work can consume existing EOD,
Indicator and Sector Wave inputs without new Kafka topics, protobuf fields,
runtime configuration, public Java/Python APIs, object-storage JSON manifests,
migrations, storage paths or dataset ownership changes. Existing
Signal History fixed-horizon returns retain their units and payload behavior.
Setup observations, fixed-horizon returns and probabilities have distinct
semantics. Later persistence and transport require explicit approval.

The approved Backfill system group adds a Platform HTTP group catalog and an
optional scope for coverage, day detail and request creation. Console consumes
that scope through the existing Platform proxy. Accepted requests use the
existing graph membership tables and preserve the same Kafka, storage,
configuration and READY contracts. See the
[Backfill contract](../../../references/009-indicators-backfill.md#system-group-scope).

## Field/DTO Inventory and Bounded Delivery

| Candidate                                                                                       | Meaning and boundary                                                                                                                                                                             | Delivery                                                                         |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| `pattern_date`, `confirmed_at`, frozen target and invalidation levels, source and rule versions | Additive research fields on the issued setup                                                                                                                                                     | Offline rule replay                                                              |
| Group membership/version, benchmark, weights, coverage and group metrics                        | Additive research fields for point-in-time aggregation                                                                                                                                           | Offline group replay                                                             |
| `outcomes_by_horizon`                                                                           | Candidate Parquet typed Map keyed by trading-session horizon and JSON object with decimal-string keys such as `"5"`. Resolve model probabilities and legacy returns independently of this field. | Optional later contract, after Arrow/Parquet, DuckDB and Query round-trip checks |

## Repository Guidance Updates

- **Platform and operations:** Any later scheduled or operator backfill needs
  a bounded request through Platform admission, exact dependency readiness
  and the outbox. The proposal adds no job, trigger, scheduler dependency,
  deployment step or activation to the
  [operating model](../../../architecture/001-system-overview.md).
- **Analyzer and Ingestor:** Analyzer owns rule evaluation and group research
  under the existing [ownership guide](../../../development/001-where-to-change.md).
  Ingestor's EOD inputs and listing ingestion remain in their existing flows.
  DAG's listing-history work retains its own scope.
- **Query Service and Console:** Published reads and presentation follow a
  separate contract decision. The
  [indicator and signal flow](../../../architecture/flows/003-indicator-signal.md) and
  [Sector Wave flow](../../../architecture/flows/004-sector-wave.md) link the proposal. OPS Market
  Review and Signal History read performance have independent delivery scope.
- **Shared libraries, contracts, persistence and configuration:** Reuse shared
  Python helpers where applicable. [Kafka contracts](../../../contracts/001-kafka-contracts.md),
  [data-lake paths](../../../contracts/002-data-lake.md) and
  [database ownership](../../../contracts/003-database.md) need no updates for disposable
  replay. Configuration and [deployment](../../../operations/004-job-run-admission-rollout.md)
  keep their current boundaries. `AGENTS.md` and `CLAUDE.md` need no changes
  because the same workflow and approval rules apply.
- **Planning and tests:** The roadmap, documentation indexes and release
  notes classify this as an unscheduled proposal. Executable evidence belongs
  to a later approved delivery.

## Verification

- Compare cached A/B/C plus D/E with full A/B/C/D/E recomputation, test
  membership changes, overlapping groups, missing symbols/benchmark and
  deterministic replay against frozen versions. Exercise wave classification,
  ties, insufficient coverage, exact T+X transition counts and inclusive D/Y
  ranges.
- In the setup slice, replay late confirmation, T+1 and T+X boundaries,
  first-touch priority, a same-bar double touch, expiry, missing EOD, immature
  horizons and left warm-up.
- Evaluate with chronological splits and an out-of-time holdout. Use inputs
  and membership as known at T. Exclude training anchors whose outcome
  window extends into the holdout. Report sample sizes and calibrate
  probabilities only if a model is evaluated.
- Future executable checks start with `nx run analyzer:test` and
  `nx run analyzer:lint`. Require at least 80% line and 80% branch
  coverage on critical logic. Any separately approved publication adds
  compatibility and end-to-end checks through Query Service and Console,
  including mature, pending and missing outcomes.

| Intended surface                                                          | Verification evidence for implementation                                                                                                                |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Analyzer `app/signals` research functions and their tests                 | Rule, cutoff, frozen levels, observation and reproducibility fixtures                                                                                   |
| Analyzer `app/sector_wave` research functions and their tests             | Cached versus full aggregation, point-in-time membership, coverage and benchmark fixtures                                                               |
| Platform, Ingestor, Query Service and Console                             | No runtime changes in offline scope. An approved delivery maps changed admission, EOD read and presentation entry points to focused integration checks. |
| Shared contracts and libraries, persistence, configuration and operations | No changes in offline scope. Approved publication requires producer/consumer compatibility, exact lineage, retry and prior READY preservation evidence. |

After implementation, reconcile graph impact with the ownership, flow, storage
and operational guides. Record the actual changed files, executed checks and
attributable coverage against this matrix.

## Acceptance Criteria

- The first slice reports the current wave and leading groups, or an explicit
  insufficient-coverage or no-clear-leader result. Its outputs have a declared
  benchmark, measurable coverage and deterministic results when symbols are
  added or removed without recalculating reusable symbol features.
- Transition reports use exact T+X observations and document eligible sample
  counts. The later setup slice has a reproducible replay with an auditable
  as-of cutoff, frozen levels and explicit outcome denominators.
- The holdout comparison governs whether a model or longer horizon proceeds.
  Owner approval governs scheduling, the persistent schema, UI/API exposure,
  and retained execution.
