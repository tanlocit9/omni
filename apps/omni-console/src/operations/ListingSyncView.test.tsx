import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';

import { platformRequest } from '../api';
import { ListingSyncView } from './ListingSyncView';

vi.mock('../api', () => ({ platformRequest: vi.fn() }));

const data = {
  totals: { total: 26, hose: 26, hnx: 0, upcom: 0 },
  sync: { active: 0, latest: null },
  runs: [
    {
      id: 'abc',
      status: 'SUCCESS',
      triggered_at: '2026-01-02T00:00:00Z',
      finished_at: null,
    },
  ],
  items: [
    {
      revision: 1,
      code: 'ABC',
      name: 'Bank',
      exchange: 'HOSE',
      origin: 'HNX',
      isin: 'VN000000ABC1',
      matches: 26,
      day: '2026-01-02',
    },
  ],
};
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(platformRequest)
    .mockResolvedValueOnce(data)
    .mockResolvedValue(data);
});

it('queues a sync directly from the button', async () => {
  vi.mocked(platformRequest).mockResolvedValueOnce({ requestId: 'request-1' });
  render(<ListingSyncView />);
  fireEvent.click(screen.getByRole('button', { name: 'Sync Listings' }));
  expect(await screen.findByRole('status')).toHaveTextContent(
    'Sync queued. Request ID request-1'
  );
  expect(platformRequest).toHaveBeenCalledWith('/api/v1/jobs/listing-sync', {
    method: 'POST',
    headers: { 'Idempotency-Key': expect.any(String) },
  });
});

it('displays a dispatch failure without reporting success', async () => {
  vi.mocked(platformRequest).mockRejectedValueOnce(
    new Error('Kafka unavailable')
  );
  render(<ListingSyncView />);
  fireEvent.click(screen.getByRole('button', { name: 'Sync Listings' }));
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Kafka unavailable'
  );
  expect(screen.queryByRole('status')).toBeNull();
  const first = vi.mocked(platformRequest).mock.calls[1]?.[1];
  vi.mocked(platformRequest).mockResolvedValueOnce({ requestId: 'retry-1' });
  fireEvent.click(screen.getByRole('button', { name: 'Sync Listings' }));
  expect(await screen.findByRole('status')).toHaveTextContent('retry-1');
  expect(vi.mocked(platformRequest).mock.calls[2]?.[1]).toEqual(first);
});

it('pages and searches the directory, displays transfer and sync history', async () => {
  render(<ListingSyncView />);
  expect(await screen.findByText('ABC')).toBeVisible();
  fireEvent.click(screen.getByText('Next'));
  await screen.findByText('ABC');
  expect(vi.mocked(platformRequest).mock.lastCall?.[0]).toContain('page=1');
  fireEvent.change(screen.getByLabelText('Exchange'), {
    target: { value: 'HOSE' },
  });
  fireEvent.change(screen.getByRole('searchbox'), {
    target: { value: 'bank' },
  });
  await screen.findByText('ABC');
  expect(vi.mocked(platformRequest).mock.lastCall?.[0]).toContain(
    'q=bank&exchange=HOSE&page=0'
  );
  fireEvent.click(screen.getByText('Transfers'));
  expect(await screen.findByText('HNX → HOSE')).toBeVisible();
  fireEvent.click(screen.getByText('Sync history'));
  expect(await screen.findByText('SUCCESS')).toBeVisible();
});
it('recovers after a failed directory read without dispatching a sync', async () => {
  vi.mocked(platformRequest)
    .mockReset()
    .mockRejectedValueOnce(new Error('offline'))
    .mockResolvedValue({ ...data, items: [] });
  render(<ListingSyncView />);
  await screen.findByRole('alert');
  fireEvent.click(screen.getByText('Refresh'));
  expect(await screen.findByText(/No directory observations/)).toBeVisible();
  expect(
    vi
      .mocked(platformRequest)
      .mock.calls.every(([url]) => url.includes('/listings?'))
  ).toBe(true);
});
