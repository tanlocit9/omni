import { useRef, useState } from 'react';
import type { CalendarCoverage } from './calendarApi';
import { CalendarCellSelection } from './CalendarCellSelection';
import {
  coverageLabels,
  coverageStatus,
  monthFormat,
  orderedDateRange,
  shiftMonth,
  toggleSelection,
} from './calendarDisplay';
import { useCalendarDrag } from './useCalendarDrag';

const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export function CalendarMonth({
  month,
  onMonth,
}: {
  month: string;
  onMonth: (value: string) => void;
}) {
  return (
    <div className="calendar-month">
      <button
        type="button"
        aria-label="Previous month"
        onClick={() => onMonth(shiftMonth(month, -1))}
      >
        ‹
      </button>
      <h4>{monthFormat.format(new Date(`${month}-01T00:00:00Z`))}</h4>
      <button
        type="button"
        aria-label="Next month"
        onClick={() => onMonth(shiftMonth(month, 1))}
      >
        ›
      </button>
    </div>
  );
}

export function CalendarLegend() {
  return (
    <ul className="calendar-legend" aria-label="Coverage legend">
      {Object.entries(coverageLabels).map(([key, label]) => (
        <li key={key}>
          <span aria-hidden="true" data-coverage={key} />
          {label}
        </li>
      ))}
      <li>
        <span className="calendar-legend-running" aria-hidden="true" />
        Running
      </li>
    </ul>
  );
}

export function CalendarGrid({
  month,
  coverage,
  selected,
  onMonth,
  onSelect,
  onBackfill,
}: {
  month: string;
  coverage: CalendarCoverage | null;
  selected: string | null;
  onMonth: (month: string) => void;
  onSelect: (date: string) => void;
  onBackfill?: (from: string, to: string) => void;
}) {
  const [range, setRange] = useState<ReturnType<typeof orderedDateRange>>();
  const [pickedDays, setPickedDays] = useState<string[] | null>(null);
  const anchor = useRef<string | null>(null);
  const drag = useCalendarDrag('button[data-day]', (start, end) => {
    const from = start.dataset.day;
    const to = end.dataset.day;
    if (!from || !to) return;
    setPickedDays(null);
    anchor.current = from;
    setRange(orderedDateRange(from, to));
  });
  const first = new Date(`${month}-01T00:00:00Z`);
  const firstColumn = (first.getUTCDay() + 6) % 7;
  const last = new Date(`${shiftMonth(month, 1)}-01T00:00:00Z`);
  last.setUTCDate(0);
  const total = Math.ceil((firstColumn + last.getUTCDate()) / 7) * 7;
  const days = new Map(coverage?.days.map((day) => [day.day, day]));
  const activeRange =
    range && days.get(range.from)?.expected && days.get(range.to)?.expected
      ? range
      : undefined;
  const picked = pickedDays?.filter((date) => days.get(date)?.expected).sort();
  return (
    <section className="calendar-board" aria-label="Monthly coverage">
      <CalendarMonth month={month} onMonth={onMonth} />
      <div className="calendar-grid" {...drag.handlers}>
        {weekdays.map((label) => (
          <span className="calendar-weekday" key={label}>
            {label}
          </span>
        ))}
        {Array.from({ length: total }, (_, index) => {
          const number = index - firstColumn + 1;
          if (number < 1 || number > last.getUTCDate())
            return (
              <span aria-hidden="true" className="calendar-day" key={index} />
            );
          const date = `${month}-${String(number).padStart(2, '0')}`;
          if (coverage?.marketClosures?.includes(date))
            return (
              <span
                className="calendar-day calendar-outside"
                key={date}
                aria-label={`${date}, Market closed`}
              >
                <strong>{number}</strong>
                <span className="calendar-count">Market closed</span>
              </span>
            );
          const day = days.get(date);
          if (!day || day.expected === 0)
            return (
              <span className="calendar-day calendar-outside" key={date}>
                {number}
              </span>
            );
          const status = coverageStatus(day);
          return (
            <button
              type="button"
              key={date}
              className="calendar-day calendar-date"
              data-day={date}
              data-coverage={status}
              data-inspected={selected === date || undefined}
              aria-pressed={
                picked
                  ? picked.includes(date)
                  : activeRange
                  ? activeRange.from <= date && date <= activeRange.to
                  : selected === date
              }
              aria-label={`${date}, ${day.ready} of ${day.expected} ready, ${
                coverageLabels[status]
              }${day.running ? `, ${day.running} Running` : ''}`}
              onClick={(event) => {
                if (drag.clickWasDrag(event)) return;
                if (event.ctrlKey || event.metaKey) {
                  const base = activeRange
                    ? [...days.values()]
                        .filter(
                          (day) =>
                            day.expected > 0 &&
                            activeRange.from <= day.day &&
                            day.day <= activeRange.to
                        )
                        .map((day) => day.day)
                    : anchor.current && anchor.current === selected
                    ? [anchor.current]
                    : [];
                  setPickedDays((previous) =>
                    toggleSelection(previous ?? base, date)
                  );
                  return;
                }
                setPickedDays(null);
                const start = event.shiftKey
                  ? anchor.current ?? selected
                  : null;
                if (start && start !== date) {
                  anchor.current = start;
                  setRange(orderedDateRange(start, date));
                  return;
                }
                anchor.current = date;
                setRange(undefined);
                onSelect(date);
              }}
            >
              <strong>{number}</strong>
              {(status === 'unknown' || status === 'mixed') && (
                <span className="calendar-policy-marker" aria-hidden="true">
                  {status === 'unknown' ? '?' : '±'}
                </span>
              )}
              <span className="calendar-count">
                {day.ready}/{day.expected}
              </span>
              {day.running > 0 && (
                <span className="calendar-running">
                  <span aria-hidden="true">●</span> {day.running}
                  <span className="calendar-running-label"> Running</span>
                </span>
              )}
            </button>
          );
        })}
      </div>
      {onBackfill && days.size > 0 && (
        <div
          className="calendar-selection-toolbar"
          role="group"
          aria-label="Date range selection"
        >
          {picked ? (
            <CalendarCellSelection
              days={picked.map((day) => ({ day, count: 1 }))}
              onBackfill={(day) => onBackfill(day, day)}
              onClear={() => {
                anchor.current = null;
                setRange(undefined);
                setPickedDays(null);
              }}
            />
          ) : activeRange ? (
            <>
              <span role="status">
                Selected range: {activeRange.from} – {activeRange.to}
              </span>
              <button
                type="button"
                className="calendar-backfill-action"
                onClick={() => onBackfill(activeRange.from, activeRange.to)}
              >
                Backfill selected dates
              </button>
              <button
                type="button"
                onClick={() => {
                  anchor.current = null;
                  setRange(undefined);
                }}
              >
                Clear
              </button>
            </>
          ) : (
            <span>
              Drag or Shift-click for a range. Ctrl-click to toggle dates.
            </span>
          )}
        </div>
      )}
      <CalendarLegend />
    </section>
  );
}
