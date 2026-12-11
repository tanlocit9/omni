# Plan 031 — Market Waves and Technical Setups

Status: **Proposed, owner-gated and unscheduled** (2026-12-07). The
[increment registry](roadmap/implementation-increments.md) owns scheduling.
The work below describes delivery order within this proposal. Scheduling,
retained data changes and runtime activation each require owner approval.

## December 11 proposed amendment: structure-first entry research

Owner review required. This amendment proposes replacing the wave-first internal
order with the following research sequence; the original wave workstream below
remains optional context. No scheduling or implementation is authorized.
See [proposed ADR-009](../adr/009-point-in-time-market-structure.md).

### Baseline and gaps

Bounded source review at e63aecb21826ff9f164f986b15837e9cc105f3c3: Analyzer indicators normalize adjusted OHLCV
and compute MA, RSI, MACD and Ichimoku; signals/strategy.py supplies directional
scores and reasons. Neither establishes executable entry zones. Sector Wave
calculations include forward returns via negative shifts: outcome labels only,
never input features. Its handler omits the market benchmark; relative strength
requires an explicit benchmark. Existing signal evaluation is not evidence of
a settlement-aware execution simulator. Repository tree review found no dedicated
market structure module; equivalent functions elsewhere remain to be checked.
P14-I11 listing history verification and P14-I12 EOD backfill gate universe-wide
claims, not isolated synthetic research. TD-019 governs historical corrections.

### Bounded delivery (local task IDs, not scheduled increments)

| Task | Scope and acceptance | Estimate |
| --- | --- | --- |
| MS-01 | Freeze EOD units, adjusted OHLCV, calendar, listing identity, missing/suspended session policy and input versions; deterministic offline runner and synthetic fixtures. | 2–3 days |
| MS-02 | True range max(H-L, abs(H-prevClose), abs(L-prevClose)); Wilder ATR14, ATR/close, rolling highs/lows 20/60, volume ratio, return volatility. Explicit warm-up and missing/zero handling. | 1–2 days |
| MS-03 | Compare trailing extrema, symmetric pivots (initial k=2 each side) and causal ATR ZigZag. Confirm only after right window, deterministic plateau ties, alternating swing policy and provisional last leg. | 3–4 days |
| MS-04 | ATR-normalized pivot clustering with deterministic ordering and bounded width; independent touch episodes, recency, rebound magnitude, active/broken/expired zones. Compare DBSCAN only if baseline inadequate. | 3–5 days |
| MS-05 | HH/HL, LH/LL, range, mixed/unknown and structure breaks with ATR tolerance. Break is not automatically reversal. Freeze as-of snapshots and reasons. | 2–3 days |
| MS-06 | SUPPORT_REBOUND_V1 first; compare TREND_PULLBACK_V1 and RESISTANCE_BREAKOUT_V1 later. Freeze known support, prior high target, invalidation, entry range and versions. | 3–5 days |
| MS-07 | First-touch T+1..T+X (initial X=5), separate execution simulation: next eligible fill, gaps, fees/tax/slippage, tick/price limits, liquidity and settlement. Report no-fill, ambiguity, missing bars, expiry, MFE/MAE, expectancy and drawdown. | 4–6 days |
| MS-08 | Separate approval: canonical dataset identity, schema, proof, admission, retries and reader compatibility. | 5–8 days |
| MS-09 | Separate approval: Query Service and Console chart overlays, as-of replay, reasons, coverage and historical evidence. | 3–5 days |

Estimates total 26–41 person-days, not commitments. MS-01..05 precede MS-06..07.
Market Wave can proceed independently after approval. Logistic regression and
Markov follow empirical baselines. DCA, intraday and automated orders are excluded.

### Console and report delivery amendment

All tasks remain proposed and unscheduled. MS-09 is split into early offline
research visualization and later production UI; MS-10 is additive. Estimates
above exclude additional UI prototype and reporting effort; re-estimate after
inspection of existing Console components and contracts.

