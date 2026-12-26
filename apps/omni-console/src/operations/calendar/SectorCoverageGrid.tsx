import { PeriodPicker } from './PeriodPicker';
import { useEffect, useRef, useState } from 'react';
import type { BackfillSector } from '../types';
import { CalendarCellSelection } from './CalendarCellSelection';
import { CalendarLegend, CalendarMonth } from './CalendarGrid';
import type { CalendarCoverage } from './calendarApi';
import {
  coverageLabels,
  coverageStatus,
  monthRange,
  monthWeekdays,
  orderedDateRange,
  toggleSelection,
} from './calendarDisplay';
import { useCalendarDrag } from './useCalendarDrag';

interface Cell {
  sector: string;
  day: string;
}

function readCell(cell: HTMLElement): Cell | null {
  const { day, sector } = cell.dataset;
  return day && sector ? { day, sector } : null;
}

export function SectorCoverageGrid({
  month,
  coverage,
  catalog,
  focusedDay,
  inspectedSector,
  onMonth,
  onInspect,
  onBackfill,
}: {
  month: string;
  coverage: CalendarCoverage | null;
  catalog: BackfillSector[] | null;
  focusedDay: string | undefined;
  inspectedSector: string | null;
  onMonth: (month: string) => void;
  onInspect: (day: string, sector?: string) => void;
  onBackfill: (sectors: string[], from: string, to: string) => void;
}) {
  const [onlyIncomplete, setOnlyIncomplete] = useState(true);
  const [selected, setSelected] = useState<string[]>([]);
  const [range, setRange] = useState<{ from: string; to: string }>();
  const [pickedCells, setPickedCells] = useState<Map<string, string[]> | null>(
    null
  );
  const anchor = useRef<Cell>(null);
  const table = useRef<HTMLDivElement>(null);
  const drag = useCalendarDrag('td[data-day][data-sector]', (start, end) => {
    const from = readCell(start);
    const to = readCell(end);
    if (!from || !to) return;
    anchor.current = from;
    selectRectangle(from, to);
  });

  const coveredDates = new Set(coverage?.days.map(({ day }) => day));
  const dates = coverage
    ? monthWeekdays(month)
        .filter((day) => !coverage.marketClosures?.includes(day))
        .map((day) => ({
          day,
          future: day > coverage.today,
          unavailable: !coveredDates.has(day) || day > coverage.today,
        }))
    : [];
  const names = new Map(catalog?.map(({ code, name }) => [code, name]));
  const sectors = (coverage?.sectors ?? []).map(({ code, days }) => {
    const values = new Map(days.map((value) => [value.day, value]));
    const focused = focusedDay ? values.get(focusedDay) : undefined;
    return {
      code,
      name: names.get(code) ?? code,
      values,
      missing: focused ? focused.expected - focused.ready : 0,
    };
  });
  const rows = sectors
    .filter(({ missing }) => !onlyIncomplete || missing > 0)
    .sort((a, b) => b.missing - a.missing || a.name.localeCompare(b.name));
  const wholeMonth =
    coverage && monthRange(month, coverage.today, coverage.marketClosures);
  const selectedRange = range ?? wholeMonth;
  const validSelection =
    selected.length > 0 &&
    selected.length <= 100 &&
    coverage &&
    selectedRange &&
    selectedRange.to <= coverage.today &&
    selectedRange;
  const pickedDays =
    pickedCells &&
    dates.flatMap(({ day, unavailable }) => {
      const count = pickedCells.get(day)?.length ?? 0;
      return !unavailable && count ? [{ day, count }] : [];
    });
  const hasDates = dates.length > 0;

  useEffect(() => {
    const wrapper = table.current;
    const column = wrapper?.querySelector<HTMLElement>('[data-focused-day]');
    const frozen = wrapper?.querySelector('thead th:nth-child(2)');
    if (!wrapper || !column || !frozen) return;
    const cell = column.getBoundingClientRect();
    if (cell.right > wrapper.getBoundingClientRect().right) {
      wrapper.scrollLeft += cell.right - wrapper.getBoundingClientRect().right;
    } else if (cell.left < frozen.getBoundingClientRect().right) {
      wrapper.scrollLeft -= frozen.getBoundingClientRect().right - cell.left;
    }
  }, [focusedDay, hasDates]);

  function selectRectangle(from: Cell, to: Cell) {
    const first = rows.findIndex(({ code }) => code === from.sector);
    const last = rows.findIndex(({ code }) => code === to.sector);
    if (first < 0 || last < 0) return;
    setPickedCells(null);
    setSelected(
      rows
        .slice(Math.min(first, last), Math.max(first, last) + 1)
        .map(({ code }) => code)
    );
    setRange(orderedDateRange(from.day, to.day));
  }

  function toggleSector(code: string, checked: boolean) {
    setPickedCells(null);
    const next = checked
      ? [...selected, code]
      : selected.filter((value) => value !== code);
    if (!next.length) {
      anchor.current = null;
      setRange(undefined);
    }
    setSelected(next);
  }

  function isSelected(sector: string, day: string) {
    if (pickedCells) return pickedCells.get(day)?.includes(sector);
    return (
      selectedRange &&
      selected.includes(sector) &&
      selectedRange.from <= day &&
      day <= selectedRange.to
    );
  }

  function toggleCell({ sector, day }: Cell) {
    const next = new Map(pickedCells);
    if (!pickedCells && selectedRange) {
      for (const { code, values } of sectors) {
        if (!selected.includes(code)) continue;
        for (const date of values.keys()) {
          if (selectedRange.from <= date && date <= selectedRange.to) {
            next.set(date, [...(next.get(date) ?? []), code]);
          }
        }
      }
    }
    next.set(day, toggleSelection(next.get(day) ?? [], sector));
    setPickedCells(next);
    setSelected([]);
    setRange(undefined);
    anchor.current = { sector, day };
  }

  return (
    <section className="calendar-board" aria-label="Coverage by sector">
      <CalendarMonth month={month} onMonth={onMonth} />
      <div className="sector-matrix-toolbar">
        <strong>
          {focusedDay ? `Missing on ${focusedDay}` : 'Missing coverage'}
        </strong>
        <label>
          <input
            type="checkbox"
            checked={onlyIncomplete}
            onChange={(event) => setOnlyIncomplete(event.target.checked)}
          />{' '}
          Only incomplete
        </label>
      </div>
      <div className="sector-matrix-toolbar" aria-label="Backfill selection">
        {pickedDays ? (
          <CalendarCellSelection
            days={pickedDays}
            onBackfill={(day) => {
              const codes = pickedCells?.get(day);
              if (codes?.length && codes.length <= 100)
                onBackfill(codes, day, day);
            }}
            onClear={() => {
              anchor.current = null;
              setPickedCells(null);
            }}
          />
        ) : (
          <>
            <button
              type="button"
              disabled={!selected.length || !wholeMonth}
              onClick={() => {
                anchor.current = null;
                setRange(undefined);
              }}
            >
              Select whole month
            </button>
            {!selected.length && rows.length > 0 && (
              <span>
                Drag or Shift-click for a range. Ctrl-click to toggle cells.
              </span>
            )}
            {selected.length > 0 && selectedRange && (
              <span>
                {selected.length} sectors · {selectedRange.from} –{' '}
                {selectedRange.to}
              </span>
            )}
            <button
              type="button"
              disabled={!validSelection}
              onClick={() => {
                if (validSelection)
                  onBackfill(selected, validSelection.from, validSelection.to);
              }}
            >
              Backfill selection
            </button>
            {coverage && selected.length > 0 && selected.length <= 100 && (
              <PeriodPicker
                key={JSON.stringify([month, [...selected].sort()])}
                month={month}
                today={coverage.today}
                scope={selected
                  .map((code) => names.get(code) ?? code)
                  .join(', ')}
                onReview={(from, to) => onBackfill(selected, from, to)}
              />
            )}
            {selected.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  anchor.current = null;
                  setSelected([]);
                  setRange(undefined);
                }}
              >
                Clear
              </button>
            )}
            {selected.length > 100 && (
              <span role="status">Limit the selection to 100 sectors.</span>
            )}
          </>
        )}
      </div>
      {coverage && !coverage.sectors && (
        <p className="sector-matrix-empty" role="status">
          Sector coverage is unavailable. Check the Platform version.
        </p>
      )}
      {coverage?.sectors && !rows.length && (
        <p className="sector-matrix-empty">
          {onlyIncomplete && sectors.length
            ? 'All sectors are ready on this date.'
            : 'No sector coverage in this month.'}
        </p>
      )}
      {coverage?.sectors && dates.length > 0 && (
        <div
          className="sector-matrix-scroll"
          ref={table}
          tabIndex={0}
          aria-label="Scrollable sector coverage"
        >
          <table className="sector-matrix">
            <thead>
              <tr>
                <th scope="col">Sector</th>
                <th scope="col" aria-sort="descending">
                  Missing ↓
                </th>
                {dates.map(({ day, future, unavailable }) => (
                  <th
                    scope="col"
                    key={day}
                    data-focused-day={day === focusedDay || undefined}
                    data-future={future || undefined}
                  >
                    <button
                      type="button"
                      aria-label={
                        future
                          ? `${day}, future date`
                          : `Show missing on ${day}`
                      }
                      disabled={unavailable}
                      aria-pressed={day === focusedDay}
                      onClick={() => onInspect(day)}
                    >
                      {Number(day.slice(-2))}
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody {...drag.handlers}>
              {rows.map(({ code, name, values, missing }) => (
                <tr key={code}>
                  <th scope="row">
                    <label>
                      <input
                        type="checkbox"
                        aria-label={`Select ${name}`}
                        checked={selected.includes(code)}
                        onChange={(event) =>
                          toggleSector(code, event.target.checked)
                        }
                      />
                      {name}
                    </label>
                  </th>
                  <td>{missing}</td>
                  {dates.map(({ day: date, future }) => {
                    if (future)
                      return (
                        <td key={date} data-future>
                          <button
                            type="button"
                            disabled
                            aria-label={`${name}, ${date}, future date`}
                          >
                            —
                          </button>
                        </td>
                      );
                    const value = values.get(date);
                    if (!value) return <td key={date}>—</td>;
                    const state = coverageStatus(value);
                    const cell = { sector: code, day: date };
                    return (
                      <td key={date} data-day={date} data-sector={code}>
                        <button
                          type="button"
                          data-coverage={state}
                          data-inspected={
                            inspectedSector === code && focusedDay === date
                          }
                          aria-pressed={Boolean(isSelected(code, date))}
                          aria-label={`${name}, ${date}, ${value.ready} of ${
                            value.expected
                          } ready, ${coverageLabels[state]}${
                            value.running ? `, ${value.running} Running` : ''
                          }`}
                          onClick={(event) => {
                            if (drag.clickWasDrag(event)) return;
                            if (event.ctrlKey || event.metaKey) {
                              toggleCell(cell);
                              return;
                            }
                            const start = event.shiftKey
                              ? anchor.current ?? cell
                              : cell;
                            anchor.current = start;
                            selectRectangle(start, cell);
                            onInspect(date, code);
                          }}
                        >
                          {value.ready}/{value.expected}
                          {state === 'unknown' && (
                            <small aria-hidden="true"> ?</small>
                          )}
                          {state === 'mixed' && (
                            <small aria-hidden="true"> ±</small>
                          )}
                          {value.running > 0 && (
                            <span className="calendar-running">
                              ● {value.running}
                            </span>
                          )}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <CalendarLegend />
    </section>
  );
}
