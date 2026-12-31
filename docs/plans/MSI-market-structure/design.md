# MSI · Market Structure and Entry Intelligence design

This page describes point-in-time research, shared boundaries and the opt-in ACB implementation. Historical design and proposal statements within dated disclosures retain their original scope. The current pilot is narrower than the proposed production rollout.

## Dataset Outputs

Offline experiments emit evaluation data without registering a canonical dataset. The ACB pilot writes one exact listing/date row to the Market Structure dataset. Storage, logical partition ownership, immutable coordinates and output schema are specified in the canonical data-lake contract referenced below.

## Metadata Outputs

Use the existing PostgreSQL proof and READY boundary. Admission freezes current and prior EOD work, attempt and version plus corrected-date proofs when required. V31 records original observations and admitted work. V32 records bounded correction replays. Competing attempts must preserve the prior readable version until replacement READY.

## Algorithm Feature Outputs

Publish adjusted OHLC, currency/unit metadata, current and prior timestamps and data versions, rule/schema versions, and deterministic observations for the scoped pilot. Research work includes volatility, swings, price zones, structure, setup and outcome data. Coverage, freshness, valid-empty and missing evidence must retain distinct meanings.

## Algorithms Unlocked

The offline suite supports comparable swing research, structure classification, causal support rebound and first-touch replay on pinned examples. Historical strategy evaluation, execution simulation, broad Market Wave and modeled probabilities remain separate research decisions.

## Contract Impact

- **Kafka and protobuf:** Reuse the existing EOD completion wire shape and versioned worker completion. The pilot uses a scoped Market Structure command and the producer/consumer contracts described below.
- **Object-storage JSON manifests:** No change. The pilot uses PostgreSQL proof and immutable bytes.
- **Storage paths and ownership:** Market Structure Analyzer output follows the canonical data-lake rule. Existing EOD paths remain owned by the current upstream provider flow.
- **Public Java/Python APIs:** The pilot adds explicitly scoped Query read UX and reuses the existing Platform private readiness endpoint. Do not infer broader reader availability or authorization from fixture commands.
- **Configuration:** Admission, dispatcher, worker and ACB reads are opt-in. V31/V32, the listing/calendar evidence profile, and matched target qualification gate activation.

## Repository Guidance Updates

The documentation migration moves plan navigation and evidence. It does not revise runtime responsibilities. Platform owns admission and fenced dispatch, Analyzer owns data writes, Query owns exact-version reads, and Console owns presentation. Ingestor continues to publish existing EOD evidence. The existing retention, rollback, acceptance and owner gates remain applicable.

## ACB pilot start and rollback boundary

The pilot defaults to disabled. The reviewed target must match the Platform
admission and dispatch switches (`APP_SCHEDULER_MARKET_STRUCTURE_ADMISSION_ENABLED`
and `APP_SCHEDULER_MARKET_STRUCTURE_DISPATCH_ENABLED`), the Analyzer
`MARKET_STRUCTURE_KAFKA_ENABLED` and Query
`QUERY_MARKET_STRUCTURE_ACB_PILOT_ENABLED` switches, and the job definition and
evidence profile. The two additive PostgreSQL migrations are
[V31](../../../database/migrations/V31__eod_ready_observations.sql) and
[V32](../../../database/migrations/V32__market_structure_eod_replays.sql).
Owner-approved retained migration and activation are distinct gates. Rollback
disables pilot switches and restores matched prior images while preserving audit
tables, previous accepted versions, and pending replay history.

## Design history and scoped implementation

The dated baseline below predates the offline Analyzer module and the ACB pilot. The associated delivery and verification records establish the narrower current state.

### Baseline and gaps

Bounded source review at e63aecb21826ff9f164f986b15837e9cc105f3c3: Analyzer indicators normalize adjusted OHLCV
and compute MA, RSI, MACD and Ichimoku; signals/strategy.py supplies directional
scores and reasons. Neither establishes executable entry zones. Sector Wave
calculations include forward returns via negative shifts: outcome labels only,
never input features. Its handler omits the market benchmark; relative strength
requires an explicit benchmark. Existing signal evaluation is not evidence of
a settlement-aware execution simulator. Repository tree review found no dedicated
market structure module; equivalent functions elsewhere remain to be checked.
DAG-11 listing history verification and DAG-12 EOD backfill gate universe-wide
claims, not isolated synthetic research. TD-019 governs historical corrections.

### Existing plan coverage and remaining work

The [generated registry](../registry.md) shows the owning plans' scheduling
records. [IND](../IND-indicators/README.md) owns Indicator replay and query caching.
The December 11 ownership comparison below provides context for the original
proposal, including its status snapshot.