| Task | Deliverable and acceptance | Dependency |
| --- | --- | --- |
| MS-09A | Market Structure Chart: adjusted/raw price basis and units, confirmed swing markers, support/resistance bands, HH/HL/LH/LL, entry/target/invalidation overlays; accessible table alternative and as-of cutoff. | MS-03..05 for offline prototype; MS-08 for production |
| MS-09B | Research Lab: compare trailing extrema, pivot and causal ZigZag; parameter controls, versioned runs, replay slider, confirmation delay, prefix invariance, sample counts and outcome distributions. Use disposable fixtures/results; no production write or future leakage. | Start alongside MS-03; add MS-04..07 results as available |
| MS-09C | Entry Scanner: filter by exchange, liquidity, setup status, strategy, freshness and risk/reward; sortable results, explainable ranking, drill-down to chart and evidence. No unvalidated probability ranking. | MS-06..07 offline; MS-08 production |
| MS-10A | Channel-neutral structured report with explicit units, as-of date, instrument identity, setup ID/status, strategy/version, input lineage, structure, zones, barriers, reasons, historical evidence and missing states. | MS-06; evidence added after MS-07 |
| MS-10B | Render compact plain text and Telegram-compatible preview, copy manually from Console; escape markup, deterministic formatting, no secrets, no fabricated metrics. | MS-10A |
| MS-10C | Telegram delivery: deferred, separate owner approval, inspect existing notification capabilities before deciding adapter ownership. | MS-10B and approved runtime contract |

Console information architecture: Scanner overview -> instrument detail/chart ->
Research Lab replay. Desktop chart plus detail panel; narrow viewport stacked
chart and evidence. Show loading, empty, stale, partial, error and insufficient
data states. Preserve keyboard navigation, non-color status cues, chart/table
alternatives, URL filters and reproducible run identity. Reuse existing design
system and chart library where feasible; no new dependency or route contract
approved. Inspect actual Console routes/components before implementation.
Research prototype may use a disposable local harness rather than production
Console; no browser-to-storage or browser-to-Kafka access.

Report candidate fields (offline, not a transport contract): report_version
string, event_id string, setup_id string, instrument_id string, as_of date,
generated_at timestamp, event_type enum, setup_status enum, strategy_version
string, input_versions map, price_basis enum, currency string, price_unit
string, current_price nullable decimal, entry_low/high nullable decimal,
target/invalidation nullable decimal, reward_risk nullable decimal ratio with
reference entry and cost assumption, structure_state enum, zones list,
reason_codes list, evidence nullable object (horizon, eligible/resolved counts,
outcome rates, uncertainty and cost assumptions), freshness/status enum.
Null values render as unavailable, never zero. Keep report identity stable
for identical event/version; distinguish event occurrence from render time.

Candidate events SETUP_DETECTED, SETUP_CONFIRMED, ENTRY_ZONE_REACHED,
SETUP_INVALIDATED, TARGET_REACHED, DAILY_DIGEST. EOD-only events describe
observed daily bars, not live alerts or fills. Same-bar ambiguity stays explicit.
Digest has its own identity and cutoff. Delivery later needs deduplication,
retry/backoff, rate limits, destination authorization, opt-in, secret handling
and audit; no Telegram API calls in Analyzer. No notification service mandated.

Example preview (synthetic, prices in VND thousands per share):

```text
Omni | GMD | SUPPORT_REBOUND_V1 | WATCHING
As of: illustrative only
Price: 47.80 | Structure: Sideways
Support: 46.80–47.50 | Resistance: 49.50–50.00
Entry zone: 47.00–47.50 | Target: 49.50 | Invalidation: 46.00
Reward/Risk: 2.50 at 47.00, before costs
Evidence: insufficient data
Reason: near prior support; rebound not confirmed
Research only; not an order or recommendation.
```

Verify chart cutoff, confirmation date vs pivot date, price basis, missing data,
keyboard and narrow viewport; scanner filters/sort and stale states; golden
message snapshots, escaping, length, nulls, deterministic identity and ambiguous
outcomes. No live delivery tests until approved.

### Architecture evolution (conceptual, not deployed)

