import { PeriodPicker } from './PeriodPicker';
import { useEffect, useMemo, useState } from 'react';
import type {
  BackfillDraft,
  BackfillGoal,
  BackfillSector,
  BackfillSystemGroup,
} from '../types';
import { getBackfillGoals, getBackfillSectors } from '../api';
import { BackfillSystemGroupPicker } from '../BackfillSystemGroupPicker';
import { useSectorDropdown } from '../useSectorDropdown';
import { CalendarGrid } from './CalendarGrid';
import { SectorCoverageGrid } from './SectorCoverageGrid';
import { monthRange } from './calendarDisplay';
import {
  readCalendarDay,
  readCoverage,
  refreshCalendarSnapshot,
  type CalendarDayDetail,
  type CalendarCoverage,
  type CalendarGoal,
} from './calendarApi';
import './calendar.css';

const calendarGoals: { value: CalendarGoal; label: string }[] = [
  { value: 'SYNC_INDICATORS', label: 'Indicators' },
  { value: 'SYNC_SIGNALS', label: 'Signals' },
];
const calendarPollMs = 30_000;

function pollCalendar<T>(
  read: (signal: AbortSignal) => Promise<T>,
  onSuccess: (value: T) => void,
  onError: () => void
) {
  const abort = new AbortController();
  let pending = false;

  async function load() {
    if (abort.signal.aborted || pending || document.hidden) return;
    pending = true;
    try {
      const value = await read(abort.signal);
      if (!abort.signal.aborted) onSuccess(value);
    } catch {
      if (!abort.signal.aborted) onError();
    } finally {
      pending = false;
    }
  }

  void load();
  const timer = window.setInterval(load, calendarPollMs);
  document.addEventListener('visibilitychange', load);
  return () => {
    abort.abort();
    window.clearInterval(timer);
    document.removeEventListener('visibilitychange', load);
  };
}

const dateFormat = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
});
const timeFormat = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'Asia/Ho_Chi_Minh',
});

function localMonth() {
  const parts = new Intl.DateTimeFormat('en', {
    year: 'numeric',
    month: '2-digit',
    timeZone: 'Asia/Ho_Chi_Minh',
  }).formatToParts();
  return `${parts.find((part) => part.type === 'year')?.value}-${
    parts.find((part) => part.type === 'month')?.value
  }`;
}

