import { useState } from 'react';

export function PeriodPicker({
  month,
  today,
  onReview,
}: {
  month: string;
  today: string;
  onReview: (from: string, to: string) => void;
}) {
  const [year, setYear] = useState(month.slice(0, 4));
  const [annual, setAnnual] = useState(true);
  const [first, setFirst] = useState(month);
  const [last, setLast] = useState(month);
  const start = annual ? year + '-01' : first;
  const end = annual ? year + '-12' : last;
  const from = start + '-01';
  const valid = /^[1-9]\d{3}-(0[1-9]|1[0-2])$/;
  const ordered =
    valid.test(start) &&
    valid.test(end) &&
    start <= end &&
    from <= today &&
    start <= today.slice(0, 7);
  const to = ordered
    ? end >= today.slice(0, 7)
      ? today
      : new Date(Date.UTC(Number(end.slice(0, 4)), Number(end.slice(5)), 0))
          .toISOString()
          .slice(0, 10)
    : '';
  const days = ordered ? (Date.parse(to) - Date.parse(from)) / 86400000 + 1 : 0;
  const allowed =
    days > 0 && days <= 366 && (annual || end <= today.slice(0, 7));
  return (
    <details className="period-picker">
      <summary>Year or month range</summary>
      <div className="period-fields">
        <label>
          Period
          <select
            value={annual ? 'year' : 'months'}
            onChange={(e) => setAnnual(e.target.value === 'year')}
          >
            <option value="year">Calendar year</option>
            <option value="months">Month range</option>
          </select>
        </label>
        {annual ? (
          <label>
            Backfill year
            <input
              type="number"
              min="1000"
              max={today.slice(0, 4)}
              value={year}
              onChange={(e) => setYear(e.target.value)}
            />
          </label>
        ) : (
          <>
            <label>
              First month
              <input
                type="month"
                max={today.slice(0, 7)}
                value={first}
                onChange={(e) => setFirst(e.target.value)}
              />
            </label>
            <label>
              Last month
              <input
                type="month"
                min={first}
                max={today.slice(0, 7)}
                value={last}
                onChange={(e) => setLast(e.target.value)}
              />
            </label>
          </>
        )}
        <span aria-live="polite">
          {allowed
            ? from + ' – ' + to + ' · ' + days + ' days'
            : 'Choose up to 366 days through the current month.'}
        </span>
        <button
          type="button"
          disabled={!allowed}
          onClick={() => onReview(from, to)}
        >
          Review one request
        </button>
      </div>
      <small>
        Uses the current scope for the full period through today. Large scopes
        may exceed the server work limit.
      </small>
    </details>
  );
}