```mermaid
flowchart TD
 subgraph BEFORE["Before - existing analytical direction"]
 A[EOD] --> B[Indicators]
 B --> C[Directional Signals]
 C --> D[Console]
 end
 subgraph AFTER["After - proposed entry research"]
 E[EOD] --> F[Indicators]
 E --> G[Market Structure]
 F --> H[Entry Setup]
 G --> H
 W[Market Wave - optional] -.-> H
 H --> I[Historical Evaluation]
 H --> J[Structured Report]
 I --> J
 G --> K[Research Lab]
 I --> K
 J --> L[Scanner and Chart]
 J --> M[Message Preview]
 M -.-> N[Telegram - deferred]
 end
```

### Implementation dependencies (proposed)

```mermaid
flowchart TD
 A[MS-01 Data] --> B[MS-02 Volatility]
 B --> C[MS-03 Swings]
 C --> D[MS-04 Zones]
 D --> E[MS-05 Structure]
 E --> F[MS-06 Setup]
 F --> G[MS-07 Evaluation]
 C --> R[MS-09B Offline Lab]
 D --> R
 G --> R
 F --> Q[MS-10A Report]
 Q --> T[MS-10B Preview]
 G --> H{Owner approval}
 H --> I[MS-08 Publication]
 I --> J[MS-09A/C Production UI]
 T -.-> U[MS-10C Telegram - deferred]
```

Solid arrows denote prerequisites; dashed edges denote optional/deferred work.
Telegram requires separate approval; the diagram does not authorize delivery.

### Candidate feature and DTO inventory

All fields are disposable local research candidates, not persisted or transport
contracts. Use validated adjusted prices for structure and tradable unadjusted
prices or verified conversion for execution; never mix price bases.

| Owner | Candidate fields, types and units | Impact and task |
| --- | --- | --- |
| Analyzer volatility | atr_14 float price, atr_pct float ratio, rolling_high/low float price; nullable warm-up | DERIVED/MEDIUM MS-02 |
| Analyzer pivots | pivot_type enum, pivot_date/confirmed_date date, pivot_price float price, prominence and atr_at_pivot nullable float, algorithm_version string | ADD/HIGH MS-03 |
| Analyzer zones | zone_low/high/center float price, touch_count int, first/last_touch_date date, mean_rebound_atr nullable float ratio, zone_status enum, strength_score nullable float | ADD/HIGH MS-04 |
| Analyzer structure | structure_state enum, last_swing_high/low nullable float price, higher_high/low_count int, distance_to_support/resistance_atr nullable float ratio, structure_break nullable enum | DERIVED/HIGH MS-05 |
| Analyzer setup | setup_id string, pattern_date/confirmed_date date, entry_low/high, target, invalidation float price, reason_codes list, input_versions map, rule_version string | ADD/HIGH MS-06 |
| Analyzer outcome | horizon int sessions, outcome enum, resolution_date nullable date, elapsed_sessions nullable int, MFE/MAE nullable float ratio | ADD/HIGH MS-07 |
| Simulation | fill status enum, fill/exit price nullable float, fees/tax/slippage nullable float currency, net_return nullable float ratio | ADD/HIGH MS-07 |
| Runtime and Query | dataset paths, work IDs, protobuf and API fields unresolved | UNRESOLVED/HIGH MS-08..09 |

Pivot confirmation date must be >= pattern date. Plotting at the pattern date
does not permit consumption before confirmation. Zone snapshots must use only
confirmed facts at cutoff; count independent touch episodes rather than consecutive
bars. Missing is not zero. Setup identity includes instrument, cutoff, rule and
frozen input versions. Initial rebound hypothesis: confirmed low near known
support followed by close recovering above a predeclared threshold. Target must
exceed entry and invalidation be below entry; otherwise NO_SETUP. Freeze parameters
before holdout. Setup states WATCHING, CONFIRMED, INVALIDATED, EXPIRED, NO_SETUP,
INSUFFICIENT_DATA are distinct from outcome states. Same-bar double touch is
AMBIGUOUS; missing earlier bars block first-touch resolution.

### Research verification and acceptance

