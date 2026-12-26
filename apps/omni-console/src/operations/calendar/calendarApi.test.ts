import { expect, it, vi } from 'vitest';
import { platformRequest } from '../../api';
import {
  readCalendarDay,
  readCoverage,
  refreshCalendarSnapshot,
  type CalendarFilter,
} from './calendarApi';

vi.mock('../../api', () => ({ platformRequest: vi.fn() }));

it('posts a snapshot refresh separately from coverage reads', async () => {
  await refreshCalendarSnapshot();
  expect(platformRequest).toHaveBeenLastCalledWith(
    '/api/v1/jobs/backfills/coverage/refresh',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{}',
    }
  );
});

it('sends only the system group scope for monthly coverage and day details', async () => {
  const filter: CalendarFilter = {
    month: '2026-12',
    goal: 'SYNC_INDICATORS',
    targetDefinitionId: 'preset',
    level: 2,
    sectors: ['BANK'],
    systemGroupId: 'system-cw-tcbs',
  };
  const { signal } = new AbortController();
  await readCoverage(filter, signal);
  await readCalendarDay(filter, '2026-12-01', signal);
  const urls = vi
    .mocked(platformRequest)
    .mock.calls.slice(-2).map(([path]) => new URL(path, 'http://fixture'));
  expect(urls.map(({ pathname }) => pathname)).toEqual([
    '/api/v1/jobs/backfills/coverage',
    '/api/v1/jobs/backfills/coverage/day',
  ]);
  for (const { searchParams } of urls) {
    expect(searchParams.get('systemGroupId')).toBe('system-cw-tcbs');
    expect(searchParams.has('sectorLevel')).toBe(false);
    expect(searchParams.has('sectorCodes')).toBe(false);
  }
  expect(urls[1].searchParams.get('day')).toBe('2026-12-01');
});
