# Backfill Calendar local prototype

The Console reads monthly coverage through Platform. Coverage uses a PostgreSQL snapshot, while the running badge and day diagnostics use current attempts and dependency edges. The Console shows the snapshot and observation timestamps separately and flags a change in the READY revision.

## Local setup

[Flyway V29](../../migrations/V29__backfill_calendar_read_model.sql) manages the
schema, materialized view, indexes and snapshot table. It adopts an existing
matching prototype without replacing the populated snapshot. An incompatible
definition fails migration for review. `create-prototype.sql` describes the
legacy prototype used by the adoption fixture.

[Flyway V30](../../migrations/V30__backfill_calendar_refresh.sql) adds the
shared refresh operation. With the `dev` profile, Platform submits one refresh
after startup. It populates a missing snapshot, refreshes an older READY
revision, or leaves a current snapshot alone. Platform can serve other requests
while the task runs. A failed refresh leaves the prior snapshot available.

Platform can check the snapshot on a schedule in any runtime profile except
`test`. Set `BACKFILL_CALENDAR_REFRESH_CRON="0 * * * * *"` for one check per
minute. The default `-` disables scheduled checks. For local Docker Compose,
put the setting in the root `.env` read by the Platform service and recreate
that service with the matching build. The same environment setting works with
other Platform deployments.

Each check calls `backfill_calendar.refresh_snapshot(false)`. It skips a current
snapshot and uses a PostgreSQL advisory lock to keep concurrent callers from
refreshing together. Platform queues at most one refresh per instance and keeps
serving the previous snapshot during a refresh. The Platform database role needs
permission to execute the V30 function, refresh the Calendar materialized view,
and write its snapshot metadata. A successful scheduled refresh updates Calendar
coverage on the next Console read.

For manual use, including profiles outside dev, run the following as the
Calendar object owner. For the repository's local PostgreSQL container, run
from the workspace root.

```powershell
Get-Content -Raw database/diagnostics/backfill-calendar/refresh-prototype.sql |
  docker exec -i postgres psql -X -U postgres -d omni -v ON_ERROR_STOP=1
```

Open **Work Operations** in the Console served by the matching Platform build.
Select a goal, preset when applicable, sector level and sectors. Use **New backfill**
to open the existing form. Coverage reports that the snapshot has not been
initialized until the first materialization commits. Missing or unreadable
objects produce a separate unavailable response. Both read routes use the
existing Platform operator boundary.

Calendar rereads monthly coverage, current running attempts and the selected
day's details every 30 seconds while the tab is visible. Returning to the tab
reads immediately. **Refresh** rereads existing coverage. **Refresh snapshot**
asks Platform to initialize or update the PostgreSQL snapshot and reloads
coverage after the response. The same database lock coordinates this action
with scheduled refresh. The button is available when the snapshot is missing.

Calendar marks official whole-market weekday closures in the date view and
omits them from the sector grid. They contribute no coverage and Platform omits
them from Indicators and Signals backfills, including ranges that span a
closure. The bundled [market calendar](../../../apps/core/src/main/resources/calendar/vietnam-market-closures.txt)
contains announced closures for 2026 and 2027 and records the exchange notices
used to maintain it. For other years, weekends are excluded and any additional
closures require an explicit calendar entry. Exchange- or symbol-specific
halts are outside this list.

**By sector** ranks sectors by the number of missing symbols on the focused day.
Click a cell to inspect the sector and day, or drag between cells to select a
rectangle of sectors and dates. Shift-click also extends the selection. Checking
the first sector row selects the whole month by default. **Select whole month**
restores that range after a custom selection. Future weekdays remain visible
and disabled. For the current month the range ends at the Vietnam business date.
Choose **Backfill selection** to confirm the sectors and inclusive date range.

In **By date**, drag across business dates or use Shift-click to select an
inclusive range. Choose **Backfill selected dates** to open confirmation with
the current sector filter. With **All sectors**, select the sectors in the form.
The **Backfill this day** and **Backfill this month** shortcuts are also available.

In either view, Ctrl-click (Command-click on macOS) toggles individual cells.
Choose a selected date and **Backfill selected day** to confirm that date and
its selected sectors. For a selection spanning multiple dates, confirm each
date separately.

The existing backfill endpoint applies normal admission and graph limits after
the operator confirms the scope and policy.

The optional `bySector=true` flag on the monthly coverage read returns
per-sector rows alongside the existing union totals. The selected-day route can
return the first 40 missing symbols with `includeMissing=true`, using the same
materialized view and exact work identities as coverage.

Run [refresh-prototype.sql](refresh-prototype.sql) with the same connection and
owner after a batch when a newer snapshot is needed. The script locks refresh
per transaction, populates a new view normally, and refreshes an existing view
concurrently. It commits the data, revision and timestamp together.

```powershell
Get-Content -Raw database/diagnostics/backfill-calendar/refresh-prototype.sql |
  docker exec -i postgres psql -X -U postgres -d omni -v ON_ERROR_STOP=1
```

Console polling rereads stored coverage and flags a newer READY revision. When
needed, use **Refresh snapshot** or the database-owner refresh script.
Apply approved database role management for a non-owner Platform reader to
access the schema and its two read objects.

## Local measurement on 2026-11-28

- The running PostgreSQL database populated 5,961 READY work rows. The MV and its indexes occupied about 1.9 MiB.
- The month SQL used 33,268 expected keys for October Indicators based on active level-two symbols and listing dates. It used persisted work IDs for matching rows and synthetic keys for misses. Ten reads took 30–71 ms over psql, with no active backfill attempt in the sample. This measures the query, excluding Platform identity generation, JSON transfer in an HTTP request, and the browser.
- Concurrent refresh took 30.3 s with the default planner and 12.7 s in a separate session-local experiment with JIT and nested loops disabled. The supplied refresh script preserves the default planner. Each refresh recomputes the full view.
- 263 of 264 Signals remained `Policy unknown` because their frozen canonical inputs lack historical READY promotion proofs. This does not reduce coverage for the currently READY Signals themselves.

See the [review plan](../../../docs/development/backfill-calendar-review-prompt.md) for exact-day lineage, snapshot boundaries and further verification.