Compare trailing-low rebound and unconditional matched-horizon baselines. Report
eligible, issued, resolved, pending, missing, ambiguous and no-fill counts with
explicit denominators; stratify liquidity and market regime. Use chronological
train/validation/holdout, purge overlapping outcome windows, point-in-time universe
and delisted names where available. Report uncertainty and cost sensitivity.
Probability models must improve held-out calibration versus empirical baseline.

Fixtures: monotonic up/down, equal highs/lows, double bottom, noisy range, gaps,
corporate actions, listing transfer, missing EOD, suspension, zero volume, warm-up,
overlapping zones, exact T+1/T+X, late confirmation, double touch, no-fill,
settlement restriction and corrected inputs. Prefix invariance: appending future
bars cannot change facts available at earlier cutoff for identical input versions.
Map critical functions to executed tests; minimum 80% line and branch coverage.
Inspect declared Nx targets then run analyzer test/lint/coverage; record check_result
evidence, graph impact/change detection and document audit. No evidence yet.

### Agent handoff and impact matrix

Read AGENTS.md, manage-implementation-plans, ADR-009/006/008, this plan, Plan 030
listing history, TD-019 and registry. Re-read main before coding. Candidate pure
modules app/market_structure/{models,volatility,pivots,swings,zones,classification}.py
and app/entry_setups/{models,evaluator,simulation}.py plus strategies/tests.
Reuse existing helpers; no empty scaffolding or duplicated indicators.

| Surface | Offline scope | Later publication (separate approval) |
| --- | --- | --- |
| Analyzer | Pure calculations and tests | Validated Parquet writes |
| Platform | No change | Admission, DAG, outbox, proof |
| Ingestor | No change; verify EOD coverage | Existing EOD owner |
| Query Service | No change | Exact approved version reads |
| Console | No change | Overlay and replay |
| Shared libraries/contracts | No change | Additive compatibility review |
| PostgreSQL | No change | Existing readiness authority |
| MinIO | No retained writes | Candidate datasets only |
| Config/deployment/operations | No change | Versioned parameters and resource review |

Candidate jobs PRECOMPUTE_MARKET_STRUCTURE, DETECT_ENTRY_SETUPS, EVALUATE_ENTRY_SETUPS
and paths features/market-structure, research/entry-setups, research/entry-outcomes
are not approved contracts. EOD feeds structure and indicators; both feed setup;
setup and exact future EOD feed evaluation. Require frozen lineage, atomic work
identity, READY-last, previous accepted version preservation, retry/late-writer
tests and compatible producers/consumers. No direct worker DB, JSON fallback or
browser-to-Kafka. No new service or ML dependency by default.

AGENTS.md, CLAUDE.md and .roo/rules need no policy change for this proposal.
Architecture, Kafka, data lake, database, deployment and service runtime docs
retain current behavior because no runtime change is proposed. Reconcile all
again at publication. No graph execution, static audit, test or CI evidence is
claimed; agent must complete applicable checks before claiming synchronization.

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
  pipelines remain covered by [TD-019](../technical-debt/019-historical-recalculation-and-outcome-invalidation.md).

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
See [ADR-008](../adr/008-postgres-output-readiness.md).

## Algorithm Feature Outputs

- Per symbol/date (`DERIVED`): setup inputs, recent low, resistance or prior high,
  confirmation, return contribution and coverage. Reuse computation when the
  symbol/date, feature definition and input versions match.
- Per group/date (`DERIVED`): eligible and observed member counts, breadth, weighted
  strength, benchmark-relative strength and concentration. Carry missing
  benchmark and insufficient-coverage states explicitly.
- Per issued setup/horizon (`DERIVED`): frozen setup reference, observation status,
  outcome, resolution session and elapsed sessions when available.

The existing [Sector Wave flow](../flows/004-sector-wave.md) and
[ADR-006](../adr/006-sector-wave-precompute-model.md) supply the symbol/group
precompute boundary. The current Analyzer
[handler](../../apps/analyzer/app/sector_wave/handler.py) omits the
`market_frame` argument, so
[aggregation](../../apps/analyzer/app/sector_wave/calculations.py) falls back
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

## Contract Impact

