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

### Existing plan coverage and remaining work

The [canonical registry](roadmap/implementation-increments.md) owns scheduling.
[Plan 032](032-indicators-correctness-scale-and-query.md) owns the P15 work.

| Existing owner                                                                                                                                                                | Work it already owns                                                                                                                                                           | How Plan 031 uses it                                                                                                                                                                                                                                            |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Plan 030, P14-I11 and P14-I12](030-static-graph-dispatch-planner.md#eod-listing-history-follow-up)                                                                           | VSDC listing history and dated resolution (I11, `verification_pending`), followed by listing-aware historical EOD admission (I12, `pending`).                                  | Reuse listing evidence and admitted EOD for the applicable historical scope. Validate date, listing and version coverage for each claim. Synthetic research uses its own fixtures.                                                                              |
| [Plan 032, P15-I1 through P15-I3](032-indicators-correctness-scale-and-query.md#implementation-increments)                                                                    | Indicator replay parity and baseline (I1, `in_progress`), same-symbol backfill efficiency (I2, `pending`), and version-aware Query Service cache (I3, `verification_pending`). | Reuse approved causal features when needed. Keep Indicator replay, grouped writes and generic Query cache in Plan 032. MSI-09 owns missing volatility features, and MSI-34–39 own dataset-specific reads and presentation. The fixture API uses its own reader. |
| [Plan 007, P5-I4](007-portable-docker-deployment.md#track-b-single-host-docker)                                                                                               | Track B Compose stack and target qualification (`verification_pending`).                                                                                                       | Reuse the isolated Compose harness for a Track B rollout. The offline track has no deployment prerequisite.                                                                                                                                                     |
| [Plan 030, P14-I10](030-static-graph-dispatch-planner.md#p14-i10--output-metadata-registration-and-execution-watchdog) and [ADR-008](../adr/008-postgres-output-readiness.md) | PostgreSQL proof and READY protocol, with I10 completion scoped to the approved session.                                                                                       | MSI-28–33 cover the publication changes, and MSI-42 must demonstrate integration and eligible READY for its own outputs using the existing protocol.                                                                                                            |
| [TD-019](../technical-debt/019-historical-recalculation-and-outcome-invalidation.md)                                                                                          | Open historical correction and outcome invalidation policy.                                                                                                                    | Resolve the policy for the proposed publication scope before enabling corrected historical outputs.                                                                                                                                                             |

The remaining Plan 031 proposal consists of the point-in-time input adapter and
missing structure features, causal swings, price zones, structure snapshots,
entry setups, first-touch evaluation, and optional simulation.
New dataset publication, dataset-specific Query/Console views, and reporting
have separate owner gates. The
[v3 work item cross-reference](#v3-work-item-cross-reference) maps the
proposal IDs to these areas and to existing owners.

### V3 work item cross-reference

Reconciled the 50 MSI and 12 OW IDs in the supplied
`omni-final-plan-review-v3.md` and `omni-final-plan-prompts-v3.json`
against main at `2f6fd99d4117224411433231decbed40c059532c`. Ranges are
inclusive. Use the MSI IDs in this cross-reference for current dependency
views, prompts and handoffs. When the owner approves scheduling a checkpoint
as an increment, register it under the same MSI ID. See the
[delivery identifier convention](../governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans).

| V3 IDs    | Existing owner or proposed checkpoint                 | Disposition                                                                                                                                                                                                                                         |
| --------- | ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MSI-01    | Baseline reconciliation                               | Keep as a repeatable baseline check on the approved start SHA.                                                                                                                                                                                      |
| MSI-02    | Agent Runner tooling                                  | Defer benchmark from the implementation path. Any approved gateway work remains optional.                                                                                                                                                           |
| MSI-03–04 | Offline foundation, Indicator inputs under P15-I1     | Keep offline contract and EOD adapter. Reuse `prepare_eod_frame` only where its basis and units match, and use `cutoff_frame` with exact dates. Keep the Indicator replay baseline in P15-I1.                                                       |
| MSI-05    | Offline foundation, Plan 030 P14-I11/I12              | Keep the offline calendar/listing adapter. Reuse dated listing evidence when available. Timeline import and historical EOD admission stay with P14.                                                                                                 |
| MSI-06    | Offline foundation                                    | Keep synthetic fixture library.                                                                                                                                                                                                                     |
| MSI-07    | Offline foundation, Plan 030 P14-I11/I12, TD-019      | Keep the scoped coverage audit. Route provider and historical admission evidence to the existing gates.                                                                                                                                             |
| MSI-08    | Offline foundation                                    | Keep the offline foundation integration checkpoint.                                                                                                                                                                                                 |
| MSI-09    | Volatility, Plan 032 P15-I1/I2                        | Keep new volatility features. Remove duplicate Indicator replay and same-symbol grouped-write work from this scope.                                                                                                                                 |
| MSI-10–13 | Swing candidates and selection                        | Keep the three swing candidates and comparative selection. Freeze confirmation and tie rules using the same fixture baseline.                                                                                                                       |
| MSI-14    | Price zones                                           | Keep construction of deterministic confirmed zones.                                                                                                                                                                                                 |
| MSI-15–16 | Structure snapshot                                    | Keep swing-derived classification and combined structure snapshot. Zone-aware outputs belong to MSI-16.                                                                                                                                             |
| MSI-17    | Offline research visualization                        | Keep the offline Lab as an optional output.                                                                                                                                                                                                         |
| MSI-18–19 | Setup and outcome research                            | Keep separate setup and outcome contracts and the first setup rule. Freeze basis, barriers, issuance cutoff and lineage.                                                                                                                            |
| MSI-20    | Outcome research                                      | Keep first-touch evaluation with a separate observation cutoff and exact sessions.                                                                                                                                                                  |
| MSI-21    | Outcome research                                      | Defer execution simulation from the bounded first-touch path. Add it when the owner requires execution evidence.                                                                                                                                    |
| MSI-22–23 | Research reporting                                    | Keep structured report and preview as optional outputs. Delivery remains deferred.                                                                                                                                                                  |
| MSI-24–25 | Offline research visualization                        | Keep offline chart and scanner as optional outputs.                                                                                                                                                                                                 |
| MSI-26–27 | Plan 031 research verification                        | Keep bias/fixture evidence and offline integration. Require simulator and interactive prototype evidence only for the corresponding claims or deliverables.                                                                                         |
| MSI-28–29 | Publication design, ADR-004/008/009                   | Keep owner decision and shared contract freeze separate. Document supported replay and valid-empty behavior before allocating schema or paths.                                                                                                      |
| MSI-30–31 | Analyzer publication, P14-I10, shared publication     | Keep dataset-specific serialization and handlers. Reuse approved-input and worker completion helpers. P15-I2 owns generic grouped writes.                                                                                                           |
| MSI-32–33 | Platform publication, Plan 030 P14-I10/I12            | Keep job-specific admission and proof. Inspect `StaticDefinitionDependencies`, `JobDefinitionConfig`, `GraphWorkExpansion` and `OutputDeclarations`. Resolve P14-I12 overlap before boundary edits.                                                 |
| MSI-34–35 | Query integration, Plan 032 P15-I3                    | Keep the dataset reader and API. Evaluate cache reuse on an accepted source with matching immutable coordinates and exact analysis and EOD pins. The fixture API runs independently of P15-I3. Coordinate Query storage changes with the P15 owner. |
| MSI-36–39 | Console integration and reporting                     | Keep Console adapters and approved views. Confirm actual API contract and leave shared route wiring to MSI-40.                                                                                                                                      |
| MSI-40    | Runtime integration                                   | Keep single-owner integration on a pinned target baseline. Resolve only OW decisions that affect that target or its safety gate.                                                                                                                    |
| MSI-41    | Plan 007 P5-I4 harness and Plan 031 E2E               | Extend the existing Compose fixture with MS-specific inputs. Preserve matching base evidence and avoid a duplicate harness.                                                                                                                         |
| MSI-42–43 | Publication and reader acceptance, P14-I10 patterns   | Keep exact-version pipeline and fault scenarios for the new datasets. Reuse PostgreSQL/Kafka/MinIO harnesses and verify prior accepted bytes after failure.                                                                                         |
| MSI-44    | TD-019, Plan 030 P14-I12 and publication acceptance   | Keep MS-specific correction and replay scenarios. Historical EOD expansion stays with I12 and forward recompute/invalidation policy stays with TD-019.                                                                                              |
| MSI-45    | Console acceptance                                    | Keep browser, accessibility and replay checks. Confirm the browser runner before naming a command.                                                                                                                                                  |
| MSI-46–47 | Plan 031 pilot evidence, Plan 007/TD-011 existing ops | Keep pilot observations and a scoped performance baseline. Reuse existing telemetry first. Promote instrumentation changes only for a demonstrated evidence gap.                                                                                    |
| MSI-48–50 | Plan 031 closeout, Plan 007 if Track B, TD-020        | Keep rollout, documentation and owner review gates. Reuse target stack qualification and preserve session-based operations.                                                                                                                         |

| V3 ID | Existing owner or proposed checkpoint                                          | Decision                                                                                                                                             |
| ----- | ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| OW-01 | Plan 007 target runtime evidence                                               | Evaluate effective versions, image digests and exposure for the selected target. Treat a verified material exposure as its own remediation decision. |
| OW-02 | Plan 007 and existing Kafka compatibility checks                               | Evaluate broker and actual client compatibility. Keep relevant retry and recovery checks in MS E2E.                                                  |
| OW-03 | Separate Kafka lifecycle decision                                              | Evaluate patch or supported migration in isolation. Keep compatible target qualification independent of an optional broker replacement.              |
| OW-04 | Plan 007 and ADR-008 versioned storage                                         | Fix target digest/provenance before rollout. Evaluate maintenance and alternatives separately.                                                       |
| OW-05 | ADR-008 exact bytes/versioning, Plan 007 fixture                               | Evaluate alternative S3 storage only if selected. Prove version/byte parity and rollback.                                                            |
| OW-06 | Plan 007 PostgreSQL/pgAdmin target                                             | Evaluate actual version and reachability. Fix confirmed material exposure before affected rollout. PostgreSQL majors require a separate decision.    |
| OW-07 | Plan 032 P15-I3 and Query runtime                                              | Evaluate DuckDB and matching `httpfs` against a pinned P15-I3 baseline. Keep generic cache changes with P15-I3.                                      |
| OW-08 | Shared Parquet readers/writers and Plan 007 images                             | Evaluate the actual deployed wheels and cross-version parity. Defer a writer-format change.                                                          |
| OW-09 | Plan 007 fixture for selected upgrades                                         | Evaluate approved components independently. Combine only the selected deployment candidates in the final target test.                                |
| OW-10 | Per-component owner decision                                                   | Decide relevant changes independently and record explicit deferrals.                                                                                 |
| OW-11 | Separately approved dependency work                                            | Defer execution until the affected component, exact target and regression gates are approved. Re-pin affected evidence after changes.                |
| OW-12 | [Plan 007 P5-I4](007-portable-docker-deployment.md#track-b-single-host-docker) | Reuse the canonical verification queue and matching fixture evidence. Remaining coverage and owner review stay under P5-I4.                          |

Before turning the supplied prompts into implementation tickets, separate the
core first-touch gate from optional UI/report/simulation work. The current v3
dependency layers make MSI-21 a prerequisite of MSI-26 and optional prototypes
prerequisites of MSI-27. For MSI-42–45, require stable instrumentation only
where the scenario depends on it. Match shared-file locks to branch and source
revision, especially P14-I12 graph expansion, P15-I3 Query storage, and any
approved OW-11 dependency changes. An approval of this ownership map alone
does not authorize those changes.

Open scheduling decisions are the size and sequence of the offline slice,
whether to register a production slice after contract approval, and whether
any evaluated OW change merits separate dependency work. The proposed
algorithms, datasets and interfaces above have no dedicated canonical IDs yet.

### Bounded delivery by checkpoint

The first owner-approved synthetic-only implementation covers MSI-03 through
MSI-06. Analyzer now has the [offline input contract](../../apps/analyzer/app/market_structure/contract.py),
[calendar and listing resolver](../../apps/analyzer/app/market_structure/calendar.py),
[EOD adapter](../../apps/analyzer/app/market_structure/eod_adapter.py), and
[synthetic fixture library](../../apps/analyzer/tests/ms_fixtures.py).
The path consumes materialized fixture rows, an explicit cutoff, pinned EOD
versions and dated calendar/listing evidence. It preserves raw and adjusted
prices separately and distinguishes a valid zero-volume bar from missing EOD
and confirmed no-trade. Calendar gaps and unavailable vintages remain visible.
MSI-08 joins these components through the
[offline runner](../../apps/analyzer/app/market_structure/offline_runner.py).
The runner verifies the fixture digest against the materialized records it
consumes and produces a stable run ID from the pinned manifest and as-of
cutoff. It has no production entry point.

The [December cutover fixture](../../apps/analyzer/tests/test_ms_foundation.py)
uses a fictitious instrument and the dates in the
[VNX notice](https://vnx.vn/vi/thong-tin-tu-sgdck/VNX_QLHD/10005126).
It models the last HNX session on 2026-12-23, the two confirmed interruption
days on December 24–25, the weekend, and the first HOSE session on December 28. The two partitions retain separate EOD versions and share one instrument
identity. The integration checks cover replay at earlier cutoffs, missing
first-day HOSE EOD, and a request that still targets HNX after transfer.
Actual instrument coverage and historical EOD admission remain owned by Plan
030 (P14-I11 and P14-I12).

The offline runner now supplies aligned inputs for
[MSI-09 volatility](../../apps/analyzer/app/market_structure/volatility.py),
[MSI-10 trailing extrema](../../apps/analyzer/app/market_structure/trailing_extrema.py)
and [MSI-11 confirmed pivots](../../apps/analyzer/app/market_structure/pivots.py).
Calculations use adjusted prices and exact EOD versions. Confirmed closures
and interruptions add no bars. Missing or uncertain expected sessions break
windows, as does a change in adjustment basis. Candidate availability incorporates
the session and listing evidence used to form the window.

Volatility uses Wilder ATR14, inclusive 20/60-bar extrema, the mean volume of
the preceding 20 bars, and unannualized sample volatility over 20 simple
returns. Trailing extrema use a strict comparison with a research default
window of three bars. Symmetric pivots use a research default of two bars on
either side and retain the earliest eligible point on a plateau.
[MSI-12 ATR ZigZag](../../apps/analyzer/app/market_structure/zigzag.py)
adds a third offline candidate. It freezes the reversal distance at
`2 × ATR14` on each provisional adjusted high or low and confirms only
when a later adjusted close reaches that distance. Equal extremes keep their
first date. A missing expected session resets the candidate and ATR warm-up.
The final open extreme stays provisional. The multiplier is a research
default. [MSI-13](../../apps/analyzer/app/market_structure/swings.py) compares
the three candidates at identical pinned cutoffs.

#### MSI-13 synthetic benchmark

Confirmation delay counts valid bars between the pivot and its confirmation
within one segment. Stability compares the full previously confirmed facts
and source versions against the later replay. The
[benchmark fixtures](../../apps/analyzer/tests/test_ms_swing_selection.py)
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

[Analyzer](../../apps/analyzer/app/market_structure/zones.py) seeds support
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

[Focused tests](../../apps/analyzer/tests/test_ms_zones.py) cover bounded
overlap, deterministic ties, touch and rebound, break and expiry, late data,
cutoff isolation, unavailable ATR, and changes to the adjustment basis.

#### MSI-15 offline structure classification

[Analyzer](../../apps/analyzer/app/market_structure/classification.py) compares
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

[Focused tests](../../apps/analyzer/tests/test_ms_classification.py) cover
noisy ranges, exact equality, unavailable ATR, confirmation time, both break
directions, gap isolation and replay of a pinned prefix.

#### MSI-16 offline structure snapshot

[Analyzer](../../apps/analyzer/app/market_structure/snapshot.py) composes the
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

[Focused tests](../../apps/analyzer/tests/test_ms_structure_snapshot.py)
replay all cutoffs in four pinned synthetic scenarios and compare them against
inputs with future EOD rows removed. They cover missing and pending EOD, known
non-trading sessions, ATR warm-up, price basis, and band choice.

#### MSI-18 offline entry research contract

[Setup and outcome types](../../apps/analyzer/app/entry_setups/models.py) keep
setup decisions, first-touch outcomes and execution results distinct. An issued
long setup freezes the pattern date, issuance cutoff, rule, adjusted price
levels, calendar revision, pinned EOD versions and research run. Its ID includes
the frozen levels and inputs. Entry boundaries require positive
`invalidation < entry_low <= entry_high < target`.

[Contract helpers](../../apps/analyzer/app/entry_setups/contract.py) take the five
exact exchange trading dates from the pinned calendar for T+1 through T+5.
Outcome observation carries an independent cutoff and evidence versions.
`PENDING`, `WAITING_FOR_EOD`, and `AMBIGUOUS` preserve distinct meanings.
Execution uses raw prices and versioned conversion evidence available at the
observation cutoff. A missing raw bar or unavailable conversion yields
`INSUFFICIENT_EVIDENCE`. Fee, tax, slippage, settlement and market rules are
version references. MSI-19, MSI-20 and MSI-21 own the respective algorithms.

[Local test vectors](../../apps/analyzer/tests/test_ms_entry_contract.py)
cover issuance identity, invalid levels, missing exact EOD, frozen horizon,
and missing, incompatible or late execution evidence.

#### MSI-19 offline support rebound

[`SUPPORT_REBOUND_V1`](../../apps/analyzer/app/entry_setups/support_rebound.py)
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
required ATR yields `INSUFFICIENT_DATA`. [Test vectors](../../apps/analyzer/tests/test_ms_support_rebound.py)
cover an older zone, the cutoff, explicit rejection reasons, and replay.

#### MSI-20 offline first-touch outcomes

[Analyzer](../../apps/analyzer/app/entry_setups/evaluator.py) reads the five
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
first-touch rule. [Focused tests](../../apps/analyzer/tests/test_ms_first_touch.py)
cover touch ordering, ambiguity, late and missing data, and expiry.

#### MSI-22 offline structured report

[The report builder](../../apps/analyzer/app/entry_setups/report.py) combines
the setup decision, a cutoff-bound structure snapshot, and available first-touch
evidence. The report keeps setup state, outcome state and freshness distinct
and carries price units, reasons and input lineage. Missing values remain null.
Report identity follows the event and evidence at cutoff across render times.
[Test vectors](../../apps/analyzer/tests/test_ms_report.py) exercise report
identity, missing evidence and mismatched setup or outcome scope.

#### MSI-23 offline report preview

[The renderer](../../apps/analyzer/app/entry_setups/report_renderer.py)
formats the structured report for plain-text or Telegram HTML copy. Both
formats preserve the cutoff, setup levels, price units, freshness, reasons,
and any first-touch outcome. Missing and same-bar ambiguous evidence remain
explicit. The HTML preview escapes dynamic values. The renderer does not
deliver messages. [Test vectors](../../apps/analyzer/tests/test_ms_report_renderer.py)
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

[The benchmark](../../apps/analyzer/app/entry_setups/benchmark.py) compares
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

[Synthetic vectors](../../apps/analyzer/tests/test_ms_benchmark.py) cover
replay, delayed data, closed sessions and expiry. The fixture has 11 eligible
anchors across the two splits and one mature Support Rebound setup, which
expires. The benchmark records `INCONCLUSIVE_SYNTHETIC_ONLY`. Population
coverage, model fitting, fill-based metrics and cost sensitivity require
additional data and scope.

#### MSI-27 synthetic offline integration

[The offline pipeline](../../apps/analyzer/app/entry_setups/offline_pipeline.py)
evaluates Support Rebound at an issuance cutoff and builds the structure,
first-touch result and report at a separate observation cutoff. A setup
retains its issuance identity and EOD lineage when observation advances.
The result preserves the five dates known at issuance, or records an
unknown horizon when fewer dates are available. It exposes confirmed pivots
and the two comparison swing candidates from the same observed run.

The [end-to-end vectors](../../apps/analyzer/tests/test_ms_offline_e2e.py)
exercise report and preview identity, cutoff isolation, missing and ambiguous
evidence, and agreement with the MSI-26 native setup outcome. The standalone
integration page in ignored research scratch renders actual pipeline outputs
from the synthetic fixture in the scanner, chart and report views.

#### December 18 early alerts and indicator context

Add a research follow-up to the MSI-27 offline replay. An alert describes the
price approaching a known zone and gives the user context for a decision.
Support Rebound continues to own setup confirmation.

| Alert                  | Initial EOD trigger                                                                          | What to show                                                                                                                                         |
| ---------------------- | -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Đang tiếp cận hỗ trợ   | Adjusted close approaches a known active support band from above or enters it from above.    | Prior low, band edges, ATR distance, and evidence to watch for a rebound or a break below support.                                                   |
| Đang tiếp cận kháng cự | Adjusted close approaches a known active resistance band from below or enters it from below. | Prior high, band edges, ATR distance, and evidence to watch for rejection or a breakout. This gives users context for managing an existing position. |

Use an inclusive maximum distance of `0.5 × ATR14` from the facing band
edge. A close inside the band has zero distance. The threshold is a research
parameter. A new episode requires a prior close on the facing side and
progress toward the band. An active episode can retain a flat or retreating
observation while it stays near the same band. Known non-trading dates add
no observation. Unresolved data interrupts continuity. Use the band known
before the observation bar and visible at the
cutoff, with a compatible adjusted price basis. Record the side, cutoff,
zone reference, rule version and exact input versions. A close beyond the
far edge belongs to break evidence. Missing exact EOD or usable ATR yields
an unavailable alert evaluation. Report contiguous observations separately
from distinct approaches when measuring alert counts.

Describe both contact and the close. At support, use `Chạm hỗ trợ rồi bật lên`
when a bar touches the band and closes back above it, or the next close exits
upward after a close inside a band already known at that time. At resistance,
use `Chạm kháng cự rồi quay đầu giảm` for the symmetric case. A retreat
after proximity without contact uses `Quay lên trước khi chạm hỗ trợ` or
`Quay xuống trước khi chạm kháng cự`. A close through the far edge uses
`Đóng cửa dưới vùng hỗ trợ` or `Đóng cửa vượt vùng kháng cự`. These EOD
observations use the band known before the bar. Setup confirmation has its
own evidence and cutoff.

At EOD, inclusive overlap between adjusted high–low and the prior-known
band means `TOUCHED_THIS_SESSION`, even when the close stays outside. Use
`APPROACHING` only for a non-touching bar whose close moved toward the band.
An existing episode that stays near while the close flattens or retreats
uses `NEAR_ZONE`. Keep far-edge close-through as break evidence. Same-session
contact is visible as zero elapsed sessions. Lead time, estimate error, range
coverage and setup lead calculations use episodes with evidence of no contact
at issue, while missing issue evidence stays explicit.

**Indicator context.** Reuse [MA20 and MA50](../../apps/analyzer/app/calculations/indicators.py),
[Ichimoku comparison reasons](../../apps/analyzer/app/signals/strategy.py) and
[volume ratio](../../apps/analyzer/app/market_structure/volatility.py). Show
close relative to MA20/MA50, the direction of MA20 when comparable history is
available, close above/inside/below the cloud, Tenkan versus Kijun, and volume
relative to the mean of the prior 20 bars. Read the indicator values and
versions available at the same cutoff and adjusted basis. Use the same
point-in-time Ichimoku inputs as the existing strategy. Chikou remains
chart context. Missing or stale indicator values display as unavailable and
leave the price-based alert eligible. Prototype explanations name the
observed evidence and the scenario the user can watch.

**Estimated sessions to the zone.** Add a deterministic estimate to each
eligible EOD alert. Use the distance from the adjusted close to the facing
edge. For support, positive progress means the close moved down. For
resistance, it means the close moved up. Compute net progress per observed
trading interval using the closes available at cutoff. Include flat and
opposite-direction moves in that net progress. Keep the price basis consistent
and stop the lookback at an unresolved session or a change of basis.

- Use five close-to-close intervals for the initial pace and compare
  three- and ten-interval paces as research defaults. An interval starts
  and ends at a valid observed close. Known non-trading dates add no intervals.
- For a positive pace, use `ceil(distance / pace)` trading sessions. The
  fastest observed pace gives the earliest estimate. The slowest positive
  pace gives the latest estimate only when all scenario paces are available
  and positive. If a scenario pace is flat or points away from the band,
  leave the upper estimate unavailable.
- When the five-interval pace is unavailable or points flat or away, show
  the estimate as unavailable. When the close is inside the band, display
  `Đã chạm` with zero remaining sessions. Keep the outcome distinct from a
  close beyond the far edge, which belongs to break evidence.

Label the result as conditional on the pace continuing. Keep the method,
input lineage, observed distance, pace window lengths, estimate status and
nullable earliest/latest values in replay evidence. ATR14 still normalizes
the proximity trigger. The timing estimate measures arrival at the zone
from the alert cutoff. The setup first-touch window begins at setup confirmation
and uses its own target and stop levels.

**Replay and acceptance.** Show the alert and later setup on the same chart and
report with their individual cutoffs. Compare lead time to setup confirmation
where a setup follows. Report support rebounds and breaks separately from
resistance rejections and breakouts. Keep unresolved observations and misses
visible. Include fixtures for both sides, inside-band zero distance, a broken
or incompatible zone, missing ATR, missing or stale indicator context, and
replay before and after confirmation. Measure repeated proximity as a
single approach episode when contiguous. Include the feature/source/test
matrix and applicable Analyzer tests, lint and component coverage in the
implementation gate.

Evaluate elapsed trading sessions until the first observable zone touch.
Record insufficient observation and untouched alerts separately when
reporting estimate error and fast/slow range coverage. Fixtures cover both
directions, slow and fast arrival, zero distance, flat or reversed pace,
interruptions, a missing window and identical replay at a pinned cutoff.
The synthetic [replay measurement](../../apps/analyzer/app/entry_setups/alert_measurement.py)
freezes the estimate at episode start, counts same-session contact as zero,
and reports estimate error and range coverage with their sample counts.
Setup lead time requires an issued Support Rebound tied to the same zone.

**Parallel implementation.** Freeze the internal research input and output
shapes before assigning files. The alert core owns zone selection, proximity
and approach identity. The timing branch takes the zone side and distance
plus a cutoff-bound sequence of adjusted closes. Indicator context takes
the pinned Indicator and EOD versions. Each branch can use synthetic inputs
and own its unit tests. A separate replay lane can build the presentation
from the agreed fixture. One integration owner joins the three outputs in
the offline pipeline, supplies the replay with real fixture results and
runs the final cutoff, identity and evidence checks. Shared pipeline,
report and replay files each have one writer during integration.

**Later context and probability.** News is optional context after the EOD
prototype. Select a provider and freeze both publication and first-available
timestamps before adding a news reader. During replay, both must be at or
before cutoff. Preserve the source reference and exact input version.

Define the five-session direction label and the five-session first-touch
label separately before measuring either. Start with empirical frequencies
and denominators by side. On a chronological holdout, compare a price-zone
baseline with versions that add MA, Ichimoku or volume. Purge overlapping
evaluation windows across splits and report sample size and calibration.
Display modeled probabilities only after an eligible historical cohort
shows better calibration than the empirical baseline. Synthetic replay
provides fixture evidence for the alert and its explanations.

**Offline prototype.** The [alert replay](../../apps/analyzer/app/entry_setups/early_alerts.py)
groups contiguous observations by zone and preserves the setup decision at
each cutoff. Its [timing estimator](../../apps/analyzer/app/entry_setups/alert_timing.py)
returns conditional central and range values. The
[context adapter](../../apps/analyzer/app/entry_setups/alert_context.py)
accepts pinned Indicator samples and takes volume ratio from the existing
EOD snapshot. The standalone replay uses synthetic Analyzer results, with
synthetic MA20 samples where warm-up permits. Broader historical alert
measurement and Indicator dataset integration remain research follow-ups.

| Task      | Scope and acceptance                                                                                                                                                                                                                                                              | Estimate |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| MSI-03–08 | Freeze EOD units, adjusted OHLCV, calendar, listing identity, missing/suspended session policy and input versions; deterministic offline runner and synthetic fixtures.                                                                                                           | 2–3 days |
| MSI-09    | True range max(H-L, abs(H-prevClose), abs(L-prevClose)); Wilder ATR14, ATR/close, rolling highs/lows 20/60, volume ratio, return volatility. Explicit warm-up and missing/zero handling.                                                                                          | 1–2 days |
| MSI-10–13 | Compare trailing extrema, symmetric pivots (initial k=2 each side) and causal ATR ZigZag. Confirm only after right window, deterministic plateau ties, alternating swing policy and provisional last leg.                                                                         | 3–4 days |
| MSI-14    | ATR-normalized pivot clustering with deterministic ordering and bounded width; independent touch episodes, recency, rebound magnitude, active/broken/expired zones. Compare DBSCAN only if baseline inadequate.                                                                   | 3–5 days |
| MSI-15–16 | HH/HL, LH/LL, range, mixed/unknown and structure breaks with ATR tolerance. A break requires further evidence to establish a reversal. Freeze as-of snapshots and reasons.                                                                                                        | 2–3 days |
| MSI-18–19 | SUPPORT_REBOUND_V1 first; compare TREND_PULLBACK_V1 and RESISTANCE_BREAKOUT_V1 later. Freeze known support, prior high target, invalidation, entry range and versions.                                                                                                            | 3–5 days |
| MSI-20–21 | First-touch T+1..T+X (initial X=5) and separately gated execution simulation. Cover next eligible fill, gaps, fees/tax/slippage, tick/price limits, liquidity and settlement. Report no-fill, ambiguity, missing bars, expiry, MFE/MAE, expectancy and drawdown where applicable. | 4–6 days |
| MSI-28–33 | Separate approval for canonical dataset identity, schema, proof, admission, retries and reader compatibility.                                                                                                                                                                     | 5–8 days |
| MSI-34–39 | Separate approval for Query Service and Console chart overlays, as-of replay, reasons, coverage and historical evidence.                                                                                                                                                          | 3–5 days |

These original grouped estimates total 26–41 person-days and are provisional.
Use the v3 cross-reference for checkpoint dependencies and re-estimation.
Market Wave can proceed independently after approval. Logistic regression and
Markov follow empirical baselines. DCA, intraday and automated orders are excluded.

### Console and report delivery amendment

All tasks remain proposed and unscheduled. Offline research visualization,
production UI and reporting have separate checkpoints. Estimates
above exclude additional UI prototype and reporting effort; re-estimate after
inspection of existing Console components and contracts.

| Task              | Deliverable and acceptance                                                                                                                                                        | Dependency                                                                                                       |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| MSI-24 / MSI-37   | Market Structure Chart with adjusted/raw price basis and units, confirmed swings, zones, structure states, entry/target/invalidation overlays, accessible table and as-of cutoff. | Offline snapshot and setup contract for MSI-24. Frozen API client and chart prototype for MSI-37.                |
| MSI-17 / MSI-39   | Offline Research Lab and later production replay. Compare swing candidates with versioned runs, confirmation delay, prefix invariance, sample counts and outcomes as available.   | Start after MSI-13; add snapshot and evaluation results as available. Production replay consumes the frozen API. |
| MSI-25 / MSI-38   | Entry Scanner with exchange, liquidity, status, strategy, freshness and risk/reward filters, explainable sorting and drill-down.                                                  | Setup contract for offline fixtures. Frozen API client and scanner prototype for production.                     |
| MSI-22            | Channel-neutral report with explicit units, as-of date, instrument, setup ID/status, lineage, barriers, reasons and evidence states.                                              | Setup contract, then outcome evidence when available.                                                            |
| MSI-23 / MSI-39   | Compact plain text and Telegram-compatible preview, copy manually from Console. Escape markup and verify deterministic formatting.                                                | MSI-22 for renderer, then frozen API and renderer for production preview.                                        |
| Deferred delivery | Telegram delivery requires separate owner approval and review of existing notification capabilities.                                                                              | Preview and separately approved runtime contract.                                                                |

Console information architecture: Scanner overview -> instrument detail/chart ->
Research Lab replay. Desktop chart plus detail panel; narrow viewport stacked
chart and evidence. Show loading, empty, stale, partial, error and insufficient
data states. Preserve keyboard navigation, non-color status cues, chart/table
alternatives, URL filters and reproducible run identity. Reuse existing design
system and chart library where feasible; no new dependency or route contract
approved. Inspect actual Console routes/components before implementation.
Research prototype may use a disposable local harness rather than production
Console; no browser-to-storage or browser-to-Kafka access.

The [Sector Scanner pilot](../../apps/omni-console/README.md#sector-scanner-pilot)
adds a local Console route with a fixed 20-symbol group, synthetic fixtures and
chart drill-down. The normal production build hides the route. This is
presentation evidence for MSI-37 and MSI-38. MSI-29 publication and read
contracts, MSI-34–36 API integration and runtime acceptance still need review.

#### MSI-29 Scanner and Chart read contract

The first group is `SYSTEM` and uses the owner-supplied 20-symbol roster for
Cổ phiếu cơ sở CW · TCBS. Scanner uses group membership as a read-side selection. Analyzer
outputs belong to an instrument, listing and trading session. The same bound
result can appear in multiple groups. User-created groups and group metrics
remain outside this slice.

Backfill also exposes the fixed roster as a separate system-group scope. Its
Calendar coverage and request admission resolve the same current active listing
membership in Platform. See the [Backfill contract](../reference/009-indicators-backfill.md#system-group-scope).

The HTTP read shape is exercised by the shared
[synthetic Scanner/Chart fixture](../../libs/contracts/fixtures/market-structure-scanner-v1.json).
Scanner carries `groupId`, `membershipVersion`, requested `businessDate`, and
one row per symbol. A row carries its state, an optional price-zone observation
and an optional exact result pin. Identity belongs to the pin, including
`instrumentId`, `listingId`, accepted `businessDate`, `asOfAt`,
`analysisDataVersion` and `eodDataVersion`. `asOfAt` uses seconds and at most
three fractional digits with an explicit offset and resolves to the accepted
Vietnam trading date. Chart comparison uses the instant at that precision.

| State         | Scanner result                                                                                                                      |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `READY`       | An eligible accepted result for the requested session, with a zone observation and an exact pin.                                    |
| `VALID_EMPTY` | The requested session was evaluated successfully and has no zone observation. The exact accepted pin can still open its OHLC chart. |
| `STALE`       | An explicitly older accepted session is present. Show its date and version. It can open its own chart.                              |
| `MISSING_EOD` | Required EOD is unavailable. The row carries no accepted result or chart pin.                                                       |
| `PENDING`     | Evaluation or output acceptance is outstanding. The row carries no accepted result or chart pin.                                    |
| `NON_TRADING` | Dated session evidence establishes no trading for the instrument. The row carries no accepted result or chart pin.                  |

Chart accepts the pin chosen in Scanner. The response echoes that pin,
declares its adjusted price unit and includes ordered, unique OHLC rows
through the pinned session, including that session. A mismatch in date,
cutoff, listing or either version rejects the chart. A newer result is a
separate selection. The publication writer still needs its own approved
dataset declaration, exact EOD admission and PostgreSQL proof before READY.
The read-contract checks can run offline while that writer is implemented.

#### MSI-30–33 versioned publication contract

The local writer uses the `market-structure` dataset and the lowercase
`exchange/code` partition. The work owns one `(listing_id, date)` row, and the
atomic work parameters include `listingId`. Records contain adjusted OHLC,
currency and units, exact UTC cutoffs, `eod_data_version`,
`prior_eod_data_version`, schema and rule versions, and deterministic
`observations_json`. An eligible empty evaluation persists `[]` with the
same required OHLC. Ineligible input produces no row. The first slice requires
both input roles to use the same EOD partition.

The output path and immutable storage policy are defined in the
[data lake contract](../data/002-data-lake.md#market-structure). The writer
checks the enrolled symbol, listing, date and both input bindings before
writing. Work registration follows immutable Parquet read-back. READY still
requires Platform to accept the completion against its PostgreSQL proof.

Runtime admission remains open. The current static graph projects EOD to the
same business date, and the generic approved input document accepts one entry
per dataset partition. A role-aware resolver must select current and prior
evidence independently. It must bind approved work, attempt, data version and
immutable bytes, plus exact listing, calendar and lookback evidence available
at each cutoff. The prior cutoff is on the preceding civil date. Its last
trading row can be older when intervening closures are evidenced. A correction
to the current cutoff must leave the prior binding and previous accepted
results addressable. Job declaration and dispatch follow this admission gate.

The local admission boundary verifies two independently selected proofs against
their roles, cutoff availability and complete dated lookback. Fixture evidence
supplies selection authority for these tests. Runtime wiring still requires an
authorized historical source that can make the same point-in-time guarantees.
The Platform proof adapter reads the selected work and attempt through the
existing PostgreSQL-readiness interface and verifies the EOD scope and immutable
coordinate. The prospective pilot uses post-commit observation evidence for
the two selected attempts. Historical availability is outside that pilot.

Analyzer has a locally verified worker entry point for the two inputs after
admission. It resolves each work and attempt through the private PostgreSQL
readiness API and checks the immutable Parquet object, bounded trading dates,
calendar, listing, and cutoff availability before evaluation. It stages the
result with both input versions through the enrolled writer. Local tests use a
simulated readiness API and versioned object port with real Parquet bytes.
They exercise distinct adjusted histories, missing and late evidence, changed
bindings, invalid adjusted prices, and a successful scoped write. The opt-in
Analyzer Kafka handler consumes the admitted command and returns the existing
worker completion envelope.

The CW TCBS pilot starts from [committed versioned EOD readiness](../reference/018-i10-worker-completion.md#ordering-and-transaction).
Platform now raises an internal `VersionedEodReady` event when the exact work
proof advances. The opt-in HOSE ACB subscriber records the first observation
after commit in `eod_ready_observations` (V31). The MS dispatcher can
also observe an already-committed proof on the current Vietnam business day.
An EOD completion for an earlier trading session still targets that session.
Platform prefers independently observed cutoffs when available. Otherwise it
marks both inputs `RECONSTRUCTED`, keeps the actual receipt or prior READY
promotion in `observedAt`, and binds the analytical dates to the requested
session and its preceding window. Reconstructed evidence enables a historical
evaluation and does not establish original point-in-time availability.
Analyzer reconstructs the current window from the exact target-day row and the
preceding READY snapshot. The target object may have been written before the
previous session arrived. The worker checks the reconstructed sequence against
the full calendar window and keeps both EOD versions in the output lineage.
Platform validates both 60-session windows against the pinned market calendar,
reviewed listing interval, and exact retained EOD attempts. It then enrolls a
one-work JobRun and deduplicates by the pair of approved EOD attempts. It records
its admission separately in `market_structure_eod_admissions`.

The previous trading session must have an eligible exact EOD proof before
admission. A later date can wait even if its own EOD completed first. Work
consumes the pinned EOD pair and does not depend on another Market Structure
job's finish order or on Indicators. Evaluation publishes per-session
observations with zone identity, direction and predecessor session. The Scanner
groups the active observation over up to 20 consecutive accepted results. It
reports an unknown start if the predecessor is missing, stale, or ambiguous.
For a reconstructed chart, Query reads the target row from its pinned EOD
object and rebuilds the history from the pinned previous snapshot and any
corrections. Chart availability requires those exact proofs.

When an accepted EOD row changes, Platform queues previously admitted HOSE ACB
sessions within the following 60 trading sessions in
`market_structure_eod_replays` ([V32](../../database/migrations/V32__market_structure_eod_replays.sql)).
The dispatcher retries each candidate
independently. Reconstructed commands keep exact current and prior proofs and
pin any additional corrected rows needed for the windows. The worker validates
these proofs, overlays each corrected row only on its own trading date, and
records the added versions in output lineage. Requests with the same frozen
attempt set share admission. Existing accepted results remain readable until
replacement READY.

Backfill request detail reports Market Structure progress for each exact ACB EOD
attempt and the same trading date. This projection leaves the original Backfill
settlement and Indicators counts intact. A separate user-facing Market
Structure backfill goal remains outside this pilot change.

Live pilot configuration requires a disabled-schedule Analyzer job definition
and one JSON input evidence profile. Set
`APP_SCHEDULER_MARKET_STRUCTURE_INPUT_EVIDENCE` with `calendarKnownAt` (an
ISO-8601 instant), `vndPerPriceUnit` (a positive integer), and
`adjustmentBasis` (the reviewed source basis). This replaces the three
individual Platform input settings. Market Structure admission, dispatch, Analyzer Kafka and
Query ACB access are opt-in. Apply V31 and V32 before enabling the new Platform
dispatcher. Both migrations add empty operational tables. Existing accepted EOD
and Market Structure rows retain their identities and versions. For a runtime
rollback, disable the pilot switches and restore the previous matched images;
keep the additive tables and pending replay audit. Retained migration and
activation need separate owner approval. Eligible original-price evidence must be collected prospectively or
supplied by an authorized archive.

The Platform outbox now has a separate internal Market Structure dispatcher
with one thread and at most one claim per tick per Platform instance. The two
dispatchers share the outbox table and fenced publishing code. Queries filter
by job type before selecting candidates, including legacy and fallback paths.
The MS dispatcher claims versioned enrolled work on the dedicated lane and keeps
the JobRun claim guard. It checks the exact frozen EOD proofs before publish.
Existing jobs retain their own claim
and executor capacity. `APP_SCHEDULER_MARKET_STRUCTURE_DISPATCH_ENABLED` defaults
to `false`. The dispatcher polls the outbox. EOD readiness remains the business
trigger and the Kafka completion envelope stays unchanged.

Verify isolation by holding one Market Structure case on missing EOD and another
on Kafka publication while EOD, Indicators and Signals continue to claim and
publish independently. Also verify concurrent claims across Platform instances,
duplicate wakeups, lease recovery, and database-lock duration. Loading and
validating Parquet happens in Analyzer, outside the EOD transaction and Platform
dispatcher.

For each Platform instance, record the configured executor limit, actual live and
active threads for each dispatcher, and total JVM live threads. Capture an idle
baseline, peak during simultaneous backfill and Market Structure dispatch, and
counts after missing-data retries and Kafka timeouts drain. Use named dispatcher
threads for attribution. Accept only if active threads stay within the configured
limits, retries cause no sustained thread growth, and existing claim and publish
latency stays within its tested baseline. Record per-instance and aggregate counts
when the verification runs multiple Platform instances.

An EOD Backfill with `PREFER_EXISTING` can reuse existing Parquet and still
complete an enrolled work attempt. Such completion can advance the versioned
READY proof, but its date of availability is the new completion window. A
previously accepted proof can also exist before Market Structure starts. The
pilot must re-evaluate eligible stored proofs through the same admission guard,
with no provider refresh requirement. Keep latest-vintage historical backtesting
separate from operational publication for historical cutoffs.

#### MSI-34–39 pinned reads and independent Backtest

Query resolves a Chart against the accepted analysis pin and the separately
bound EOD version. Console preserves the selected pin through retries and
reports unavailable data when the exact Chart cannot be read. An accepted
empty observation still has OHLC. The Query API and Console can run together
against the shared fixture using the opt-in
[local Query target](../../apps/query-service/README.md#market-structure-fixture).
The regular Scanner and Chart API returns unavailable until an accepted source
is configured. The shared PostgreSQL catalog now serves immutable scoped
`market-structure` proofs under the configured feature path, including exact
work and attempt reads. Query's dataset resolver uses those proofs to verify
Parquet bytes and return only the admitted listing and date. This read support
does not declare the dataset for legacy metadata sync. The opt-in ACB pilot
source resolves the current accepted proof and validates the exact analysis
and EOD versions. It returns unavailable if an exact pin is no longer exposed
in the current catalog. Retained historical-attempt discovery by version and
CW TCBS-wide membership remain outside this pilot.

Backfill and Backtest have separate lifecycles. A Backtest request freezes its
listing scope, start and end, rule, session horizon and exact cutoff inputs.
The run may start while Backfill remains active once the required sessions and
warm-up are available through its end. The alert-to-touch report distinguishes
touches, mature no-touch episodes, right censoring and missing evidence.
Fixture verification exercises the bounded readiness rule. Runtime acceptance
must reproduce it through the Research Lab entry point and job lifecycle.
The Analyzer CLI exercises that bounded execution with the synthetic pilot
bundle and verifies fixture content before evaluation.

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

### Local evidence and remaining gates

The offline research checkpoints and fixture integrations are locally
verified to their recorded scopes. The roadmap registry still treats MSI IDs
as proposed checkpoints. Local implementation does not authorize the live
Market Structure scheduler, production data publication or rollout.

- **MSI-07 and MSI-28 bounded EOD backtest.** Use the system CW TCBS group
  and one immutable adjusted EOD version per symbol. Freeze the versions,
  byte digests, calendar, rule, 60 warm-up sessions, 20 entry sessions and
  five follow-up sessions. Use only bars through each entry cutoff and keep
  the inclusive 0.5 ATR14 baseline. Follow-up bars are used for scoring.
  Report hits on the issue candle separately from hits on later sessions,
  with completed no-touch horizons, censoring and unavailable inputs.
  [The Analyzer CLI](../../apps/analyzer/README.md#pinned-eod-backtest)
  replays the current vintage from local files independently of Backfill.
  The December 27 read-only Omni run pinned the READY EOD version of each
  of the 20 symbols for December 25. It evaluated 400 symbol-sessions with
  no unavailable input sessions. The 71 episodes included 44 same-session
  contacts, 21 later touches and six completed no-touch horizons. Reusing
  the verified fixture across cutoffs produced identical JSON on rerun.
- **Historical operational reconstruction.** Reconstructing the exact
  prices available to Omni when a past alert fired needs the original
  adjusted versions and receipts. The December 23 evidence showed no
  same-day immutable READY in the audited scope. Keep this as a separate gate
  for operational timing claims. Latest-vintage backtests do not establish
  those claims.
- **MSI-30–40 local ACB integration.** An isolated PostgreSQL test applies V31,
  proves that missing prior EOD leaves MS waiting, verifies that repeated
  admission yields one outbox command with two approvals, and promotes a
  simulated worker completion to READY. The Analyzer and Query suites verify
  their command, exact reads and completion or pin contracts independently.
  These checks do not run all services together. The retained stack still needs
  reviewed ACB listing evidence, original EOD observations for the two cutoffs,
  and explicit approval for migration and activation. Historical chart lookup
  and the Research Lab Backtest lifecycle remain outside this local pilot.
- **Backfill operations.** The fixed TCBS scope is selectable in Backfill and
  Calendar. The separate Request Detail page lists failed and blocked members,
  their recorded reason codes, direct dependencies and exact-date input
  evidence where available. These operational checks cover existing Backfill
  jobs. They do not establish Market Structure publication or READY. See the
  [group scope](../reference/009-indicators-backfill.md#system-group-scope) and
  [request detail contract](../reference/014-atomic-request-polling.md#api).
- **MSI-40–50 runtime and closeout.** After input qualification and explicit
  runtime approval, verify one listing through EOD, Analyzer publication,
  PostgreSQL proof, READY, Query and Console. Use the existing Compose harness
  for failure, replay and rollback. Record pilot and rollout evidence against
  the selected target and applicable owner gates.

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

### Platform dispatch isolation (proposed)

```mermaid
flowchart TD
 subgraph CURRENT["Current dispatch"]
  C1["Scheduler outbox"] --> C2["Existing dispatcher"] --> C3["Existing jobs"]
 end
 subgraph PLANNED["Planned dispatch inside Platform"]
  P1["Scheduler outbox"] -->|Existing job claims| P2["Existing dispatcher"]
  P2 --> P3["Existing jobs"]
  P4["Committed EOD READY"] -->|Internal wakeup| P5["Market Structure dispatcher"]
  P5 -->|Both EOD windows approved| P1
  P1 -->|Market Structure claims| P5
  P5 --> P6["Analyzer Market Structure worker"]
 end
```

### Implementation dependencies (proposed)

This groups the principal MSI checkpoints for review. Use the v3 checkpoint
catalog and the cross-reference above for exact dependencies, scope and gates.

```mermaid
flowchart TD
 A["MSI-01 Baseline"] --> B["MSI-03–06, MSI-08 Offline foundation"]
 A --> V["MSI-07 Synthetic coverage audit"]
 A --> VH["Historical operational EOD evidence"]
 B --> C["MSI-09–13 Volatility and swing selection"]
 C --> D["MSI-14–16 Zones and structure"]
 C --> R["MSI-17 Offline Lab"]
 D --> E["MSI-18–19 Setup contract and detection"]
 E --> F["MSI-20 First-touch evaluation"]
 F --> H["MSI-26–27 Research evidence and integration"]
 V --> H
 F -.-> G["MSI-21 Optional execution simulation"]
 E -.-> Q["MSI-22–23 Optional report and preview"]
 D -.-> T["MSI-24–25 Offline UI prototypes"]
 D -.-> ES["Offline early-alert contract"]
 ES --> EA["Support and resistance alert core"]
 ES --> EC["MA, Ichimoku and volume context"]
 ES --> ET["Conditional sessions-to-zone estimate"]
 ES --> EV["Replay UI with fixture inputs"]
 EA --> ER["Early-alert replay and end-to-end checks"]
 EC --> ER
 ET --> ER
 EV --> ER
 EC -.-> EP["Historical probability validation"]
 VH -.-> EP
 VH --> HP["Historical operational reconstruction"]
 ER --> HP
 H --> LV["Bounded latest-vintage EOD backtest"]
 LV --> I{"MSI-28 Owner publication decision"}
 I --> J["MSI-29 Shared contract freeze"]
 J --> K["MSI-30–33 Publication and admission"]
 J --> L["MSI-34–39 Query and Console"]
 K --> M["MSI-40–47 Dispatcher integration and runtime verification"]
 L --> M
 M --> N["MSI-48–50 Rollback, audit and owner review"]
```

Solid arrows show the principal sequence and dashed edges show optional
deliverables. Optional evidence joins the relevant gate when included in
the owner-approved scope. Telegram delivery remains separately gated.

### Candidate feature and DTO inventory

The research feature rows describe disposable calculations. The runtime and
Query row records the local implementation boundary. Use validated adjusted
prices for structure and tradable unadjusted prices or verified conversion for
execution, with a consistent price basis for each calculation.

| Owner               | Candidate fields, types and units                                                                                                                                                             | Impact and task               |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| Analyzer volatility | atr_14 float price, atr_pct float ratio, rolling_high/low float price; nullable warm-up                                                                                                       | DERIVED/MEDIUM MSI-09         |
| Analyzer pivots     | pivot_type enum, pivot_date/confirmed_date date, pivot_price float price, prominence and atr_at_pivot nullable float, algorithm_version string                                                | ADD/HIGH MSI-10–13            |
| Analyzer zones      | zone_low/high/center float price, touch_count int, first/last_touch_date date, mean_rebound_atr nullable float ratio, zone_status enum, strength_score nullable float                         | ADD/HIGH MSI-14               |
| Analyzer structure  | structure_state enum, last_swing_high/low nullable float price, higher_high/low_count int, distance_to_support/resistance_atr nullable float ratio, structure_break nullable enum             | DERIVED/HIGH MSI-15–16        |
| Analyzer setup      | setup_id string, pattern_date/confirmed_date date, entry_low/high, target, invalidation float price, reason_codes list, input_versions map, rule_version string                               | ADD/HIGH MSI-18–19            |
| Analyzer outcome    | horizon int sessions, outcome enum, resolution_date nullable date, elapsed_sessions nullable int, MFE/MAE nullable float ratio                                                                | ADD/HIGH MSI-20               |
| Simulation          | fill status enum, fill/exit price nullable float, fees/tax/slippage nullable float currency, net_return nullable float ratio                                                                  | ADD/HIGH MSI-21               |
| Runtime and Query   | The opt-in ACB implementation uses versioned Parquet, atomic work identity and pinned Scanner/Chart DTOs. Shared-service end-to-end verification and retained ACB pilot evidence are pending. | LOCAL CONTRACT/HIGH MSI-28–35 |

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
evidence, graph impact/change detection and document audit. See the
[local evidence and remaining gates](#local-evidence-and-remaining-gates)
for verified fixture scope and the outstanding historical and runtime checks.

### Agent handoff and impact matrix

Read AGENTS.md, manage-plans, ADR-009/006/008, this plan, Plan 030
listing history, TD-019 and registry. Re-read main before coding. Candidate pure
modules app/market_structure/{models,volatility,pivots,swings,zones,classification}.py
and app/entry_setups/{models,evaluator,simulation}.py plus strategies/tests.
Reuse existing helpers; no empty scaffolding or duplicated indicators.

| Surface                      | Offline scope                  | Later publication (separate approval)    |
| ---------------------------- | ------------------------------ | ---------------------------------------- |
| Analyzer                     | Pure calculations and tests    | Validated Parquet writes                 |
| Platform                     | No change                      | Admission, DAG, outbox, proof            |
| Ingestor                     | No change; verify EOD coverage | Existing EOD owner                       |
| Query Service                | No change                      | Exact approved version reads             |
| Console                      | No change                      | Overlay and replay                       |
| Shared libraries/contracts   | No change                      | Additive compatibility review            |
| PostgreSQL                   | No change                      | Existing readiness authority             |
| MinIO                        | No retained writes             | Candidate datasets only                  |
| Config/deployment/operations | No change                      | Versioned parameters and resource review |

Candidate jobs PRECOMPUTE_MARKET_STRUCTURE, DETECT_ENTRY_SETUPS, EVALUATE_ENTRY_SETUPS
and paths features/market-structure, research/entry-setups, research/entry-outcomes
are not approved contracts. EOD feeds structure and indicators; both feed setup;
setup and exact future EOD feed evaluation. Require frozen lineage, atomic work
identity, READY-last, previous accepted version preservation, retry/late-writer
tests and compatible producers/consumers. No direct worker DB, JSON fallback or
browser-to-Kafka. No new service or ML dependency by default.

AGENTS.md, CLAUDE.md and the shared skills need no policy change for this proposal.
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
[Backfill contract](../reference/009-indicators-backfill.md#system-group-scope).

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

## Phụ lục — Roadmap thực thi liên hoàn và prompt tiếng Việt (12/12/2026)

**Lưu trữ lịch sử.** `MS-*` và `Rxx` bên dưới là nhãn của playbook
ngày 12/12. Giao việc hiện tại theo [checkpoint MSI](#v3-work-item-cross-reference)
và prompt cùng ID trong `omni-final-plan-prompts-v3.json`. Bảng sau giúp
đọc các tham chiếu cũ theo phạm vi gần nhất.

| Nhãn lịch sử             | Checkpoint hiện tại                                   |
| ------------------------ | ----------------------------------------------------- |
| R00–R01                  | MSI-01 và MSI-02.                                     |
| R02 / MS-01              | MSI-03–08.                                            |
| R03 / MS-02              | MSI-09.                                               |
| R04 / MS-03              | MSI-10–13.                                            |
| R05 / MS-04              | MSI-14.                                               |
| R06 / MS-05              | MSI-15–16.                                            |
| R07 / MS-06              | MSI-18–19.                                            |
| R08 / MS-07              | MSI-20–21 và evidence ở MSI-26–27.                    |
| R09 / MS-09A–C, MS-10A/B | MSI-17 và MSI-22–25 cho prototype và preview offline. |
| R10 / MS-08              | MSI-28–33 cho quyết định, contract và publication.    |
| R11 / MS-09, MS-10B      | MSI-34–50 cho tích hợp và closeout.                   |
| MS-10C                   | Telegram delivery vẫn deferred.                       |

Mỗi prompt là một checkpoint đề xuất để owner duyệt và điều chỉnh theo evidence. ADR-009 đang ở trạng thái Proposed và MS-01..10 chưa được lên lịch. [PR #45](https://github.com/tanlocit9/omni/pull/45) chứa proposal. [PR #44](https://github.com/tanlocit9/omni/pull/44) đã đóng và được phần listing trên main thay thế. Xem [đối chiếu ownership](#existing-plan-coverage-and-remaining-work) trước khi giao scope.

### Dependency và các track song song

```mermaid
flowchart TD
 A["R00: Reconcile PR / main"] --> B["R01: Runner benchmark preparation"]
 A --> C["R02: MS-01 input contract"]
 C --> D["R03: MS-02 features"]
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
 N --> P["MS-09 production UI"]
 N --> O["Separate historical scope gate"]
 Q["P14-I11 → P14-I12 and historical EOD coverage"] --> O
 K -. optional .-> P
```

R01 là nhánh tooling tùy chọn. MS-08 cần evidence EOD đúng instrument, ngày và version cho phạm vi owner duyệt. P14-I11/I12 và historical EOD coverage áp dụng cho listing-aware historical expansion và kết luận universe-wide. MS-10C Telegram, Market Wave, ML, intraday và DCA nằm ngoài đường găng này.

### Cách vận hành và model routing

| Loại việc                                           | Executor mặc định đề xuất                  | Quyền và giới hạn                                                 |
| --------------------------------------------------- | ------------------------------------------ | ----------------------------------------------------------------- |
| Contract, ADR, algorithm selection, integration     | Primary Codex                              | Chốt semantics, dependency, kiểm tra diff và evidence             |
| So sánh thuật toán, bias audit, test design, mockup | Agent Runner, route được duyệt             | Text-only; không có repo/tools; context tối thiểu                 |
| Pure functions, unit tests, fixture, lint/verify    | cheap_worker Codex, model rẻ do owner chọn | Có repo/local tools; chỉ file được giao; không tự sửa ngoài scope |
| Test failure liên quan contract hoặc data integrity | Primary                                    | Không hạ acceptance gate để tiết kiệm token                       |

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

Chạy khi từng dependency đủ: MS-09B từ MS-03; MS-09A từ MS-03..05; MS-09C từ MS-06..07; MS-10A từ MS-06, bổ sung evidence sau MS-07; MS-10B từ MS-10A. Đọc design-ui-mockup skill, dùng Agent Runner tạo standalone HTML text bằng synthetic fixtures nếu payload/route được duyệt. Primary trích xuất, review và render/test local. Kiểm tra mobile, keyboard, chart/table alternative, replay cutoff, loading/empty/stale/error; report null không thành zero, escaping và deterministic identity. Không external scripts, production UI, Telegram calls. Ghi mockup link/path và prompt điều chỉnh.

### Prompt R10 — MS-08 publication decision (owner gate)

Review offline evidence R02..08 và exact EOD proof trong phạm vi publication đề xuất. Đối chiếu P14-I11/I12 khi mở historical scope, TD-019 khi publication nhận corrected inputs, và P5-I4 nếu chọn Track B. Đề xuất contracts, paths, job identities, exact dataVersion lineage, admission, READY-last, prior accepted version, retry và compatibility tests. Đọc ADR-004/006/008/009. Primary sở hữu cross-service contracts và migration decisions, cheap_worker chỉ phụ trách fixtures/verification được giao. Soạn implementation prompt sau khi owner duyệt publication scope. Runtime activation và deployment có gate riêng.

### Prompt R11 — MS-09 production UI và closeout (owner gate)

Chỉ sau MS-08 approved và verified, kiểm tra Query/Console hiện tại, reuse components, map approved dataset/reader contracts, chart/scanner/replay/report preview. Primary integration; worker rẻ làm scoped UI tests/verify. Kiểm tra accessibility, mobile, stale/partial evidence, exact versions. Reconcile registry/docs/ReleaseNotes theo skill sau owner approval, không tự hoàn thành increment khi thiếu gate. MS-10C Telegram, ML, Market Wave và mở rộng ngoài scope vẫn deferred/optional.

### Evidence và phạm vi cập nhật

Phụ lục này chỉ thêm playbook thực thi và prompt chuẩn bị; không thay đổi runtime, ADR status, scheduling, contracts, paths, Kafka, PostgreSQL, MinIO, service ownership, deployment hay AGENTS policy. Không đổi roadmap registry vì các Rxx là checkpoint local, không phải increment IDs. Existing Plan 031 acceptance criteria giữ nguyên. Full diff, graph detection, Mermaid render, static audit, Nx tests, gateway/cheap_worker benchmark và CI chưa chạy cho phụ lục; owner/Codex cần hoàn tất applicable checks trước khi xác nhận documentation sync.
