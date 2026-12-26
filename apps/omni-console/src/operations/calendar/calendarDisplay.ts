import type { CalendarDay } from './calendarApi';

export const monthFormat = new Intl.DateTimeFormat('en', {
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});

export const coverageLabels = {
  empty: 'Not synced',
  prefer: 'Prefer existing',
  refreshed: 'Refreshed',
  partial: 'Partial',
  unknown: 'Policy unknown',
  mixed: 'Mixed',
};

export function coverageStatus(day: CalendarDay) {
  if (day.ready === 0) return 'empty';
  if (day.ready < day.expected) return 'partial';
  if (day.unknown > 0) return 'unknown';
  if (day.mixed > 0 || (day.preferExisting > 0 && day.refreshed > 0))
    return 'mixed';
  return day.refreshed === day.ready ? 'refreshed' : 'prefer';
}

export function shiftMonth(month: string, delta: number) {
  const date = new Date(`${month}-01T00:00:00Z`);
  date.setUTCMonth(date.getUTCMonth() + delta);
  return date.toISOString().slice(0, 7);
}

export function orderedDateRange(first: string, last: string) {
  return first <= last ? { from: first, to: last } : { from: last, to: first };
}

export function toggleSelection(values: string[], value: string) {
  return values.includes(value)
    ? values.filter((item) => item !== value)
    : [...values, value];
}

export function monthWeekdays(month: string) {
  const dates: string[] = [];
  const end = shiftMonth(month, 1);
  const day = new Date(`${month}-01T00:00:00Z`);
  while (day.toISOString().slice(0, 7) !== end) {
    if (day.getUTCDay() > 0 && day.getUTCDay() < 6) {
      dates.push(day.toISOString().slice(0, 10));
    }
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return dates;
}

export function monthRange(
  month: string,
  today: string,
  marketClosures: string[] = []
) {
  if (
    !monthWeekdays(month).some(
      (day) => day <= today && !marketClosures.includes(day)
    )
  ) {
    return undefined;
  }
  const end = new Date(`${shiftMonth(month, 1)}-01T00:00:00Z`);
  end.setUTCDate(0);
  const last = end.toISOString().slice(0, 10);
  return { from: `${month}-01`, to: last < today ? last : today };
}
