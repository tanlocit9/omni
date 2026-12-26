import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { SectorCoverageGrid } from './SectorCoverageGrid';
import type { CalendarCoverage, CalendarDay } from './calendarApi';

function day(date: string, ready: number): CalendarDay {
  return {
    day: date,
    expected: 10,
    ready,
    preferExisting: ready,
    refreshed: 0,
    mixed: 0,
    unknown: 0,
    running: 0,
  };
}

it('selects a rectangle and confirms a bounded month for multiple sectors', () => {
  const dates = ['2026-11-18', '2026-11-19'];
  const coverage: CalendarCoverage = {
    today: '2026-11-19',
    observedAt: '2026-11-19T04:00:00Z',
    snapshotAt: '2026-11-19T03:00:00Z',
    snapshotStale: false,
    days: dates.map((date) => day(date, 1)),
    sectors: [
      { code: 'BANK', days: dates.map((date) => day(date, 9)) },
      { code: 'STEEL', days: dates.map((date) => day(date, 1)) },
    ],
  };
  const onBackfill = vi.fn();
  const onInspect = vi.fn();
  render(
    <SectorCoverageGrid
      month="2026-11"
      coverage={coverage}
      focusedDay={dates[1]}
      catalog={[
        { code: 'BANK', name: 'Banks' },
        { code: 'STEEL', name: 'Steel' },
      ]}
      inspectedSector={null}
      onMonth={vi.fn()}
      onInspect={onInspect}
      onBackfill={onBackfill}
    />
  );
  expect(
    screen.getAllByRole('rowheader').map((row) => row.textContent)
  ).toEqual(['Steel', 'Banks']);
  const futureHeader = screen.getByRole('button', {
    name: '2026-11-30, future date',
  });
  const futureCell = screen.getByRole('button', {
    name: 'Banks, 2026-11-30, future date',
  });
  expect(futureHeader).toBeDisabled();
  expect(futureCell).toBeDisabled();
  fireEvent.click(futureHeader);
  fireEvent.click(futureCell, { shiftKey: true });
  expect(onInspect).not.toHaveBeenCalled();

  const start = screen
    .getByRole('button', { name: /Steel, 2026-11-18/ })
    .closest('td');
  const end = screen
    .getByRole('button', { name: /Banks, 2026-11-19/ })
    .closest('td');
  if (!start || !end) throw new Error('Missing sector cells');
  fireEvent(start, new MouseEvent('pointerdown', { bubbles: true }));
  fireEvent(
    futureCell.closest('td')!,
    new MouseEvent('pointerup', { bubbles: true })
  );
  expect(
    screen.getByRole('button', { name: 'Backfill selection' })
  ).toBeDisabled();

  fireEvent.click(screen.getByRole('checkbox', { name: 'Select Banks' }));
  fireEvent.click(screen.getByRole('button', { name: 'Backfill selection' }));
  expect(onBackfill).toHaveBeenLastCalledWith(
    ['BANK'],
    '2026-11-01',
    '2026-11-19'
  );
  fireEvent.click(screen.getByText('Year or month range'));
  expect(screen.getByText(/Scope: Banks\./)).toBeVisible();
  fireEvent.change(screen.getByLabelText('Period'), {
    target: { value: 'months' },
  });
  fireEvent.click(screen.getByRole('checkbox', { name: 'Select Steel' }));
  fireEvent.click(screen.getByText('Year or month range'));
  expect(screen.getByLabelText('Period')).toHaveValue('year');
  expect(screen.getByText(/Scope: Banks, Steel\./)).toBeVisible();
  expect(screen.getByText(/2026-01-01 – 2026-11-19/)).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: 'Review one request' }));
  expect(onBackfill).toHaveBeenLastCalledWith(
    ['BANK', 'STEEL'],
    '2026-01-01',
    '2026-11-19'
  );
  fireEvent.click(screen.getByRole('checkbox', { name: 'Select Steel' }));
  fireEvent.click(screen.getByRole('checkbox', { name: 'Select Banks' }));
  onBackfill.mockClear();

  fireEvent(start, new MouseEvent('pointerdown', { bubbles: true }));
  fireEvent(end, new MouseEvent('pointerup', { bubbles: true }));
  expect(
    screen.getAllByRole('button', { pressed: true, name: /ready/ })
  ).toHaveLength(4);
  expect(onInspect).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole('button', { name: /Steel, 2026-11-18/ }));
  fireEvent.click(screen.getByRole('button', { name: /Banks, 2026-11-19/ }), {
    shiftKey: true,
  });
  expect(onInspect).toHaveBeenLastCalledWith('2026-11-19', 'BANK');
  expect(onBackfill).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Backfill selection' }));
  expect(onBackfill).toHaveBeenLastCalledWith(
    ['STEEL', 'BANK'],
    '2026-11-18',
    '2026-11-19'
  );
  fireEvent.click(screen.getByRole('button', { name: 'Select whole month' }));
  fireEvent.click(screen.getByRole('button', { name: 'Backfill selection' }));
  expect(onBackfill).toHaveBeenLastCalledWith(
    ['STEEL', 'BANK'],
    '2026-11-01',
    '2026-11-19'
  );

  fireEvent.click(screen.getByRole('button', { name: 'Clear' }));
  const steel = screen.getByRole('button', { name: /Steel, 2026-11-18/ });
  const banks = screen.getByRole('button', { name: /Banks, 2026-11-19/ });
  fireEvent.click(steel, { ctrlKey: true });
  fireEvent.click(banks, { ctrlKey: true });
  expect(
    screen.getAllByRole('button', { pressed: true, name: /ready/ })
  ).toEqual([steel, banks]);
  const group = screen.getByRole('combobox', { name: 'Selected backfill day' });
  const confirm = screen.getByRole('button', { name: 'Backfill selected day' });
  fireEvent.click(confirm);
  expect(onBackfill).toHaveBeenLastCalledWith(
    ['STEEL'],
    '2026-11-18',
    '2026-11-18'
  );
  fireEvent.change(group, { target: { value: '2026-11-19' } });
  fireEvent.click(confirm);
  expect(onBackfill).toHaveBeenLastCalledWith(
    ['BANK'],
    '2026-11-19',
    '2026-11-19'
  );
  fireEvent.click(steel, { ctrlKey: true });
  expect(
    screen.getAllByRole('button', { pressed: true, name: /ready/ })
  ).toEqual([banks]);
});