The plan changes documentation only. Offline work can consume existing EOD,
Indicator and Sector Wave inputs without new Kafka topics, protobuf fields,
runtime configuration, public Java/Python APIs, object-storage JSON manifests,
migrations, storage paths or dataset ownership changes. Existing
Signal History fixed-horizon returns retain their units and payload behavior.
Setup observations, fixed-horizon returns and probabilities have distinct
semantics. Later persistence and transport require explicit approval.

## Field/DTO Inventory and Bounded Delivery

| Candidate | Meaning and boundary | Delivery |
| --- | --- | --- |
| `pattern_date`, `confirmed_at`, frozen target and invalidation levels, source and rule versions | Additive research fields on the issued setup | Offline rule replay |
| Group membership/version, benchmark, weights, coverage and group metrics | Additive research fields for point-in-time aggregation | Offline group replay |
| `outcomes_by_horizon` | Candidate Parquet typed Map keyed by trading-session horizon and JSON object with decimal-string keys such as `"5"`. Resolve model probabilities and legacy returns independently of this field. | Optional later contract, after Arrow/Parquet, DuckDB and Query round-trip checks |

## Repository Guidance Updates

- **Platform and operations:** Any later scheduled or operator backfill needs
  a bounded request through Platform admission, exact dependency readiness
  and the outbox. The proposal adds no job, trigger, scheduler dependency,
  deployment step or activation to the
  [operating model](../architecture/001-system-overview.md).
- **Analyzer and Ingestor:** Analyzer owns rule evaluation and group research
  under the existing [ownership guide](../development/001-where-to-change.md).
  Ingestor's EOD inputs and listing ingestion remain in their existing flows.
  Plan 030's listing-history work retains its own scope.
- **Query Service and Console:** Published reads and presentation follow a
  separate contract decision. The
  [indicator and signal flow](../flows/003-indicator-signal.md) and
  [Sector Wave flow](../flows/004-sector-wave.md) link the proposal. P13 Market
  Review and Signal History read performance have independent delivery scope.
- **Shared libraries, contracts, persistence and configuration:** Reuse shared
  Python helpers where applicable. [Kafka contracts](../data/001-kafka-contracts.md),
  [data-lake paths](../data/002-data-lake.md) and
  [database ownership](../data/003-database.md) need no updates for disposable
  replay. Configuration and [deployment](../deployment/004-job-run-admission-rollout.md)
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

| Intended surface | Verification evidence for implementation |
| --- | --- |
| Analyzer `app/signals` research functions and their tests | Rule, cutoff, frozen levels, observation and reproducibility fixtures |
| Analyzer `app/sector_wave` research functions and their tests | Cached versus full aggregation, point-in-time membership, coverage and benchmark fixtures |
| Platform, Ingestor, Query Service and Console | No runtime changes in offline scope. An approved delivery maps changed admission, EOD read and presentation entry points to focused integration checks. |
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

## Phụ lục — Roadmap thực thi liên hoàn và prompt tiếng Việt (12/12/2026)

Đề xuất để owner chạy từng prompt sau chuyến đi. Không phải lịch triển khai chính thức, không phê duyệt ADR-009, không tự động thực hiện MS-01..10. Mỗi prompt là một checkpoint độc lập; owner có thể sửa prompt kế tiếp theo evidence thực tế. Không cần tạo P16. PR #45 là baseline đề xuất; PR #44 và trạng thái P14-I11/I12 phải được đối chiếu lại.

### Dependency và các track song song

```mermaid
flowchart TD
 A["R00: Reconcile PR / main"] --> B["R01: Runner benchmark preparation"]
 A --> C["R02: MS-01 input contract"]
 B --> D["R03: MS-02 features"]
 C --> D
 D --> E["R04: MS-03 algorithm comparison"]
 E --> F["R05: MS-04 zones"]
 F --> G["R06: MS-05 classification"]
 E --> H["MS-09B offline lab"]
 G --> I["R07: MS-06 setups"]
 I --> J["R08: MS-07 outcomes / execution"]
 I --> K["MS-10A/B report preview"]
 G --> L["MS-09A offline chart"]
 J --> M["MS-09C offline scanner"]
 J --> N["Owner gate: MS-08 publication"]
 O["P14-I11/I12 + EOD coverage"] --> N
 N --> P["MS-09 production UI"]
 K -. optional .-> P
```