| Existing owner                                                                                                                                                              | Work it already owns                                                                                                                                                                       | How MSI uses it                                                                                                                                                                                                                                            |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [DAG, DAG-11 and DAG-12](../DAG-dispatch-and-listings/design.md#eod-listing-history-follow-up)                                                                              | VSDC listing history and dated resolution (DAG-11, `verification_pending`), followed by listing-aware historical EOD admission (DAG-12, `pending`).                                        | Reuse listing evidence and admitted EOD for the applicable historical scope. Validate date, listing and version coverage for each claim. Synthetic research uses its own fixtures.                                                                         |
| [IND, IND-01 through IND-03](../IND-indicators/design.md#implementation-increments)                                                                                         | Indicator replay parity and baseline (IND-01, `in_progress`), same-symbol backfill efficiency (IND-02, `pending`), and version-aware Query Service cache (IND-03, `verification_pending`). | Reuse approved causal features when needed. Keep Indicator replay, grouped writes and generic Query cache in IND. MSI-09 owns missing volatility features, and MSI-34–39 own dataset-specific reads and presentation. The fixture API uses its own reader. |
| [DEP, DEP-04](../DEP-portable-deployment/design.md#track-b-single-host-docker)                                                                                              | Track B Compose stack and target qualification (`verification_pending`).                                                                                                                   | Reuse the isolated Compose harness for a Track B rollout. The offline track has no deployment prerequisite.                                                                                                                                                |
| [DAG, DAG-10](../DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog) and [ADR-008](../../adr/008-postgres-output-readiness.md) | PostgreSQL proof and READY protocol, with DAG-10 completion scoped to the approved session.                                                                                                | MSI-28–33 cover the publication changes, and MSI-42 must demonstrate integration and eligible READY for its own outputs using the existing protocol.                                                                                                       |
| [TD-019](../../technical-debt/019-historical-recalculation-and-outcome-invalidation.md)                                                                                     | Open historical correction and outcome invalidation policy.                                                                                                                                | Resolve the policy for the proposed publication scope before enabling corrected historical outputs.                                                                                                                                                        |

The remaining MSI proposal consists of the point-in-time input adapter and
missing structure features, causal swings, price zones, structure snapshots,
entry setups, first-touch evaluation, and optional simulation.
New dataset publication, dataset-specific Query/Console views, and reporting
have separate owner gates. The
[v3 work item cross-reference](increments.md#v3-work-item-cross-reference) maps the
proposal IDs to these areas and to existing owners.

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

**Indicator context.** Reuse [MA20 and MA50](../../../apps/analyzer/app/calculations/indicators.py),
[Ichimoku comparison reasons](../../../apps/analyzer/app/signals/strategy.py) and
[volume ratio](../../../apps/analyzer/app/market_structure/volatility.py). Show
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
The synthetic [replay measurement](../../../apps/analyzer/app/entry_setups/alert_measurement.py)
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

**Offline prototype.** The [alert replay](../../../apps/analyzer/app/entry_setups/early_alerts.py)
groups contiguous observations by zone and preserves the setup decision at
each cutoff. Its [timing estimator](../../../apps/analyzer/app/entry_setups/alert_timing.py)
returns conditional central and range values. The
[context adapter](../../../apps/analyzer/app/entry_setups/alert_context.py)
accepts pinned Indicator samples and takes volume ratio from the existing
EOD snapshot. The standalone replay uses synthetic Analyzer results, with
synthetic MA20 samples where warm-up permits. Broader historical alert
measurement and Indicator dataset integration remain research follow-ups.

| Task | Scope and acceptance | Estimate |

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

The [Sector Scanner pilot](../../../apps/omni-console/README.md#sector-scanner-pilot)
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
membership in Platform. See the [Backfill contract](../../references/009-indicators-backfill.md#system-group-scope).

The HTTP read shape is exercised by the shared
[synthetic Scanner/Chart fixture](../../../libs/contracts/fixtures/market-structure-scanner-v1.json).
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
[data lake contract](../../contracts/002-data-lake.md#market-structure). The writer
checks the enrolled symbol, listing, date and both input bindings before
writing. Work registration follows immutable Parquet read-back. READY still
requires Platform to accept the completion against its PostgreSQL proof.

Admission acceptance requires independent current and prior evidence. The
generic static graph projects EOD to the same business date, so the pilot uses
its scoped cutoff admission path. Bind approved work, attempt, data version and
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

The CW TCBS pilot starts from [committed versioned EOD readiness](../../references/018-i10-worker-completion.md#ordering-and-transaction).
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
`market_structure_eod_replays` ([V32](../../../database/migrations/V32__market_structure_eod_replays.sql)).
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
[local Query target](../../../apps/query-service/README.md#market-structure-fixture).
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
