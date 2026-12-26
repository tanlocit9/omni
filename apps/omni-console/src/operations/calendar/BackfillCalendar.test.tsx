import { act, fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { getBackfillGoals } from '../api';
import { BackfillCalendar } from './BackfillCalendar';
import {
  readCalendarDay,
  readCoverage,
  refreshCalendarSnapshot,
} from './calendarApi';

vi.mock('../api', () => ({
  getBackfillGoals: vi.fn().mockResolvedValue([
    {
      goal: 'SYNC_SIGNALS',
      targets: [{ targetDefinitionId: 'canonical', title: 'Momentum' }],
    },
  ]),
  getBackfillSectors: vi
    .fn()
    .mockResolvedValue([{ code: 'BANKS', name: 'Banks' }]),
  getBackfillSystemGroups: vi.fn().mockResolvedValue([
    {
      id: 'system-cw-tcbs',
      name: 'Cổ phiếu cơ sở CW · TCBS',
      memberCount: 20,
    },
  ]),
}));
vi.mock('./calendarApi', () => ({
  readCoverage: vi.fn(),
  readCalendarDay: vi.fn(),
  refreshCalendarSnapshot: vi.fn(),
}));

it('refreshes the PostgreSQL snapshot and keeps known market closures out of both grids', async () => {
  vi.mocked(readCoverage).mockImplementation(async ({ month }) => ({
    snapshotAt: '2026-11-25T03:42:00Z',
    snapshotStale: false,
    observedAt: '2026-11-25T03:45:00Z',
    today: `${month}-25`,
    marketClosures: [`${month}-24`],
    days: [],
  }));
  vi.mocked(refreshCalendarSnapshot).mockResolvedValue({ status: 'REFRESHED' });
  render(<BackfillCalendar refreshToken={0} onRequest={vi.fn()} />);
  expect(await screen.findByText('Market closed')).toBeVisible();
  expect(screen.queryByRole('button', { name: /-24,/ })).not.toBeInTheDocument();

  const reads = vi.mocked(readCoverage).mock.calls.length;
  fireEvent.click(screen.getByRole('button', { name: 'Refresh snapshot' }));
  expect(screen.getByRole('button', { name: 'Refreshing snapshot…' })).toBeDisabled();
  expect(await screen.findByText('Coverage snapshot refreshed.')).toBeVisible();
  expect(refreshCalendarSnapshot).toHaveBeenCalledTimes(1);
  expect(vi.mocked(readCoverage).mock.calls.length).toBeGreaterThan(reads);

  fireEvent.click(screen.getByRole('button', { name: 'By sector' }));
  expect(await screen.findByText(/Market closed: .*?-24/)).toBeVisible();
  expect(screen.queryByRole('columnheader', { name: '24' })).not.toBeInTheDocument();
});

it('reads coverage and creates a Calendar draft for the selected system group', async () => {
  vi.mocked(readCoverage).mockImplementation(async ({ month }) => ({
    snapshotAt: '2026-10-21T03:42:00Z',
    snapshotStale: false,
    observedAt: '2026-10-21T03:45:00Z',
    today: `${month}-21`,
    days: [],
  }));
  const onBackfill = vi.fn();
  render(
    <BackfillCalendar
      refreshToken={0}
      onRequest={vi.fn()}
      onBackfill={onBackfill}
    />
  );
  fireEvent.change(screen.getByLabelText('Phạm vi Calendar'), {
    target: { value: 'system' },
  });
  await screen.findByRole('option', {
    name: 'Cổ phiếu cơ sở CW · TCBS (20 mã)',
  });
  expect(screen.getByRole('button', { name: 'By sector' })).toBeDisabled();
  fireEvent.change(screen.getByRole('combobox', { name: 'Nhóm hệ thống' }), {
    target: { value: 'system-cw-tcbs' },
  });
  const button = await screen.findByRole('button', {
    name: 'Backfill this month',
  });
  await act(async () => {
    await Promise.resolve();
  });
  expect(readCoverage).toHaveBeenCalledWith(
    expect.objectContaining({ systemGroupId: 'system-cw-tcbs' }),
    expect.any(AbortSignal)
  );
  fireEvent.click(screen.getByText('Year or month range'));
  expect(screen.getByText(/Scope:.*20 securities/)).toBeVisible();
  fireEvent.change(screen.getByLabelText('Backfill year'), {
    target: { value: '2024' },
  });
  fireEvent.click(screen.getByText('Review one request'));
  expect(onBackfill).toHaveBeenCalledTimes(1);
  expect(onBackfill).toHaveBeenCalledWith(
    expect.objectContaining({ dateFrom: '2024-01-01', dateTo: '2024-12-31' })
  );
  fireEvent.change(screen.getByLabelText('Period'), {
    target: { value: 'months' },
  });
  fireEvent.change(screen.getByLabelText('First month'), {
    target: { value: '2024-01' },
  });
  fireEvent.change(screen.getByLabelText('Last month'), {
    target: { value: '2024-02' },
  });
  fireEvent.click(screen.getByText('Review one request'));
  expect(onBackfill).toHaveBeenLastCalledWith(
    expect.objectContaining({ dateFrom: '2024-01-01', dateTo: '2024-02-29' })
  );
  fireEvent.change(screen.getByLabelText('First month'), {
    target: { value: '2024-03' },
  });
  expect(
    screen.getByRole('button', { name: 'Review one request' })
  ).toBeDisabled();
  fireEvent.change(screen.getByLabelText('Last month'), {
    target: { value: '9999-12' },
  });
  expect(
    screen.getByRole('button', { name: 'Review one request' })
  ).toBeDisabled();
  expect(onBackfill).toHaveBeenCalledTimes(2);
  onBackfill.mockClear();
  fireEvent.click(button);
  expect(onBackfill).toHaveBeenCalledWith(
    expect.objectContaining({
      systemGroup: {
        id: 'system-cw-tcbs',
        name: 'Cổ phiếu cơ sở CW · TCBS',
        memberCount: 20,
      },
    })
  );
  expect(onBackfill.mock.calls[0][0]).not.toHaveProperty('sectorCodes');
  fireEvent.change(screen.getByLabelText('Phạm vi Calendar'), {
    target: { value: 'sectors' },
  });
  fireEvent.click(await screen.findByText('Year or month range'));
  expect(screen.getByLabelText('Period')).toHaveValue('year');
  expect(screen.getByText(/Scope: Level 2 · All sectors/)).toBeVisible();
  expect(onBackfill).toHaveBeenCalledTimes(1);
});

it('keeps existing coverage visible alongside running attempts and opens the linked request', async () => {
  vi.mocked(readCoverage).mockImplementation(async (filter) => ({
    snapshotAt: '2026-10-21T03:42:00Z',
    snapshotStale: false,
    observedAt: '2026-10-21T03:45:00Z',
    today: `${filter.month}-21`,
    days: [
      {
        day: `${filter.month}-21`,
        expected: 20,
        ready: 20,
        preferExisting: 20,
        refreshed: 0,
        mixed: 0,
        unknown: 0,
        running: 1,
      },
    ],
  }));
  vi.mocked(readCalendarDay).mockResolvedValue({
    attempts: [
      {
        attemptId: 'attempt',
        workKey: 'HOSE-VCB',
        jobType: 'SYNC_SIGNALS',
        service: 'Analyzer',
        stage: 'Running',
        since: '2026-10-21T03:44:00Z',
        requestId: 'request',
      },
    ],
    truncated: false,
  });
  const onRequest = vi.fn();
  render(<BackfillCalendar refreshToken={0} onRequest={onRequest} />);
  expect(
    await screen.findByRole('button', {
      name: /20 of 20 ready, Prefer existing, 1 Running/,
    })
  ).toHaveAttribute('data-coverage', 'prefer');
  fireEvent.click(await screen.findByRole('button', { name: 'View request' }));
  expect(onRequest).toHaveBeenCalledWith('request');
  expect(readCoverage).toHaveBeenCalledWith(
    expect.objectContaining({ targetDefinitionId: 'canonical' }),
    expect.any(AbortSignal)
  );
});

it('prefers Indicators and keeps the sector picker open only during selection', async () => {
  vi.mocked(getBackfillGoals).mockResolvedValueOnce([
    {
      goal: 'SYNC_SIGNALS',
      targets: [{ targetDefinitionId: 'signals', title: 'Signals' }],
    },
    {
      goal: 'SYNC_INDICATORS',
      targets: [{ targetDefinitionId: 'indicators', title: 'Indicators' }],
    },
  ]);
  render(<BackfillCalendar refreshToken={0} onRequest={vi.fn()} />);
  const trigger = screen.getByLabelText('Filter sectors');
  const dropdown = trigger.closest('details')!;
  dropdown.open = true;
  const banks = await screen.findByRole('checkbox', { name: 'Banks' });
  expect(screen.getByRole('combobox', { name: 'Goal' })).toHaveValue(
    'SYNC_INDICATORS'
  );
  fireEvent.click(banks);
  expect(banks).toBeChecked();
  expect(dropdown.open).toBe(true);
  fireEvent.pointerDown(screen.getByRole('button', { name: 'Next month' }));
  expect(dropdown.open).toBe(false);
  dropdown.open = true;
  fireEvent.keyDown(banks, { key: 'Escape' });
  expect(dropdown.open).toBe(false);
  expect(trigger).toHaveFocus();
  dropdown.open = true;
  fireEvent.click(screen.getByRole('button', { name: 'All sectors' }));
  expect(dropdown.open).toBe(false);
  expect(trigger).toHaveFocus();
  expect(banks).not.toBeChecked();
});

it('prepares a dragged date range with the selected sectors and clears it on month change', async () => {
  vi.mocked(readCoverage).mockImplementation(async ({ month }) => ({
    snapshotAt: '2026-10-21T03:42:00Z',
    snapshotStale: false,
    observedAt: '2026-10-21T03:45:00Z',
    today: `${month}-21`,
    days: [19, 20, 21].map((date) => ({
      day: `${month}-${date}`,
      expected: 1,
      ready: 0,
      preferExisting: 0,
      refreshed: 0,
      mixed: 0,
      unknown: 0,
      running: 0,
    })),
  }));
  vi.mocked(readCalendarDay).mockResolvedValue({
    attempts: [],
    truncated: false,
  });
  const onBackfill = vi.fn();
  render(
    <BackfillCalendar
      refreshToken={0}
      onRequest={vi.fn()}
      onBackfill={onBackfill}
    />
  );
  fireEvent.click(await screen.findByRole('checkbox', { name: 'Banks' }));
  const end = await screen.findByRole('button', { name: /-19, 0 of 1 ready/ });
  const start = screen.getByRole('button', { name: /-21, 0 of 1 ready/ });
  fireEvent(start, new MouseEvent('pointerdown', { bubbles: true }));
  fireEvent(end, new MouseEvent('pointerup', { bubbles: true }));
  expect(
    screen.getAllByRole('button', { pressed: true, name: /0 of 1 ready/ })
  ).toHaveLength(3);
  expect(onBackfill).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole('button', { name: 'Backfill selected dates' })
  );
  expect(onBackfill).toHaveBeenCalledWith({
    goal: 'SYNC_SIGNALS',
    targetDefinitionId: 'canonical',
    sectorLevel: 2,
    sectorCodes: ['BANKS'],
    dateFrom: end.getAttribute('data-day'),
    dateTo: start.getAttribute('data-day'),
  });
  fireEvent.click(screen.getByRole('button', { name: 'Clear' }));
  fireEvent.click(start, { ctrlKey: true });
  fireEvent.click(end, { ctrlKey: true });
  expect(
    screen.getAllByRole('button', { pressed: true, name: /0 of 1 ready/ })
  ).toEqual([end, start]);
  fireEvent.click(
    screen.getByRole('button', { name: 'Backfill selected day' })
  );
  expect(onBackfill).toHaveBeenLastCalledWith(
    expect.objectContaining({
      sectorCodes: ['BANKS'],
      dateFrom: end.getAttribute('data-day'),
      dateTo: end.getAttribute('data-day'),
    })
  );
  fireEvent.click(screen.getByRole('button', { name: 'Next month' }));
  expect(
    screen.queryByRole('button', { name: 'Backfill selected dates' })
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole('button', { name: 'Backfill selected day' })
  ).not.toBeInTheDocument();
});