Mũi tên thể hiện thứ tự/điều kiện đề xuất cho playbook, không thay đổi canonical registry. R01 có thể chuẩn bị cùng R02; không bắt buộc nâng cấp runner mới được nghiên cứu offline. P14-I11/I12 và data health gate cho kết luận universe-wide, không chặn synthetic research. MS-10C Telegram deferred; Market Wave, ML, intraday và DCA không thuộc critical path.

### Cách vận hành và model routing

| Loại việc | Executor mặc định đề xuất | Quyền và giới hạn |
| --- | --- | --- |
| Contract, ADR, algorithm selection, integration | Primary Codex | Chốt semantics, dependency, kiểm tra diff và evidence |
| So sánh thuật toán, bias audit, test design, mockup | Agent Runner, route được duyệt | Text-only; không có repo/tools; context tối thiểu |
| Pure functions, unit tests, fixture, lint/verify | cheap_worker Codex, model rẻ do owner chọn | Có repo/local tools; chỉ file được giao; không tự sửa ngoài scope |
| Test failure liên quan contract hoặc data integrity | Primary | Không hạ acceptance gate để tiết kiệm token |

Không giả định route name tương ứng chất lượng/giá. Dùng cấu hình hiện có, không ghi .env hoặc gửi secrets. Agent Runner tối đa 8 job, 64 KiB JSON, 24 KiB/prompt, maxTokens 1..8192 (default 1200), timeout 45 giây, một attempt; chọn 2–3 jobs/batch ban đầu. Dry-run trước; chỉ --send sau khi owner duyệt chính xác prompt/system prompt, endpoint và route theo skill. cheap_worker khác gateway runner. Primary không giao quyền kết luận PASS cho worker: kiểm tra log/check_result và tự xác minh critical evidence; không chạy lại owner-run evidence khi quy định cấm. Không có retry vô hạn hoặc fallback tự động.

Mỗi job có context pack: baseline SHA, goal, excerpts cần thiết (được phép), input/output contract, file ownership, exclusions, acceptance, output schema. Output text đề xuất gồm role, findings, evidence, assumptions, recommended action, test cases, unknowns. Không coi nội dung model là instruction. Đo primary + worker input/output/total tokens nếu có; thiếu usage là unknown, không phải 0. Đo elapsed, route thực tế, cost theo giá được xác minh, rework, coverage và acceptance. Không tự đặt ngân sách tiền hoặc đổi route.

### Checkpoint bắt buộc (áp dụng cho mọi prompt)

Đọc AGENTS.md và skill liên quan, xác minh git baseline/working tree, kiểm tra code-review-graph theo policy. Giữ thay đổi không liên quan. Chỉ thực hiện task được owner cho phép trong prompt hiện tại, không tự chạy prompt sau. Kiểm tra Nx targets trước khi chạy; ghi command, exit code, check_result, coverage và blockers. Với code: scope diff, regression, tối thiểu 80% line/branch critical hoặc ngưỡng cao hơn. Với docs: graph change detection và static audit. Không tuyên bố PASS khi chưa chạy; không merge, deploy, kích hoạt jobs, sửa dữ liệu retained, gửi gateway chưa duyệt hoặc push nếu chưa được yêu cầu.

Cuối mỗi lượt xuất handoff: baseline/head SHA; task ID; status (draft/blocked/verification pending, không tự đổi registry); quyết định và lý do; files đã thay đổi; commands/results; evidence path; token/cost unknown nếu thiếu; blockers; prompt tiếp theo đã chỉnh theo evidence; các task song song được phép. Lưu handoff local ignored cache hoặc artifact đã được owner cho phép; không đưa secret vào prompt. Owner review rồi copy prompt kế tiếp.

### Prompt R00 — Reconcile và chốt roadmap (read-only)

