import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';

import { platformRequest } from '../api';
import { ListingSyncView } from './ListingSyncView';

vi.mock('../api', () => ({ platformRequest: vi.fn() }));

beforeEach(() => {
  vi.resetAllMocks();
});

it('queues a sync directly from the button', async () => {
  vi.mocked(platformRequest).mockResolvedValueOnce({ requestId: 'request-1' });
  render(<ListingSyncView />);
  fireEvent.click(screen.getByRole('button', { name: 'Sync Listings' }));
  expect(await screen.findByRole('status')).toHaveTextContent(
    'Sync queued. Request ID request-1'
  );
  expect(platformRequest).toHaveBeenCalledExactlyOnceWith(
    '/api/v1/jobs/listing-sync',
    { method: 'POST', headers: { 'Idempotency-Key': expect.any(String) } }
  );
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
  const first = vi.mocked(platformRequest).mock.calls[0]?.[1];
  vi.mocked(platformRequest).mockResolvedValueOnce({ requestId: 'retry-1' });
  fireEvent.click(screen.getByRole('button', { name: 'Sync Listings' }));
  expect(await screen.findByRole('status')).toHaveTextContent('retry-1');
  expect(vi.mocked(platformRequest).mock.calls[1]?.[1]).toEqual(first);
});