export function BackfillCalendar({
  refreshToken,
  onRequest,
  onBackfill,
}: {
  refreshToken: number;
  onRequest: (id: string) => void;
  onBackfill?: (draft: BackfillDraft) => void;
}) {
  const [month, setMonth] = useState(localMonth);
  const [bySector, setBySector] = useState(false);
  const [inspectedSector, setInspectedSector] = useState<string | null>(null);
  const [requestedGoal, setRequestedGoal] =
    useState<CalendarGoal>('SYNC_INDICATORS');
  const [goals, setGoals] = useState<BackfillGoal[] | null>(null);
  const [goalError, setGoalError] = useState(false);
  const [preset, setPreset] = useState('');
  const [level, setLevel] = useState(2);
  const [groupMode, setGroupMode] = useState(false);
  const [systemGroup, setSystemGroup] = useState<BackfillSystemGroup | null>(
    null
  );
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [catalog, setCatalog] = useState<BackfillSector[] | null>(null);
  const [catalogError, setCatalogError] = useState(false);
  const [revision, setRevision] = useState(0);
  const [refreshingSnapshot, setRefreshingSnapshot] = useState(false);
  const [snapshotNotice, setSnapshotNotice] = useState<{
    message: string;
    error?: boolean;
  }>();
  const [selected, setSelected] = useState<string | null>(null);
  const [result, setResult] = useState<{
    key: string;
    coverage?: CalendarCoverage;
    error?: boolean;
  } | null>(null);
  const [detail, setDetail] = useState<{
    key: string;
    value?: CalendarDayDetail;
    error?: boolean;
  } | null>(null);
  const sectorDropdown = useSectorDropdown();

  useEffect(() => {
    if (groupMode) return;
    const abort = new AbortController();
    setCatalog(null);
    setCatalogError(false);
    Promise.resolve()
      .then(() => getBackfillSectors(level, abort.signal))
      .then((sectors) => {
        if (!abort.signal.aborted) setCatalog(sectors);
      })
      .catch(() => {
        if (!abort.signal.aborted) setCatalogError(true);
      });
    return () => abort.abort();
  }, [groupMode, level, revision]);

  useEffect(() => {
    const abort = new AbortController();
    setGoalError(false);
    Promise.resolve()
      .then(() => getBackfillGoals(abort.signal))
      .then((values) => {
        if (!abort.signal.aborted) setGoals(values);
      })
      .catch(() => {
        if (!abort.signal.aborted) setGoalError(true);
      });
    return () => abort.abort();
  }, [revision]);

  const availableGoals = calendarGoals.filter((option) =>
    goals?.some((value) => value.goal === option.value && value.targets.length)
  );
  const goal = availableGoals.some((option) => option.value === requestedGoal)
    ? requestedGoal
    : availableGoals[0]?.value ?? requestedGoal;
  const targets = goals?.find((value) => value.goal === goal)?.targets ?? [];
  const targetDefinitionId =
    targets.find((target) => target.targetDefinitionId === preset)
      ?.targetDefinitionId ?? targets[0]?.targetDefinitionId;

  const filter = useMemo(
    () => ({
      month,
      goal,
      level,
      sectors: [...selectedCodes].sort(),
      systemGroupId: groupMode ? systemGroup?.id : undefined,
      targetDefinitionId,
      bySector,
    }),
    [
      month,
      goal,
      level,
      selectedCodes,
      targetDefinitionId,
      bySector,
      groupMode,
      systemGroup?.id,
    ]
  );
  const waitingForGroup = groupMode && !systemGroup;
  const key = JSON.stringify([filter, revision, refreshToken]);
  const monthResult = !waitingForGroup && result?.key === key ? result : null;
  const coverage = monthResult?.coverage ?? null;
  const failed = monthResult?.error && !coverage;
  const latestDays = coverage ? [...coverage.days].reverse() : [];
  const focused =
    coverage?.days.find(
      (value) => value.day === selected && value.expected > 0
    ) ??
    (!bySector ? latestDays.find((value) => value.ready > 0) : undefined) ??
    latestDays.find((value) => value.expected > 0);
  const sector = bySector
    ? coverage?.sectors?.find((item) => item.code === inspectedSector)
    : undefined;
  const day = bySector
    ? sector?.days.find((value) => value.day === focused?.day)
    : focused;
  const detailKey = day ? JSON.stringify([key, day.day, sector?.code]) : null;
  const detailFilter = useMemo(
    () => (sector?.code ? { ...filter, sectors: [sector.code] } : filter),
    [filter, sector?.code]
  );
  const fullMonth =
    coverage && monthRange(month, coverage.today, coverage.marketClosures);

  useEffect(() => {
    if (!filter.targetDefinitionId || waitingForGroup) return;
    return pollCalendar(
      (signal) => readCoverage(filter, signal),
      (coverage) => setResult({ key, coverage }),
      () =>
        setResult((previous) => ({
          key,
          coverage: previous?.key === key ? previous.coverage : undefined,
          error: true,
        }))
    );
  }, [filter, key, waitingForGroup]);

  const dayDate = day?.day;
  useEffect(() => {
    if (!detailKey || !dayDate) return;
    return pollCalendar(
      (signal) => readCalendarDay(detailFilter, dayDate, signal),
      (value) => setDetail({ key: detailKey, value }),
      () =>
        setDetail((previous) => ({
          key: detailKey,
          value: previous?.key === detailKey ? previous.value : undefined,
          error: true,
        }))
    );
  }, [detailFilter, detailKey, dayDate]);

  function changeMonth(value: string) {
    setSelected(null);
    setInspectedSector(null);
    setMonth(value);
  }

  async function refreshSnapshot() {
    setRefreshingSnapshot(true);
    setSnapshotNotice(undefined);
    try {
      const { status } = await refreshCalendarSnapshot();
      setSnapshotNotice({
        message:
          status === 'BUSY'
            ? 'A snapshot refresh is already running. Calendar will reload automatically.'
            : status === 'CURRENT'
            ? 'The coverage snapshot is already current.'
            : 'Coverage snapshot refreshed.',
      });
      setRevision((value) => value + 1);
    } catch (error) {
      setSnapshotNotice({
        message: error instanceof Error ? error.message : 'Snapshot refresh failed.',
        error: true,
      });
    } finally {
      setRefreshingSnapshot(false);
    }
  }

  function startBackfill(
    sectorCodes: string[],
    dateFrom: string,
    dateTo: string
  ) {
    if (!targetDefinitionId || waitingForGroup) return;
    onBackfill?.({
      goal,
      targetDefinitionId,
      ...(groupMode && systemGroup
        ? { systemGroup }
        : { sectorLevel: level, sectorCodes: [...sectorCodes].sort() }),
      dateFrom,
      dateTo,
    });
  }

  function toggleSector(code: string) {
    setSelectedCodes((codes) =>
      codes.includes(code)
        ? codes.filter((value) => value !== code)
        : codes.length < 100
        ? [...codes, code]
        : codes
    );
  }

  const dayResult = detail?.key === detailKey ? detail : null;
  const dayDetail = dayResult?.value;
  return (
    <section aria-label="Backfill calendar" className="backfill-calendar">
      <div className="calendar-filters">
        <div
          className="calendar-view-switch"
          role="group"
          aria-label="Coverage view"
        >
          <button
            type="button"
            aria-pressed={!bySector}
            onClick={() => setBySector(false)}
          >
            By date
          </button>
          <button
            type="button"
            aria-pressed={bySector}
            disabled={groupMode}
            onClick={() => setBySector(true)}
          >
            By sector
          </button>
        </div>
        <label>
          <span>Goal</span>
          <select
            value={goal}
            onChange={(event) => {
              setRequestedGoal(event.target.value as CalendarGoal);
              setPreset('');
            }}
          >
            {(availableGoals.length ? availableGoals : calendarGoals).map(
              (option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              )
            )}
          </select>
        </label>
        {targets.length > 1 && (
          <label>
            <span>Preset</span>
            <select
              value={targetDefinitionId}
              onChange={(event) => setPreset(event.target.value)}
            >
              {targets.map((target) => (
                <option
                  key={target.targetDefinitionId}
                  value={target.targetDefinitionId}
                >
                  {target.title || target.targetDefinitionId}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          <span>Phạm vi Calendar</span>
          <select
            value={groupMode ? 'system' : 'sectors'}
            onChange={(event) => {
              setGroupMode(event.target.value === 'system');
              setSystemGroup(null);
              setBySector(false);
              setInspectedSector(null);
              setSelected(null);
            }}
          >
            <option value="sectors">Sector theo cấp</option>
            <option value="system">Nhóm hệ thống</option>
          </select>
        </label>
        {groupMode ? (
          <BackfillSystemGroupPicker
            selected={systemGroup}
            onSelect={(group) => {
              setSelected(null);
              setSystemGroup(group);
            }}
          />
        ) : (
          <>
            <label>
              <span>Sector level</span>
              <select
                value={level}
                onChange={(event) => {
                  setSelectedCodes([]);
                  setLevel(Number(event.target.value));
                }}
              >
                {[1, 2, 3, 4].map((value) => (
                  <option key={value} value={value}>
                    Level {value}
                  </option>
                ))}
              </select>
            </label>
            <details className="calendar-sector" ref={sectorDropdown}>
              <summary aria-label="Filter sectors">
                {selectedCodes.length === 1
                  ? catalog?.find((sector) => sector.code === selectedCodes[0])
                      ?.name ?? selectedCodes[0]
                  : selectedCodes.length
                  ? `${selectedCodes.length} sectors`
                  : 'All sectors'}
              </summary>
              <div className="calendar-sector-options">
                <button
                  type="button"
                  onClick={() => {
                    setSelectedCodes([]);
                    const dropdown = sectorDropdown.current;
                    if (dropdown) {
                      dropdown.open = false;
                      dropdown.querySelector('summary')?.focus();
                    }
                  }}
                >
                  All sectors
                </button>
                {catalogError && (
                  <button
                    type="button"
                    onClick={() => setRevision((value) => value + 1)}
                  >
                    Retry loading sectors
                  </button>
                )}
                {!catalogError && catalog === null && (
                  <span role="status">Loading sectors…</span>
                )}
                {catalog?.length === 0 && (
                  <span role="status">No sectors available at this level.</span>
                )}
                {catalog?.map((sector) => (
                  <label key={sector.code}>
                    <input
                      type="checkbox"
                      checked={selectedCodes.includes(sector.code)}
                      disabled={
                        selectedCodes.length >= 100 &&
                        !selectedCodes.includes(sector.code)
                      }
                      onChange={() => toggleSector(sector.code)}
                    />
                    <span>{sector.name}</span>
                  </label>
                ))}
              </div>
            </details>
          </>
        )}
        {!bySector && onBackfill && coverage && targetDefinitionId && (
          <PeriodPicker
            key={JSON.stringify(filter)}
            month={month}
            today={coverage.today}
            scope={
              groupMode && systemGroup
                ? `${systemGroup.name} (${systemGroup.memberCount} securities)`
                : `Level ${level} · ${
                    filter.sectors.join(', ') || 'All sectors'
                  }`
            }
            onReview={(from, to) => startBackfill(filter.sectors, from, to)}
          />
        )}
        <span className="calendar-scope">Coverage uses current listings</span>
        {!bySector && onBackfill && (
          <button
            type="button"
            disabled={!fullMonth}
            onClick={() => {
              if (fullMonth)
                startBackfill(filter.sectors, fullMonth.from, fullMonth.to);
            }}
          >
            Backfill this month
          </button>
        )}
        <button
          type="button"
          className="calendar-refresh"
          onClick={() => setRevision((value) => value + 1)}
        >
          Refresh
        </button>
        <button
          type="button"
          className="calendar-refresh"
          disabled={refreshingSnapshot}
          onClick={refreshSnapshot}
        >
          {refreshingSnapshot ? 'Refreshing snapshot…' : 'Refresh snapshot'}
        </button>
      </div>
      {snapshotNotice && (
        <p role={snapshotNotice.error ? 'alert' : 'status'}>
          {snapshotNotice.message}
        </p>
      )}
      {!!coverage?.marketClosures?.length && bySector && (
        <p className="calendar-scope">
          Market closed: {coverage.marketClosures.join(', ')}
        </p>
      )}
      {(failed || goalError) && (
        <p role="alert">
          Coverage unavailable. Check Platform and the PostgreSQL snapshot.
        </p>
      )}
      {coverage && monthResult?.error && (
        <p role="status">
          Calendar refresh failed. Showing the last successful update.
        </p>
      )}
      {!failed && !goalError && !coverage && (
        <p
          role="status"
          className={
            !waitingForGroup && (goals === null || targetDefinitionId)
              ? 'busy-indicator'
              : undefined
          }
        >
          {waitingForGroup
            ? 'Chọn nhóm hệ thống để xem coverage.'
            : goals !== null && !targetDefinitionId
            ? 'No active backfill preset for this goal.'
            : 'Loading calendar…'}
        </p>
      )}
      <div className="calendar-layout">
        {bySector ? (
          <SectorCoverageGrid
            key={JSON.stringify(filter)}
            month={month}
            coverage={coverage}
            catalog={catalog}
            focusedDay={focused?.day}
            inspectedSector={inspectedSector}
            onMonth={changeMonth}
            onInspect={(date, code) => {
              setSelected(date);
              if (code) setInspectedSector(code);
            }}
            onBackfill={startBackfill}
          />
        ) : (
          <CalendarGrid
            key={JSON.stringify(filter)}
            month={month}
            coverage={coverage}
            selected={day?.day ?? null}
            onMonth={changeMonth}
            onSelect={setSelected}
            onBackfill={
              onBackfill &&
              ((from, to) => startBackfill(filter.sectors, from, to))
            }
          />
        )}
        <aside className="calendar-inspector" aria-label="Selected day">
          {day ? (
            <>
              <h4>
                {sector
                  ? catalog?.find((item) => item.code === sector.code)?.name ??
                    sector.code
                  : dateFormat.format(new Date(`${day.day}T00:00:00Z`))}
              </h4>
              {sector && (
                <p>{dateFormat.format(new Date(`${day.day}T00:00:00Z`))}</p>
              )}
              <strong className="calendar-total">
                {sector
                  ? `${day.expected - day.ready} symbols missing`
                  : `${day.ready} of ${day.expected} ready`}
              </strong>
              {sector && (
                <p>
                  {day.ready} of {day.expected} ready
                </p>
              )}
              <progress
                aria-label="Day coverage"
                value={day.ready}
                max={day.expected}
              />
              {!dayDetail && (
                <p
                  role="status"
                  className={dayResult?.error ? undefined : 'busy-indicator'}
                >
                  {dayResult?.error
                    ? 'Job status unavailable.'
                    : 'Loading job status…'}
                </p>
              )}
              {dayDetail && dayResult?.error && (
                <p role="status">
                  Job status refresh failed. Showing the last successful update.
                </p>
              )}
              {dayDetail?.attempts.length === 0 && (
                <p>No unfinished attempts or latest failures in scope.</p>
              )}
              <ul className="calendar-attempts">
                {dayDetail?.attempts.map((attempt) => (
                  <li key={attempt.attemptId} data-stage={attempt.stage}>
                    <strong>
                      {attempt.workKey} · {attempt.stage}
                    </strong>
                    <span>
                      {attempt.service} / {attempt.jobType}
                    </span>
                    {attempt.stage === 'Waiting upstream' &&
                      attempt.upstreamJobType && (
                        <span>Waiting for {attempt.upstreamJobType}</span>
                      )}
                    <span>
                      Since {timeFormat.format(new Date(attempt.since))} ICT
                    </span>
                    <button
                      type="button"
                      onClick={() => onRequest(attempt.requestId)}
                    >
                      View request
                    </button>
                  </li>
                ))}
              </ul>
              {dayDetail?.truncated && <p>Showing the first 40 attempts.</p>}
              {sector && Boolean(dayDetail?.missingSymbols?.length) && (
                <div>
                  <h5>Missing symbols</h5>
                  <ul className="calendar-missing-symbols">
                    {dayDetail?.missingSymbols?.map((symbol) => (
                      <li key={symbol}>{symbol}</li>
                    ))}
                  </ul>
                  {dayDetail?.missingTruncated && (
                    <p>Showing the first 40 symbols.</p>
                  )}
                </div>
              )}
              {onBackfill && (
                <button
                  type="button"
                  className="calendar-backfill-action"
                  onClick={() =>
                    startBackfill(
                      sector ? [sector.code] : filter.sectors,
                      day.day,
                      day.day
                    )
                  }
                >
                  {sector ? 'Backfill this sector/day' : 'Backfill this day'}
                </button>
              )}
            </>
          ) : (
            <p>
              {bySector
                ? 'Select a sector and day to inspect coverage.'
                : 'Select a day to inspect coverage and job status.'}
            </p>
          )}
        </aside>
      </div>
      {coverage && (
        <p className="calendar-clocks">
          <span>
            Coverage snapshot {timeFormat.format(new Date(coverage.snapshotAt))}{' '}
            ICT{coverage.snapshotStale ? ' · READY changed since snapshot' : ''}
          </span>
          <span>
            Job status checked{' '}
            {timeFormat.format(new Date(coverage.observedAt))} ICT
          </span>
        </p>
      )}
    </section>
  );
}