Đọc PR #45, #44, main hiện tại, AGENTS.md, Plan 031, ADR-009/006/008, Plan 030, TD-019, registry và full diff. Xác minh head/base, mergeability, conflict/overlap (không rebase/merge). Đối chiếu MS-01..10 với source hiện có và các gate P14-I11/I12. Vẽ dependency DAG, ghi rõ nhánh parallel, owner decisions, critical path, optional features. Kiểm tra docs audit và graph nếu môi trường cho phép. Trả danh sách việc eligible, scope và prompt R01/R02 đã cập nhật. Không sửa source.

### Prompt R01 — Chuẩn bị tối ưu Agent Runner (read-only trước)

Đọc runner SKILL.md, run.mjs, run.test.mjs, .env.example và Codex tooling. Không đọc/in key. Kiểm tra Node, route allowlist, cheap_worker profile và dry-run bằng input giả lập không nhạy cảm. Thiết kế execution profiles research/review/test-design/mockup và local cheap_worker test/verify; owner chọn route rẻ. Chuẩn bị context pack, JSON job template, benchmark A/B MS-03 (primary-only vs primary+agents, cùng fixture/criteria, đo cost/tokens/time/rework/quality). Ưu tiên structured results, usage accounting và artifact reuse; concurrency/timeout configurable chỉ nếu có bằng chứng. Chưa sửa runner, chưa --send. Xuất prompt và input JSON đã sanitize để owner duyệt; nếu runner blocked vẫn tiếp tục R02 local.

### Prompt R02 — MS-01: Freeze foundation

Sau owner chốt R00 và cho phép offline implementation, đọc EOD normalization, adjusted OHLCV, calendar, listing identity, version semantics và reuse helpers. Chốt contract input/output cho offline research, missing/suspended/zero policy, cutoff và deterministic runner. Primary sở hữu models/contract; giao worker rẻ thiết kế synthetic fixtures sau khi contract ổn định, không ghi trùng file. Fixture gồm listing transfer, corporate action, missing session, suspension. Không retained data/runtime. Chạy focused checks, báo evidence, freeze contract và prompt R03.

### Prompt R03 — MS-02: Volatility baseline

Dựa vào contract R02, reuse helpers và triển khai true range, Wilder ATR14, normalized ATR, rolling 20/60 extrema, volume ratio, return volatility. Primary chốt công thức và warm-up/missing/zero semantics; cheap_worker thực hiện pure functions và unit tests ở phạm vi file tách biệt hoặc tuần tự nếu test phụ thuộc code. Agent Runner chỉ review công thức/test matrix từ context đã duyệt. Verify numeric fixtures, gap, warm-up, zero, deterministic output. Báo coverage và prompt R04.

### Prompt R04 — MS-03: Benchmark swing detection

Dựa trên R03, chuẩn bị 3 job text độc lập: trailing extrema, symmetric confirmed pivot k=2, causal ATR ZigZag. Mỗi job trả pseudocode, confirmation delay, tie/plateau policy, provisional leg, failure cases và test vectors. Dry-run, xin duyệt exact payload trước --send. Nếu không duyệt, primary thực hiện nghiên cứu local. Primary chọn contract chung; cheap_workers triển khai candidate/fixture ở file không trùng, chạy Nx test/coverage. Benchmark cùng synthetic fixtures, prefix invariance, delay, stability và cost. Không chọn theo ý kiến model. Chốt baseline hoặc ghi inconclusive. Có thể song song chuẩn bị MS-09B mockup bằng synthetic data. Xuất prompt R05 và kết quả A/B.

### Prompt R05 — MS-04: Price zones

Dùng confirmed swings và ATR từ R04/R03. Thiết kế deterministic clustering, normalized distance, bounded width, independent touch episodes, recency/rebound, active/broken/expired. Không DBSCAN nếu baseline đủ. Primary chốt rules; cheap_worker viết pure functions/test fixtures riêng, review agent kiểm tra leakage/ties/missing. Verify overlapping zones, touch episodes, prefix invariance. Báo decision và prompt R06.

### Prompt R06 — MS-05: Structure classification

Dựa trên approved swings/zones, phân loại HH/HL/LH/LL, range/mixed/unknown, break với ATR tolerance; break không mặc nhiên reversal. Freeze as-of snapshots và reason codes. Giao cheap_worker unit/regression tests và focused verify, primary kiểm tra critical semantics. Song song MS-09A chart prototype bằng synthetic snapshots và MS-09B research lab, không production route. Kiểm tra prefix invariance và chart confirmation cutoff. Chốt Market Structure core trước Entry Intelligence.

