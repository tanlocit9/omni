import { expect, it, vi, beforeEach } from 'vitest';
import { fillCloses, toVnd } from './prices';
import {
  cancelQuery,
  getDatasetPartitionPage,
  getJsonResult,
  waitForQuery,
  submitQuery,
} from '../api';
vi.mock('../api', () => ({
  getDatasetPartitionPage: vi.fn(),
  cancelQuery: vi.fn(async () => ({})),
  submitQuery: vi.fn(async () => 'id'),
  waitForQuery: vi.fn(async () => ({ state: 'SUCCEEDED' })),
  getJsonResult: vi.fn(),
}));
const day = '2026-01-05';
const part = {
  dataset: 'eod',
  partition: { code: 'TNG' },
  dataVersion: 'v1',
  status: 'READY' as const,
  rowCount: 1,
  columnCount: 2,
  totalBytes: 32,
  generatedAt: day,
  minTimestamp: null,
  maxTimestamp: null,
  schemaVersion: 1,
  schemaHash: 'schema',
  objectCount: 1,
  inputs: [],
  sourceExecutionId: null,
  columns: ['date', 'close'].map((name) => ({
    name,
    type: 'number',
    nullable: false,
  })),
};
const result = {
  columns: ['close'],
  rowCount: 1,
  truncated: false,
  rows: [{ close: 20.1 }],
  dataVersions: { eod: 'v1' },
};
const fetchPrices = () =>
  fillCloses(
    'TNG,19000,21000,,' + day,
    day,
    day,
    1000,
    new AbortController().signal
  );
beforeEach(() => {
  vi.mocked(getDatasetPartitionPage).mockResolvedValue({
    items: [part],
    total: 1,
    offset: 0,
    limit: 500,
  });
  vi.mocked(getJsonResult).mockResolvedValue(result);
});
it('requires an explicit scale and a versioned exact close', async () => {
  expect((await fetchPrices()).input).toBe('TNG,19000,21000,20100,' + day);
  expect(toVnd('19000', 1)).toBe(19000);
  for (const raw of [null, 0, 1.2, '1,2'])
    expect(() => toVnd(raw, 1)).toThrow();
});
it('rejects incomplete, stale or duplicate query results', async () => {
  for (const changes of [
    { truncated: true },
    { rows: [] },
    { rows: [...result.rows, ...result.rows] },
    { dataVersions: { eod: 'v2' } as Record<string, string> },
    { dataVersions: { eod: 'v2', other: 'v1' } },
  ]) {
    vi.mocked(getJsonResult).mockResolvedValue({ ...result, ...changes });
    await expect(fetchPrices()).rejects.toThrow();
  }
  vi.mocked(getDatasetPartitionPage).mockResolvedValue({
    items: [],
    total: 0,
    offset: 0,
    limit: 500,
  });
  await expect(fetchPrices()).rejects.toThrow();
});

it('aborts in-flight result reads and cancels the server job', async () => {
  const controller = new AbortController();
  vi.mocked(getJsonResult).mockImplementationOnce(async (_, signal) => {
    controller.abort();
    signal?.throwIfAborted();
    return result;
  });
  await expect(
    fillCloses('TNG,19000,21000,,' + day, day, day, 1000, controller.signal)
  ).rejects.toMatchObject({ name: 'AbortError' });
  expect(vi.mocked(submitQuery).mock.lastCall?.[3]).toBe(controller.signal);
  expect(waitForQuery).toHaveBeenCalledWith('id', controller.signal);
  expect(getJsonResult).toHaveBeenCalledWith('id', controller.signal);
  expect(cancelQuery).toHaveBeenCalledWith('id');
});
