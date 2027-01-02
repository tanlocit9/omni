# Omni Console

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../docs/references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

[PostgreSQL-only readiness defaults](../../docs/references/020-i10-postgres-only-cutover.md)
retire active legacy JSON discovery. Console keeps existing Query/Platform read
APIs; catalog availability now follows registered PostgreSQL evidence. Missing
catalog rows do not prove physical data absence or justify another attempt's proof.

## Sector Scanner pilot

In local development, open **Market → Sector Scanner** or `/?view=sector-scanner`.
To try the HTTP integration, start
`nx run query-service:serve-market-structure-fixture` and open
`/?view=sector-scanner&source=query` in the local Console. This route reads the
shared Query fixture and opens charts through their exact version pins.
The fixed `Cổ phiếu cơ sở CW · TCBS` group uses the 20 symbols supplied for the
pilot and synthetic Analyzer examples. Select a symbol to
inspect its zone, reason, price history and OHLC table. A member without a
fixture stays visible with an explicit missing-sample state.

Both pilot routes are available in Vite dev. The default fixture view runs in
the browser. The opt-in Query view uses the local fixture API.

## Listing sync

Use **Operations → Listings → Sync Listings** to queue VSDC acquisition. The
request ID confirms Platform committed the request to the scheduler outbox. See the
[listing sync flow](../../docs/architecture/flows/002-stock-sync.md#listing-sync).

## Create a goal request in Console - November 19

For ranged goals, **Date range** groups the start/end inputs in one box. Enter
`dd/mm/yyyy` or use the calendar controls; requests still send ISO `YYYY-MM-DD`.
Invalid calendar dates, reversed ranges, future Vietnam dates and ranges longer
than 366 days are rejected before submission.

Open **Work Operations** to view the local Backfill Calendar prototype after
completing the [PostgreSQL snapshot setup](../../database/diagnostics/backfill-calendar/README.md).
Use **New backfill** to open the form directly. Calendar selections also open
that form with a proposed scope for confirmation. The form's **Goal** selector loads active canonical targets from
`GET /api/v1/jobs/backfills/goals`. Indicators is first and selected by default
when available, followed by Signals and Symbols.

- `SYNC_INDICATORS` and `SYNC_SIGNALS`: select the sector level/codes and date
  range, then choose the data policy. Sector level defaults to **2 (Recommended)**.
  Sector codes is a dropdown with multi-select checkboxes, showing code and name
  from Platform. Click outside or press Escape to close the menu. Changing level
  clears the previous sector selection.
- `SYNC_SYMBOLS`: select **Exchange** (`HOSE`, `HNX` or `UPCOM`). Platform accepts
  today's Vietnam snapshot.
- Select a **Target definition** when the goal has multiple eligible definitions.
  Presets appear in alphabetical order by display name.

The **Data policy** selector offers `PREFER_EXISTING` (default) and `REFRESH`.
It controls EOD cache/provider behavior. Symbols always fetches its current
exchange snapshot. The form no longer sends `rerun` or `force`.
Compatible in-flight attempts are shared across requests automatically. Terminal
attempts require new attempts; a stronger EOD policy can upgrade pending work
only before dispatch and input/storage-base freezing.

Submit the form to create the request, then open its detail in the request list.
`202 ACCEPTED` confirms admission; it does not mean execution completed or output
is READY. An unchanged retry after an uncertain response retains its idempotency
key. A different key creates a separate request that can still share live work.

### Test the same API from Postman

Import these cURL commands. Set `baseUrl` to the Platform address (locally
`http://localhost:8080`), `operatorUuid` to the configured operator UUID, and
`targetDefinitionId` to the appropriate ID returned by goal discovery.

```bash
curl --request GET '{{baseUrl}}/api/v1/jobs/backfills/goals' \
  --header 'X-Omni-User: {{operatorUuid}}'
```

```bash
curl --request POST '{{baseUrl}}/api/v1/jobs/backfills' \
  --header 'Content-Type: application/json' \
  --header 'X-Omni-User: {{operatorUuid}}' \
  --header 'Idempotency-Key: symbols-hose-test-001' \
  --data-raw '{
    "goal": "SYNC_SYMBOLS",
    "targetDefinitionId": "{{targetDefinitionId}}",
    "exchange": "HOSE",
    "dataPolicy": "PREFER_EXISTING"
  }'
```

For sector-based goals, inspect the level-specific options (omitting sectorLevel
also defaults this GET to level 2):

```bash
curl --request GET '{{baseUrl}}/api/v1/jobs/backfills/sectors?sectorLevel=2' \
  --header 'X-Omni-User: {{operatorUuid}}'
```

Copy `requestId` from the POST response and inspect the accepted request:

```bash
curl --request GET '{{baseUrl}}/api/v1/jobs/atomic-work/requests/{{requestId}}' \
  --header 'X-Omni-User: {{operatorUuid}}'
```

For a sharing test, submit the same body with `symbols-hose-test-002` while the
first compatible attempt is still in flight. Reusing `symbols-hose-test-001`
replays the first request instead of creating another one.

Run Console through `nx run omni-console:serve` from the workspace root. Both
Console and Platform must use the updated source. If `SYNC_SYMBOLS` is missing,
check the goals response, confirm an active canonical Symbols definition exists,
and restart Platform with the updated code; then reload Console. Goal discovery
does not certify admission flags, configured exchange scope or worker readiness.

Current sector-selector gate `BACKFILL-SECTORS-20261119` passes 5/5: 135 Console
tests, typecheck/lint, 220 focused Platform tests and changed-file formatting.
The new sector GET has 100% line/branch coverage in that Platform run. Earlier
132-test Ingestor evidence belongs to the policy checkpoint; Ingestor is unchanged
by the selector follow-up. No numeric frontend coverage, live browser/backend,
deployment or DAG-10 completion is claimed. See the
[bounded goal API](../../docs/references/009-indicators-backfill.md) and
[data policy and coverage limits](../../docs/references/013-backfill-attempt-and-data-policy.md).
Earlier dated checkpoints below retain their historical test counts.

## Repository and session operation

Use the [root quick start](../../README.md#local-development) for infrastructure
and the five-service host workflow. `omni:dev` includes this Vite Console and Query
Service; the Docker application composition currently includes neither of them.
The service selector's goals come from active canonical Platform definitions;
no frontend constant can create a missing backend goal or enable its admission.

For session-based use, continuous fleet rollout/recovery qualification and 12-hour
reconciliation activation are deferred under
[TD-020](../../docs/technical-debt/020-session-runtime-operations.md). Manual request
inspection, authoritative proofs and affected-scope write safety remain required.

### Current navigation

- **Operations:** **Requests** shows the bounded request list, selected request
  detail, and attempt evidence. **Backfill** offers the calendar and request form;
  acceptance opens the exact request in **Requests**, without loading the
  Diagnostics snapshot. **Job Definitions** remains a read-only catalog, and
  **Diagnostics** shows the bounded snapshot and published-unfinished inventory.
  **Work Operations** still combines Backfill, Requests and Diagnostics for
  existing bookmarks.
- **Data:** **Dataset Explorer** and **SQL Console** retain their existing routes
  and version-pinned handoff.
- **Market:** **Market Review** retains the existing widgets and remains the
  default, with the existing empty-catalog fallback for implicit navigation only.

New request links can use `?view=requests&requestId=<UUID>`. Existing
`?view=work&requestId=<UUID>` and request-only links still open the combined view.
`?view=jobs` and `?view=dashboard` remain valid despite the label changes.
Backfill admission, request state, member settlement, exact-attempt READY proof,
and publication are separate evidence. A bounded list is not a global count.

The refactor does not deliver OPS stage/Overview metrics or change the
startup view. OPS-03 Data Health, browser definition/execution graphs, and generic
manual triggers remain unavailable. No API, configuration, or deployment changes
are required for the navigation refactor. UI source/tests do not establish a live
browser/backend rollout.

### Styling

Tailwind CSS 4 runs through the [Console Vite config](vite.config.ts). Use
utilities in React components and share design tokens and component styles
through [src/styles.css](src/styles.css). The stylesheet imports Tailwind's
theme and utilities and uses the Console's existing base styles in place of
Preflight.

## DAG-10 UI alignment - November 15

Request links use `?view=work&requestId=<UUID>`. Opening/reloading a link restores
Work Operations and its request; closing removes only the request selector.
Browser history restores the selected view and request, and an empty dataset
catalog cannot override explicit operator navigation. The default view remains
the Market Dashboard when no route is supplied.

Work provenance now displays attempts, frozen approved inputs, request owners and
upstream work in separate tables, with links to request detail and upstream work.
Raw JSON remains under Advanced. Empty, unavailable and truncated evidence remain
distinct; trace context presence is not proof of propagation or query persistence.

Jobs links to bounded backfill requests and labels the stored next-run timestamp
without asserting active means schedule-enabled. Dataset Explorer exposes data
version, source execution, input lineage and further catalog pages after the first
500 entries. It aborts stale catalog reads and discards preview results after a
selection change. Frontend pagination and catalog READY are not exact-date work
coverage or per-attempt readiness. Query submissions still pin the selected
dataVersion; SQL Console exposes full accepted query versions.

Data freshness retains the existing 48-hour threshold but any stale, unavailable,
missing/invalid/future timestamp makes the banner stale. A fresh dataset cannot
hide another dataset's missing evidence. Only six rows are displayed with an
explicit total disclosure; all returned datasets are considered. This is latest
catalog-partition freshness, not an DAG-10 readiness or all-reader parity gate.

November 16 review fixes resetting a partition filter to All without losing
catalog controls or the selected logical version. Current unit/component checks
pass 126/126 cases across 17 files; lint and
typecheck and production build pass. The first typecheck found an incomplete QueryStatus test fixture;
the fixture was completed without changing production behavior. Earlier 71/96/101
case results below are historical checkpoints. Browser/live backend, rollout and
numeric coverage are not established. Evidence is recorded in root release notes.

## DAG-10 request detail and output evidence - source follow-up

The **Requests** list opens a dedicated page at
`?view=request-detail&requestId=<id>`. It shows failed and blocked members first
when the request has issues. Use the status filter to view all members. The
stored request graph supplies the symbol or work scope, job type and business
date for each member, including attempts without published output.
**View issue details** expands the selected attempt's diagnostic code, exact
input-date evidence when recorded, and up to five direct dependencies from
the frozen graph. The operator sees when a rejected row sample is unavailable.

Work Operations opens a read-only Request detail panel from the request list or
after backfill acceptance. It keeps root state separate from member execution,
settlement, failure, outbox status and review flags. Member search/filter and
50-row frontend pages limit rendering only: the existing detail endpoint still
loads its complete member/graph response. Refresh is manual for this panel.

Selecting a member opens output evidence. Current work coverage has three states
(Ready, Not ready, Unknown) and may name a different providing attempt. It never
changes the selected attempt's execution status. A separate exact-attempt lookup
shows retained proofs, logical output/version, schema/row count and frozen inputs.
Missing or unavailable proof never falls back to latest work readiness; it does
not prove no physical data exists. Physical coordinates and credentials are not
exposed. Existing operator authentication is reused.

The approved Console Nx typecheck, lint, test and build pass for this follow-up.
Vitest passes 96/96 cases across 13 files, including seven request-detail, ten
output-evidence and seven detail API cases. The first run passed 95/96; a test
selector counted the filter option as well as the two status displays and was
corrected to assert root and member state separately. The 71-test checkpoint
below remains historical. No browser/backend integration, runtime rollout,
numeric coverage or DAG-10 completion is claimed.
See [evidence semantics](../../docs/references/012-i10-closed-owner-reconciliation.md#additive-request-diagnostics).

November 18: SYNC_SYMBOLS is available through the same goal discovery and bounded
request flow. Its form selects HOSE/HNX/UPCOM and shows current-snapshot semantics;
sector/date fields are omitted. The November 19 policy above supersedes the old
Recalculate option; compatible in-flight work now shares automatically. Admission
still depends on Platform flags and active canonical target configuration.

## DAG-10 backfill requests - source update, November 15

Work Operations now contains a New backfill form and request list in addition to
the read-only diagnostic panels. Goals and target definitions come from
`GET /api/v1/jobs/backfills/goals`; creation uses the existing bounded
`POST /api/v1/jobs/backfills`, never the removed definition trigger POST.
The two data policies use `dataPolicy=PREFER_EXISTING` or `REFRESH` with automatic
compatible in-flight sharing. Removed `rerun`/`force` fields are not submitted.
Sector codes are selected from Platform's active-symbol catalog, not free text or
inferred classifications. Sector level defaults to 2 (Recommended); loading,
unavailable and empty catalogs block analytical requests. Retry loads the current
level again, while the Symbols exchange snapshot remains independent.
Unknown submission outcomes retain the idempotency key for an unchanged retry.
HTTP ACCEPTED means acceptance, not completed work or READY.

The list uses `GET /api/v1/jobs/atomic-work/requests` with Active/History/All
filters. Only the first Active page polls; cursor pages preserve observedAt and
both cursor fields. Accepted work refreshes Active immediately. Request state,
member settlement and failures are separate, and shared members must not be
summed into global job counts. Missing record counts remain unknown.

Existing snapshot/provenance/publication diagnostics remain read-only and do not
gain per-member READY evidence. Request-detail/output UI was outside that first
update and is added in the follow-up above. The Jobs catalog and Market Dashboard default navigation are unchanged.
All requests retain the existing trusted private proxy identity boundary.
Owner-approved Nx typecheck, lint, test and build pass for this source update.
Vitest passes 71/71 cases in 10 files, including the form, request list, API boundary
and acceptance wiring. No numeric coverage, browser/backend integration, live
request or deployment verification is claimed. Earlier local test counts below
remain historical; DAG-10 remains in_progress.
See [goal/create API](../../docs/references/009-indicators-backfill.md#goal-discovery)
and [polling semantics](../../docs/references/014-atomic-request-polling.md#ui-flow-and-pagination).

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../docs/references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../docs/references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

## Execution backlog

**Diagnostics → Execution backlog** shows all PostgreSQL PENDING and RUNNING
execution rows across dates, including parent and child executions, and a
separate count of pending scheduler outbox messages. Refresh the panel for a
new observation. Use [Grafana](../../configs/monitoring/grafana/dashboards/omni-local.json)
for Kafka delivery lag and the [backlog CLI](../../tools/jobs_backlog.md) for a
combined snapshot.

## Historical DAG Work Operations — locally verified, activation separately gated

Owner selected the dashboard in Console. New **Work Operations** navigation reads
Platform atomic-work snapshots through the existing authenticated proxy. It shows
sampled distinct attempts/shared owners/upstream state, leases/retry, publication age,
request pages, work provenance and a separate old published-unfinished inventory.
No DB credentials, SQL input, polling or mutation controls. Worker timing and READY
are unknown; DAG-10 metadata/watchdog and query tracing remain planned/reserved.
The existing Market Dashboard stays the default view. The November 1 closure
records 34 passing Console tests, including Work Operations. This is local test
evidence, not browser/deployment evidence. DAG-08/DAG-09 are locally completed; DAG-10 is pending.
See [source-bound acceptance and limits](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
See [API, SQL source and local handoff](../../database/diagnostics/p14/v2/README.md).

Omni Console is the private React operations UI for dataset metadata, read-only
queries, and Platform-owned job operations.

## Planned OPS order

Current source still opens on the existing Market Review widgets by default.
Owner-approved [OPS](../../docs/plans/OPS-operator-trust/README.md) plans to
replace that product order with **Job Operations → Data Health → small Market
Review** after the owning increments are implemented and verified. The shell
requires OPS-02, not OPS-03; Data Health remains unavailable until its API ships.

Job Operations will show truthful stage counts, daily jobs/minute as the primary
throughput unit, jobs/hour, jobs/day, duration percentiles, scheduler-outbox lag,
outstanding work, and guarded publish-drain estimates. Data Health will provide
manual bounded read-only EOD Parquet scans with exact provenance and no repair or
backfill. Scan results are cached in Query Service memory with visible scan/expiry times and exact provenance; eviction or restart is a cache miss, not proof of healthy data or durable scan history. Market Review will reuse the existing fixed code-owned widgets and bounded
Query Service contracts. Dataset Explorer remains secondary; Raw SQL is de-emphasized
and is not expanded by OPS.

## Existing Market Dashboard source

The current fixed, code-owned composition follows the historical
[dataset-component dashboard plan](../../docs/archive/plans/DASH-market-dashboard/README.md)
and is organized around canonical datasets such as `eod`, `signals`, and
`sector-features` rather than producer services. This source is retained for the
future small Market Review; it does not override OPS's order.

## API configuration

- `VITE_QUERY_SERVICE_URL` selects the Query Service origin.
- `VITE_PLATFORM_API_URL` selects the Platform origin or same-origin reverse
  proxy prefix. It defaults to `/api/platform`; that proxy must rewrite the
  prefix before forwarding `/api/v1/jobs/**` to Platform.
- `SYSTEM_OPERATOR_UUID` temporarily selects the UUID sent as `X-Omni-User` on
  Platform requests. It defaults to `b252fe62-80f3-4df9-9734-5dc549705a25` and
  must match Platform's value.
- During `nx run omni-console:serve`, Vite proxies the default `/api/platform`
  prefix to `OMNI_CONSOLE_PLATFORM_PROXY_TARGET`, which defaults to
  `http://localhost:8080`. The proxy removes any incoming `X-Omni-User` value
  and injects `SYSTEM_OPERATOR_UUID`.

The browser also sends the temporary UUID so direct `VITE_PLATFORM_API_URL`
requests work during this interim configuration. This is not an authentication
boundary: production deployments with real users must use the private reverse
proxy to remove client-provided values and inject the authenticated operator
identity on both Query Service and Platform requests. See
[temporary system operator UUID technical debt](../../docs/technical-debt/003-system-operator-uuid.md).

## Jobs tab

The Jobs tab is read-only: catalog, search, stored schedule information, dependencies
and recent execution history. Generic operator triggering, legacy audit polling
and Dataset Explorer metadata-sync actions remain deferred under TD-017. The old
trigger POST is removed; the audit GET remains authenticated HTTP 410. Console
does not call either route. Bounded backfill creation and request polling live in
Work Operations as described above. Dataset
browsing, partition selection and query preview remain. Manual Data Health scans
are planned under OPS-03, not an available view in the current App navigation.
Future manual metadata refresh requires owner-approved trigger/API/audit support;
do not substitute direct Kafka, storage writes or scheduler state changes.

Historical QUERY evidence below predates the DAG-03.d owner deferral.

QUERY acceptance is verified through the defined Nx targets:

```bash
nx run omni-console:lint
nx run omni-console:typecheck
nx run omni-console:test
nx run omni-console:build
```

Navigation uses view paths such as /requests, /requests/:id and /sector-scanner?source=query.
Legacy ?view links still load. Serve index.html on direct navigation as in the nginx template.
The history selector filters terminal requests by finish time. Active totals span all ages.
Recorded execution time excludes open intervals. See [request timing](../../docs/references/014-atomic-request-polling.md).

The left menu groups Operations, Data and Market into tabs. Switching tabs keeps the current page open. Arrow keys, Home and End move between groups. Selecting a destination or following browser history restores its group.
Menu destinations are links. Open them in a new tab or copy their URLs using the browser.

The Omni Console title links to /dashboard. Collapse the sidebar with its top button.
Drag the desktop divider or focus it and use Left/Right. The browser remembers width
and visibility when storage is available. Replace public/favicon.svg to change the icon.

In Backfill Calendar, **Year or month range** shows the effective date range and
scope before you open the review form. In sector view, select the sector rows
first. Changing the scope resets the picker. The coverage grid remains monthly.
The current year ends at today's Vietnam date. Ranges must fit 366 calendar days
and the existing server work limits. No automatic split or provider submission occurs on selection.

### Listings Management

Open /listing-import or /?view=listing-import. The Directory uses the latest VSDC
observation per ISIN. Counts cover all observed securities regardless of filter.
Search by ticker, ISIN or name. Transfers filters by destination exchange.
Sync history shows 20 recent requests in Vietnam time. While a sync is pending
or running the page refreshes every five seconds. Only Sync Listings submits work.
When refresh fails, the summary identifies any retained totals and sync status
as the last loaded values. An empty later page offers a return to earlier results.
After a transient polling failure during an active sync, the Console retries
the read up to three times. Refresh remains available after automatic retries.

### Dispatch performance

Operations → Diagnostics shows Output Contention, Dispatch Latency and Dependency Waiting
for the current request page and creation window. Refresh or change the window to resample.
The search and status controls below the panel apply only to the attempts table.
Shared attempts can recur across pages. Never sum the pages.
Dispatch latency shows the number measured for the creation-to-publish interval.
Missing timings and unavailable shares display as a dash. A measured zero displays as zero.

## Entry review

Open Market → Entry Intelligence at `/entry`. Paste one row per symbol, for
example `TNG,19000,21000,20000,2026-01-05`. Use raw VND per share, a weekday
in Vietnam and five CSV or five whitespace fields. Confirm holidays and
corporate actions with the exchange. The gap is relative to the nearest edge
and zero inside. Very small prices or large deviations need confirmation.

Save up to 30 sessions in browser storage. Restore retains the original source.
Reuse zones clears the close. Research notes are optional, local and separate
from the download. Ratios use user-supplied figures and a dated filing.

Optional Fill closes uses the configured Query Service only on request.
Confirm the raw source unit and supply the session and zones, for example
`TNG,19000,21000,,2026-01-05`. The catalog must expose a unique READY eod
partition by code with date and close columns. The reader pins each version,
checks the result and fails the whole batch on missing or ambiguous data.
The limits are 30 symbols, 10,000 catalog entries and 60 seconds. This does
not schedule ingestion or activate a market structure pipeline.

Download exports `omni-close-v1` with session, prices and additive currency
(VND), unit (per-share), adjusted (false) and source (manual or omni-query).
Personal Hub imports the file locally. No portfolio or research notes are sent.

Query downloads retain per-symbol dataVersions, sourceUnit and fetchedAt in UTC.
Editing input or reusing zones clears that evidence. Older saved rows open as manual.
The timeout aborts HTTP reads and requests cancellation for a known query ID.

### Compare a valuation before changing a zone

In a symbol's research panel, open Scenario valuation. Use estimates with
one publication cutoff, horizon, currency and share basis. Derive bear, base
and bull values outside the panel from earnings or book value multiples.
Check the assumptions against mine life and licenses for quarries, project
collections for contractors, sustainable ROE for financial firms, normalized
commodity margins for producers, and terminal cash flows for ports.

Enter the three values in whole VND per share and subjective probabilities
totaling 100%. The panel weights values before rounding and applies the
larger discount to the lower edge. For example, 100, 150 and 200 with
20%, 50% and 30% give 155. Discounts of 10% and 20% give 124–140 after
rounding. Missing or inconsistent inputs suppress the result.

The calculation resets on a session change or when the panel unmounts.
Copy a zone into the watch manually only after checking the downside and
the thesis. Do not use a twelve-month estimate as a short-term exit target.
Scenarios do not affect saved research, Query Service or close downloads.

### Use case: sector valuation and portfolio stress

An investor wants to test a delayed property recovery before reallocating
capital. The existing panel accepts external per-share values. The following
is a research workflow and acceptance specification. Sector calculations,
portfolio aggregation and simulation run outside the console today.

For each scenario, record the source, observation date, units, forecast date,
discount rate where applicable and the driver that would invalidate the case.
Use a primary model and a cross-check. Investigate differences before using
the result. Never add two valuations of the same asset.

| Business    | Primary model and checks                                                                                                                                                                                                                                      |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Quarries    | Estimate NAV from discounted mine cash flows capped by recoverable reserves and permit life. Branch on renewal, delays and rehabilitation costs. Cross-check normalized P/E.                                                                                  |
| Contractors | Convert signed backlog to revenue by completion schedule. Model margins, collection delays, provisions and working capital in DCF. Compare normalized P/E.                                                                                                    |
| Banks       | Add discounted residual income (earnings less cost of equity on opening book) and continuing value to opening equity. Check stable P/B = (ROE − g) / (cost of equity − g), only for sustainable growth below cost of equity. Stress credit costs and funding. |
| Brokers     | Apply cycle-adjusted P/B to diluted book value. Link sustainable ROE to turnover, margin balances, spreads and trading losses.                                                                                                                                |
| Ports       | Sum ownership-adjusted terminal DCFs using throughput, tariffs, capacity ramp and reinvestment. Reconcile corporate costs, debt and non-operating assets once.                                                                                                |
| Metals      | Model mine NAV from recoverable tonnage, realized commodity prices, FX, unit costs and sustaining capex. Check net debt under a price reversal.                                                                                                               |
| Apparel     | Apply forward P/E to recurring EPS derived from orders, utilization and margins. Stress funding costs.                                                                                                                                                        |
| Rubber      | Stress selling prices, mature acreage, yield and unit costs. Compare mid-cycle earnings with plantation NAV excluding duplicate land and timber proceeds.                                                                                                     |

Reconcile enterprise to equity value where needed, then divide by diluted
shares on a consistent corporate-action basis. Flag missing inputs. If a
permit outcome already determines a branch, do not haircut it twice.

### Use case: shared downside across holdings

1. Choose planned fills or confirmed positions, a common reference date,
   cash, costs and a horizon. Exclude watch-only names and unselected
   alternatives. Check that opening cash plus positions reconciles to NAV.
2. Run a flat control, delayed construction and collections, then a joint
   credit and liquidity shock. Record a signed return per holding and
   scenario. Distinguish export or commodity shocks from property exposure.
   Use one shared scenario per portfolio. Do not compound a price shock
   with a valuation move that already captures it.
3. Report closing NAV = cash + sum(position value × (1 + return)) net of
   incremental costs. Show loss per holding, total return against opening
   NAV and the impact of redeployment versus holding cash. For an early
   exit, replace shares with net proceeds exactly once before the next
   phase. Never count planned deposits as gains.
4. For a future Monte Carlo run, record the seed, sample count, calibrated
   factor distributions, dependence assumptions and data window. Draw
   common factors once per path, then company-specific residuals. Report
   median NAV, fifth percentile and mean loss in the worst 5% of paths.
   Without calibration, keep deterministic scenarios and omit odds.

Acceptance example in arbitrary units: 20 cash and holdings of 50 and 30
with shocks of −20% and −10% give 87, a loss of 13. With zero shocks
and zero fees NAV remains 100. Selling the second holding at par before
the shock gives 90. Reject missing shocks for funded positions, negative
cash in an unlevered plan and allocations exceeding available proceeds.
