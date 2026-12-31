# MSI experiments and fixture delivery

The following text preserves the recorded bounded implementation and fixture results from historical Plan 031. Use the checkpoint and verification documents for present review status and gate ownership.

### Bounded delivery by checkpoint

The first owner-approved synthetic-only implementation covers MSI-03 through
MSI-06. Analyzer now has the [offline input contract](../../../../apps/analyzer/app/market_structure/contract.py),
[calendar and listing resolver](../../../../apps/analyzer/app/market_structure/calendar.py),
[EOD adapter](../../../../apps/analyzer/app/market_structure/eod_adapter.py), and
[synthetic fixture library](../../../../apps/analyzer/tests/ms_fixtures.py).
The path consumes materialized fixture rows, an explicit cutoff, pinned EOD
versions and dated calendar/listing evidence. It preserves raw and adjusted
prices separately and distinguishes a valid zero-volume bar from missing EOD
and confirmed no-trade. Calendar gaps and unavailable vintages remain visible.
MSI-08 joins these components through the
[offline runner](../../../../apps/analyzer/app/market_structure/offline_runner.py).
The runner verifies the fixture digest against the materialized records it
consumes and produces a stable run ID from the pinned manifest and as-of
cutoff. It has no production entry point.

The [December cutover fixture](../../../../apps/analyzer/tests/test_ms_foundation.py)
uses a fictitious instrument and the dates in the
[VNX notice](https://vnx.vn/vi/thong-tin-tu-sgdck/VNX_QLHD/10005126).
It models the last HNX session on 2026-12-23, the two confirmed interruption
days on December 24–25, the weekend, and the first HOSE session on December 28. The two partitions retain separate EOD versions and share one instrument
identity. The integration checks cover replay at earlier cutoffs, missing
first-day HOSE EOD, and a request that still targets HNX after transfer.
Actual instrument coverage and historical EOD admission remain owned by Plan
030 (P14-I11 and P14-I12).

The offline runner now supplies aligned inputs for
[MSI-09 volatility](../../../../apps/analyzer/app/market_structure/volatility.py),
[MSI-10 trailing extrema](../../../../apps/analyzer/app/market_structure/trailing_extrema.py)
and [MSI-11 confirmed pivots](../../../../apps/analyzer/app/market_structure/pivots.py).
Calculations use adjusted prices and exact EOD versions. Confirmed closures
and interruptions add no bars. Missing or uncertain expected sessions break
windows, as does a change in adjustment basis. Candidate availability incorporates
the session and listing evidence used to form the window.

Volatility uses Wilder ATR14, inclusive 20/60-bar extrema, the mean volume of
the preceding 20 bars, and unannualized sample volatility over 20 simple
returns. Trailing extrema use a strict comparison with a research default
window of three bars. Symmetric pivots use a research default of two bars on
either side and retain the earliest eligible point on a plateau.
[MSI-12 ATR ZigZag](../../../../apps/analyzer/app/market_structure/zigzag.py)
adds a third offline candidate. It freezes the reversal distance at
`2 × ATR14` on each provisional adjusted high or low and confirms only
when a later adjusted close reaches that distance. Equal extremes keep their
first date. A missing expected session resets the candidate and ATR warm-up.
The final open extreme stays provisional. The multiplier is a research
default. [MSI-13](../../../../apps/analyzer/app/market_structure/swings.py) compares
the three candidates at identical pinned cutoffs.

#### MSI-13 synthetic benchmark

Confirmation delay counts valid bars between the pivot and its confirmation
within one segment. Stability compares the full previously confirmed facts
and source versions against the later replay. The
[benchmark fixtures](../../../../apps/analyzer/tests/test_ms_swing_selection.py)
cover four scenarios with 162 cutoffs and no live data.

| Scenario             | Trailing extrema                            | Confirmed pivots                           | ATR ZigZag                                 |
| -------------------- | ------------------------------------------- | ------------------------------------------ | ------------------------------------------ |
| Turns                | 10 candidates, median delay 0               | 4 candidates, median delay 2               | 5 candidates, median delay 1               |
| Plateau              | 11 candidates, median delay 0               | 3 candidates, median delay 2               | 4 candidates, median delay 2               |
| Halt and missing EOD | 17 candidates, median delay 0               | 8 candidates, median delay 2               | 6 candidates, median delay 2               |
| Late EOD             | 21 candidates, median delay 0, 0 mismatches | 8 candidates, median delay 2, 0 mismatches | 9 candidates, median delay 2, 9 mismatches |

All candidates were reproducible at each fixed final snapshot and passed the
confirmation visibility and lineage checks. The late-EOD fixture exposes a
different failure: ATR ZigZag loses an earlier confirmed high after the late
bar reconnects the segment used by recursive ATR. Treat that evidence as a
blocker to selecting ZigZag under the current replay requirement.

**G1a offline baseline for MSI-14.** The owner selected symmetric confirmed
pivots with `k=2` for offline zone construction. The selection uses their
fixed two-bar delay and stable outputs in these fixtures. Trailing extrema
remain available for the earlier breakout role. The empirical and production
gates still require evidence from approved historical data.

#### MSI-14 offline price zones

[Analyzer](../../../../apps/analyzer/app/market_structure/zones.py) seeds support
from confirmed lows and resistance from confirmed highs. The initial research
band stays centered on its first pivot, with half-width `0.5 × ATR14` at that
pivot. Later same-kind pivots on a compatible price basis join the closest
eligible active band using the smaller of the two pivot ATRs. Creation order
breaks ties. Changing the adjustment basis isolates earlier bands.

Only eligible bars observed after zone activation can count as touches.
Consecutive overlaps form one episode. Missing or unresolved EOD breaks an
episode. Known non-trading days do not consume the expiry counter. The first
favorable exit from a contiguous episode measures rebound from the band edge
relative to the ATR14 available at the start of that episode. An adverse close
breaks the band. A band expires after 20 eligible observed bars without
contact by default. These defaults are for offline research. Snapshots carry
their reference price version and exact EOD lineage.

[Focused tests](../../../../apps/analyzer/tests/test_ms_zones.py) cover bounded
overlap, deterministic ties, touch and rebound, break and expiry, late data,
cutoff isolation, unavailable ATR, and changes to the adjustment basis.

#### MSI-15 offline structure classification

[Analyzer](../../../../apps/analyzer/app/market_structure/classification.py) compares
the latest two confirmed highs and the latest two confirmed lows within the
latest valid EOD segment, using symmetric pivots with `k=2`. A pair is equal
within `0.25 × ATR14` of its earlier pivot in either direction, inclusive.
The ATR must already be available when the second pivot is confirmed. This
tolerance is an offline research default.

Higher highs and higher lows establish `UPTREND`. Lower highs and lower lows
establish `DOWNTREND`. Equal highs and equal lows establish `RANGE`.
Other combinations are `MIXED`. Missing comparable swings or missing
reference ATR produce `UNKNOWN` with separate reason codes.

The latest confirmed swing records a break if a lower low breaks a preceding
uptrend or a higher high breaks a preceding downtrend. The other swing pair
must also establish the new direction before the classifier reports an
opposite trend. Results include the cutoff, comparison anchors, consecutive
higher-high and higher-low counts, and EOD lineage. MSI-16 owns zone distances
and the combined snapshot.

[Focused tests](../../../../apps/analyzer/tests/test_ms_classification.py) cover
noisy ranges, exact equality, unavailable ATR, confirmation time, both break
directions, gap isolation and replay of a pinned prefix.

#### MSI-16 offline structure snapshot

[Analyzer](../../../../apps/analyzer/app/market_structure/snapshot.py) composes the
pinned research run ID, exact cutoff and EOD session state with confirmed swings,
ATR14, structure classification and break context, and price zones. The
immutable snapshot carries the exact EOD versions used by those components.

For each side, choose the nearest active band on the same adjusted price basis
and divide the price gap from the cutoff close to its nearest edge by the
cutoff bar's ATR14. A close inside the band has zero distance. A support band
entirely above the close or a resistance band entirely below it is ineligible.
Equal gaps prefer the closest center, then the older band, then the lower center.
An absent exact-date bar, unusable ATR14, or absent eligible band yields a null
distance. Previously confirmed evidence can still be shown with the explicit
cutoff session state. This snapshot is an offline Analyzer value.

[Focused tests](../../../../apps/analyzer/tests/test_ms_structure_snapshot.py)
replay all cutoffs in four pinned synthetic scenarios and compare them against
inputs with future EOD rows removed. They cover missing and pending EOD, known
non-trading sessions, ATR warm-up, price basis, and band choice.

#### MSI-18 offline entry research contract

[Setup and outcome types](../../../../apps/analyzer/app/entry_setups/models.py) keep
setup decisions, first-touch outcomes and execution results distinct. An issued
long setup freezes the pattern date, issuance cutoff, rule, adjusted price
levels, calendar revision, pinned EOD versions and research run. Its ID includes
the frozen levels and inputs. Entry boundaries require positive
`invalidation < entry_low <= entry_high < target`.

[Contract helpers](../../../../apps/analyzer/app/entry_setups/contract.py) take the five
exact exchange trading dates from the pinned calendar for T+1 through T+5.
Outcome observation carries an independent cutoff and evidence versions.
`PENDING`, `WAITING_FOR_EOD`, and `AMBIGUOUS` preserve distinct meanings.
Execution uses raw prices and versioned conversion evidence available at the
observation cutoff. A missing raw bar or unavailable conversion yields
`INSUFFICIENT_EVIDENCE`. Fee, tax, slippage, settlement and market rules are
version references. MSI-19, MSI-20 and MSI-21 own the respective algorithms.

[Local test vectors](../../../../apps/analyzer/tests/test_ms_entry_contract.py)
cover issuance identity, invalid levels, missing exact EOD, frozen horizon,
and missing, incompatible or late execution evidence.

#### MSI-19 offline support rebound

[`SUPPORT_REBOUND_V1`](../../../../apps/analyzer/app/entry_setups/support_rebound.py)
evaluates a low on the date it becomes confirmed. The low must be inside an
active support zone known by the end of the calendar date before the pivot.
The same zone must still be active at issuance on a compatible price basis.

The initial offline recovery threshold is the upper support edge plus
`0.25 × ATR14` at the confirmation cutoff. A qualifying close establishes the
upper end of the entry range, and the recovery threshold establishes its lower
end. The target is the latest eligible high confirmed before the pivot date,
in the same EOD segment. Invalidation is the lower of the support edge and
pivot price. The rule rejects invalid level ordering and freezes the exact
price and source evidence through the MSI-18 contract.

A close below recovery yields `WATCHING` on that confirmation date. V1
evaluates each newly confirmed low on its confirmation date. A later cutoff
needs a newly confirmed low to issue a setup. Missing exact-cutoff EOD or
required ATR yields `INSUFFICIENT_DATA`. [Test vectors](../../../../apps/analyzer/tests/test_ms_support_rebound.py)
cover an older zone, the cutoff, explicit rejection reasons, and replay.

#### MSI-20 offline first-touch outcomes

[Analyzer](../../../../apps/analyzer/app/entry_setups/evaluator.py) reads the five
trading dates frozen by MSI-18 in order. A bar reaches the target when its
adjusted high meets or exceeds the target. It reaches invalidation when its
adjusted low meets or falls below invalidation. The first bar to reach
either level resolves the outcome. A bar reaching both yields `AMBIGUOUS`.

A future or not-yet-due session yields `PENDING`. Missing, invalid or
incompatible EOD at an earlier required session yields `WAITING_FOR_EOD`
before examining later touches. A confirmed no-trade session counts in the
exchange horizon without a touch. Expiry requires evidence through T+5.
The result records the exact observation cutoff and consulted EOD versions.
Intrabar ordering, fill-based excursions and net returns remain outside the
first-touch rule. [Focused tests](../../../../apps/analyzer/tests/test_ms_first_touch.py)
cover touch ordering, ambiguity, late and missing data, and expiry.

#### MSI-22 offline structured report

[The report builder](../../../../apps/analyzer/app/entry_setups/report.py) combines
the setup decision, a cutoff-bound structure snapshot, and available first-touch
evidence. The report keeps setup state, outcome state and freshness distinct
and carries price units, reasons and input lineage. Missing values remain null.
Report identity follows the event and evidence at cutoff across render times.
[Test vectors](../../../../apps/analyzer/tests/test_ms_report.py) exercise report
identity, missing evidence and mismatched setup or outcome scope.

#### MSI-23 offline report preview

[The renderer](../../../../apps/analyzer/app/entry_setups/report_renderer.py)
formats the structured report for plain-text or Telegram HTML copy. Both
formats preserve the cutoff, setup levels, price units, freshness, reasons,
and any first-touch outcome. Missing and same-bar ambiguous evidence remain
explicit. The HTML preview escapes dynamic values. The renderer does not
deliver messages. [Test vectors](../../../../apps/analyzer/tests/test_ms_report_renderer.py)
cover deterministic previews, special characters and bounded output.

#### MSI-24 offline chart prototype

The standalone chart in the ignored research workspace shows cutoff replay,
confirmed swings, structure, support and resistance, and synthetic setup
levels. The accessible table exposes the same observed dates and values as
the chart. The prototype carries explicit fixture and data availability states.

#### MSI-25 offline scanner prototype

The standalone scanner in the ignored research workspace uses synthetic setup
fixtures. Users can filter and sort by exchange, liquidity, strategy, setup
state, freshness and reward/risk, then open a setup detail panel. Missing
values and mock outcomes are labeled. The prototype runs offline.

#### MSI-26 synthetic first-touch benchmark

The owner approved the first-touch fixture scope. MSI-19, MSI-20 and the
MSI-07 synthetic data audit apply to this run. MSI-21 remains a prerequisite
for execution comparisons.

[The benchmark](../../../../apps/analyzer/app/entry_setups/benchmark.py) compares
Support Rebound selection, a three-bar trailing-low baseline and an
unconditional baseline over the same eligible anchors and five-session horizon.
All comparison arms use frozen adjusted barriers at the cutoff close plus
`2 × ATR14` for target and minus `1 × ATR14` for invalidation. The report
also retains each selected Support Rebound setup's native outcome.

The development and holdout anchors use a chronological boundary. A
development window that reaches holdout is purged. Development outcomes only
use evidence available before holdout starts. The horizon uses calendar dates
already published at issuance. The report keeps missing input, unknown
horizon, purged windows and each first-touch status distinct.

[Synthetic vectors](../../../../apps/analyzer/tests/test_ms_benchmark.py) cover
replay, delayed data, closed sessions and expiry. The fixture has 11 eligible
anchors across the two splits and one mature Support Rebound setup, which
expires. The benchmark records `INCONCLUSIVE_SYNTHETIC_ONLY`. Population
coverage, model fitting, fill-based metrics and cost sensitivity require
additional data and scope.

#### MSI-27 synthetic offline integration

[The offline pipeline](../../../../apps/analyzer/app/entry_setups/offline_pipeline.py)
evaluates Support Rebound at an issuance cutoff and builds the structure,
first-touch result and report at a separate observation cutoff. A setup
retains its issuance identity and EOD lineage when observation advances.
The result preserves the five dates known at issuance, or records an
unknown horizon when fewer dates are available. It exposes confirmed pivots
and the two comparison swing candidates from the same observed run.

The [end-to-end vectors](../../../../apps/analyzer/tests/test_ms_offline_e2e.py)
exercise report and preview identity, cutoff isolation, missing and ambiguous
evidence, and agreement with the MSI-26 native setup outcome. The standalone
integration page in ignored research scratch renders actual pipeline outputs
from the synthetic fixture in the scanner, chart and report views.

| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| MSI-03–08 | Freeze EOD units, adjusted OHLCV, calendar, listing identity, missing/suspended session policy and input versions; deterministic offline runner and synthetic fixtures. | 2–3 days |
| MSI-09 | True range max(H-L, abs(H-prevClose), abs(L-prevClose)); Wilder ATR14, ATR/close, rolling highs/lows 20/60, volume ratio, return volatility. Explicit warm-up and missing/zero handling. | 1–2 days |
| MSI-10–13 | Compare trailing extrema, symmetric pivots (initial k=2 each side) and causal ATR ZigZag. Confirm only after right window, deterministic plateau ties, alternating swing policy and provisional last leg. | 3–4 days |
| MSI-14 | ATR-normalized pivot clustering with deterministic ordering and bounded width; independent touch episodes, recency, rebound magnitude, active/broken/expired zones. Compare DBSCAN only if baseline inadequate. | 3–5 days |
| MSI-15–16 | HH/HL, LH/LL, range, mixed/unknown and structure breaks with ATR tolerance. A break requires further evidence to establish a reversal. Freeze as-of snapshots and reasons. | 2–3 days |
| MSI-18–19 | SUPPORT_REBOUND_V1 first; compare TREND_PULLBACK_V1 and RESISTANCE_BREAKOUT_V1 later. Freeze known support, prior high target, invalidation, entry range and versions. | 3–5 days |
| MSI-20–21 | First-touch T+1..T+X (initial X=5) and separately gated execution simulation. Cover next eligible fill, gaps, fees/tax/slippage, tick/price limits, liquidity and settlement. Report no-fill, ambiguity, missing bars, expiry, MFE/MAE, expectancy and drawdown where applicable. | 4–6 days |
| MSI-28–33 | Separate approval for canonical dataset identity, schema, proof, admission, retries and reader compatibility. | 5–8 days |
| MSI-34–39 | Separate approval for Query Service and Console chart overlays, as-of replay, reasons, coverage and historical evidence. | 3–5 days |

These original grouped estimates total 26–41 person-days and are provisional.
Use the v3 cross-reference for checkpoint dependencies and re-estimation.
Market Wave can proceed independently after approval. Logistic regression and
Markov follow empirical baselines. DCA, intraday and automated orders are excluded.