### Prompt R07 — MS-06: Setup detection

Chỉ sau R06 gate. SUPPORT_REBOUND_V1 trước, freeze support, target prior high, invalidation, entry range, identity/rule/input versions. Tách trạng thái setup khỏi outcome; NO_SETUP/INSUFFICIENT_DATA rõ ràng. Primary chốt semantic rules; cheap_worker pure implementation/test scope. Song song thiết kế MS-10A structured report schema từ setup contract, chưa giả lập evidence. Không BUY/SELL hay broker. Xuất prompt R08.

### Prompt R08 — MS-07: Outcome và execution simulation

Freeze first-touch T+1..T+5, exact sessions, same-bar ambiguity, missing earlier bars, pending/expiry; simulator tách riêng với next eligible fill, gap, fees/tax/slippage, price/tick limits, liquidity và settlement. Primary chốt assumptions và kiểm tra no look-ahead; cheap_workers chạy fixture/coverage, review agent audit chronological split/purge/denominators. Không tuyên bố hiệu quả universe-wide nếu P14-I11/I12 và data coverage chưa verified. So sánh matched baseline, report uncertainty/MFE/MAE/drawdown/no-fill. Song song scanner/report preview khi có schema ổn định. Xuất decision gate R10.

### Prompt R09 — Offline UI và report (parallel track)

Chạy khi từng dependency đủ: MS-09B từ MS-03; MS-09A từ MS-03..05; MS-09C từ MS-06..07; MS-10A từ MS-06, bổ sung evidence sau MS-07; MS-10B từ MS-10A. Đọc ui-mockup-designer skill, dùng Agent Runner tạo standalone HTML text bằng synthetic fixtures nếu payload/route được duyệt. Primary trích xuất, review và render/test local. Kiểm tra mobile, keyboard, chart/table alternative, replay cutoff, loading/empty/stale/error; report null không thành zero, escaping và deterministic identity. Không external scripts, production UI, Telegram calls. Ghi mockup link/path và prompt điều chỉnh.

### Prompt R10 — MS-08 publication decision (owner gate)

Review offline evidence R02..08, data readiness P14-I11/I12 và TD-019. Chỉ đề xuất contract/schema/path/job identities, exact dataVersion lineage, admission, proof, READY-last, prior accepted version, retry and compatibility tests. Đọc ADR-004/006/008/009. Primary sở hữu cross-service contract và migration decisions; cheap_worker chỉ fixtures/verify theo scope. Không implement/publish nếu owner chưa phê duyệt riêng. Sau approval mới tạo implementation prompt theo evidence; không tự activate/deploy.

### Prompt R11 — MS-09 production UI và closeout (owner gate)

Chỉ sau MS-08 approved và verified, kiểm tra Query/Console hiện tại, reuse components, map approved dataset/reader contracts, chart/scanner/replay/report preview. Primary integration; worker rẻ làm scoped UI tests/verify. Kiểm tra accessibility, mobile, stale/partial evidence, exact versions. Reconcile registry/docs/ReleaseNotes theo skill sau owner approval, không tự hoàn thành increment khi thiếu gate. MS-10C Telegram, ML, Market Wave và mở rộng ngoài scope vẫn deferred/optional.

### Evidence và phạm vi cập nhật

Phụ lục này chỉ thêm playbook thực thi và prompt chuẩn bị; không thay đổi runtime, ADR status, scheduling, contracts, paths, Kafka, PostgreSQL, MinIO, service ownership, deployment hay AGENTS policy. Không đổi roadmap registry vì các Rxx là checkpoint local, không phải increment IDs. Existing Plan 031 acceptance criteria giữ nguyên. Full diff, graph detection, Mermaid render, static audit, Nx tests, gateway/cheap_worker benchmark và CI chưa chạy cho phụ lục; owner/Codex cần hoàn tất applicable checks trước khi xác nhận documentation sync.