it('rechecks monthly and daily status every 30 seconds while visible', async () => {
  vi.useFakeTimers();
  const hidden = vi.spyOn(document, 'hidden', 'get').mockReturnValue(false);
  let running = 1;
  vi.mocked(readCoverage)
    .mockClear()
    .mockImplementation(async (filter) => ({
      snapshotAt: '2026-10-21T03:42:00Z',
      snapshotStale: false,
      observedAt: '2026-10-21T03:45:00Z',
      today: `${filter.month}-21`,
      days: [
        {
          day: `${filter.month}-21`,
          expected: 20,
          ready: 20,
          preferExisting: 20,
          refreshed: 0,
          mixed: 0,
          unknown: 0,
          running,
        },
      ],
    }));
  vi.mocked(readCalendarDay)
    .mockClear()
    .mockResolvedValue({ attempts: [], truncated: false });
  const { unmount } = render(
    <BackfillCalendar refreshToken={0} onRequest={vi.fn()} />
  );
  try {
    await act(() => vi.advanceTimersByTimeAsync(0));
    expect(
      screen.getByRole('button', { name: /1 Running/ })
    ).toBeInTheDocument();
    expect(readCoverage).toHaveBeenCalledTimes(1);
    expect(readCalendarDay).toHaveBeenCalledTimes(1);

    running = 0;
    await act(() => vi.advanceTimersByTimeAsync(29_999));
    expect(readCoverage).toHaveBeenCalledTimes(1);
    expect(readCalendarDay).toHaveBeenCalledTimes(1);
    await act(() => vi.advanceTimersByTimeAsync(1));
    expect(readCoverage).toHaveBeenCalledTimes(2);
    expect(readCalendarDay).toHaveBeenCalledTimes(2);
    expect(
      screen.queryByRole('button', { name: /1 Running/ })
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /20 of 20 ready/ })
    ).toBeInTheDocument();

    hidden.mockReturnValue(true);
    await act(() => vi.advanceTimersByTimeAsync(30_000));
    expect(readCoverage).toHaveBeenCalledTimes(2);
    expect(readCalendarDay).toHaveBeenCalledTimes(2);

    hidden.mockReturnValue(false);
    await act(async () =>
      document.dispatchEvent(new Event('visibilitychange'))
    );
    expect(readCoverage).toHaveBeenCalledTimes(3);
    expect(readCalendarDay).toHaveBeenCalledTimes(3);
  } finally {
    unmount();
    hidden.mockRestore();
    vi.useRealTimers();
  }
});
