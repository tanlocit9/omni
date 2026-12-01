import { useState } from 'react';

export function CalendarCellSelection({
  days,
  onBackfill,
  onClear,
}: {
  days: { day: string; count: number }[];
  onBackfill: (day: string) => void;
  onClear: () => void;
}) {
  const [preferredDay, setPreferredDay] = useState('');
  const current = days.find(({ day }) => day === preferredDay) ?? days[0];
  const count = days.reduce((total, day) => total + day.count, 0);
  return (
    <>
      <span>
        {count} selected {count === 1 ? 'cell' : 'cells'}
      </span>
      {current && (
        <>
          <select
            aria-label="Selected backfill day"
            value={current.day}
            onChange={(event) => setPreferredDay(event.target.value)}
          >
            {days.map(({ day, count }) => (
              <option key={day} value={day}>
                {day} · {count} {count === 1 ? 'cell' : 'cells'}
              </option>
            ))}
          </select>
          <button
            className="calendar-backfill-action"
            type="button"
            disabled={current.count > 100}
            onClick={() => onBackfill(current.day)}
          >
            Backfill selected day
          </button>
          {current.count > 100 && (
            <span role="status">Limit the day to 100 sectors.</span>
          )}
        </>
      )}
      <button type="button" onClick={onClear}>
        Clear
      </button>
    </>
  );
}
