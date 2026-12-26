import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import {
  cancelQuery,
  getArrowResult,
  submitQuery,
  waitForQuery,
  type DatasetManifest,
  type QueryStatus,
} from '../api';
import { SqlConsole } from './SqlConsole';

vi.mock('@monaco-editor/react', () => ({
  default: ({
    value,
    onChange,
  }: {
    value: string;
    onChange: (value: string) => void;
  }) => (
    <textarea
      aria-label="SQL editor"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    />
  ),
}));
vi.mock('../api', async (loadOriginal) => ({
  ...(await loadOriginal<typeof import('../api')>()),
  cancelQuery: vi.fn(),
  submitQuery: vi.fn(),
  waitForQuery: vi.fn(),
  getArrowResult: vi.fn(),
}));
beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
});

const manifest: DatasetManifest = {
  dataset: 'eod',
  partition: { symbol: 'VCB' },
  status: 'READY',
  dataVersion: `sha256:${'a'.repeat(64)}`,
  rowCount: 1,
  columnCount: 1,
  totalBytes: 10,
  columns: [{ name: 'close', type: 'DOUBLE', nullable: false }],
  generatedAt: '2026-11-15T00:00:00Z',
  minTimestamp: null,
  maxTimestamp: null,
  schemaVersion: 1,
  schemaHash: 'schema-one',
  objectCount: 1,
  inputs: [],
  sourceExecutionId: 'source-execution',
};

it('requires a catalog selection without claiming an entire dataset is work READY', async () => {
  render(<SqlConsole manifest={null} />);
  fireEvent.click(screen.getByRole('button', { name: 'Run query' }));
  expect(
    await screen.findByText('Select a catalog partition in Explorer first.')
  ).toBeInTheDocument();
  expect(submitQuery).not.toHaveBeenCalled();
});

const succeeded: QueryStatus = {
  queryId: 'query-one',
  state: 'SUCCEEDED',
  durationMs: 10,
  rowCount: 1,
  createdAt: '2026-11-15T00:00:00Z',
  startedAt: '2026-11-15T00:00:00Z',
  completedAt: '2026-11-15T00:00:01Z',
  truncated: false,
  dataVersions: { eod: manifest.dataVersion },
  error: null,
};
const result = {
  columns: ['close'],
  rows: [{ close: 123 }],
  rowCount: 1,
  truncated: false,
  dataVersions: { eod: manifest.dataVersion },
};

it('pins the selected version and exposes the complete accepted query version', async () => {
  vi.mocked(submitQuery).mockResolvedValue('query-one');
  vi.mocked(waitForQuery).mockResolvedValue(succeeded);
  vi.mocked(getArrowResult).mockResolvedValue(result);
  render(<SqlConsole manifest={manifest} />);
  fireEvent.click(screen.getByRole('button', { name: 'Run query' }));
  await screen.findByText('123');
  expect(submitQuery).toHaveBeenCalledWith(
    expect.any(String),
    [
      {
        dataset: 'eod',
        partition: { symbol: 'VCB' },
        dataVersion: manifest.dataVersion,
      },
    ],
    5000
  );
  const versions = screen
    .getByText('Accepted query data versions')
    .closest('details')!;
  expect(within(versions).getByText(manifest.dataVersion)).toBeInTheDocument();
  expect(screen.getByText('source-execution')).toBeInTheDocument();
});

it('locks submission before acceptance and allows retry after rejection', async () => {
  let rejectSubmission!: (reason: Error) => void;
  vi.mocked(submitQuery).mockReturnValueOnce(
    new Promise((_, reject) => {
      rejectSubmission = reject;
    })
  );
  render(<SqlConsole manifest={manifest} />);
  const run = screen.getByRole('button', { name: 'Run query' });
  fireEvent.click(run);
  fireEvent.click(run);
  expect(run).toBeDisabled();
  expect(screen.getByRole('status')).toHaveTextContent('Submitting query');
  expect(submitQuery).toHaveBeenCalledTimes(1);
  await act(async () =>
    rejectSubmission(new Error('Query submission rejected'))
  );
  expect(screen.getByRole('alert')).toHaveTextContent(
    'Query submission rejected'
  );
  expect(run).toBeEnabled();
});

it('resumes tracking the same accepted query after a status read fails', async () => {
  vi.mocked(submitQuery).mockResolvedValue('query-one');
  vi.mocked(waitForQuery)
    .mockRejectedValueOnce(new Error('Status unavailable'))
    .mockResolvedValueOnce(succeeded);
  vi.mocked(getArrowResult).mockResolvedValue(result);
  render(<SqlConsole manifest={manifest} />);
  fireEvent.click(screen.getByRole('button', { name: 'Run query' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('query-one');
  expect(screen.getByText('Last observed: QUEUED')).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: 'Resume tracking' }));
  expect(await screen.findByText('123')).toBeVisible();
  expect(waitForQuery).toHaveBeenLastCalledWith(
    'query-one',
    expect.any(AbortSignal)
  );
  expect(submitQuery).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
});

it('reports an unconfirmed cancel and ignores the superseded poll', async () => {
  let finishOldPoll!: (status: QueryStatus) => void;
  vi.mocked(submitQuery).mockResolvedValue('query-one');
  vi.mocked(waitForQuery)
    .mockReturnValueOnce(
      new Promise((resolve) => {
        finishOldPoll = resolve;
      })
    )
    .mockResolvedValueOnce(succeeded);
  vi.mocked(cancelQuery).mockRejectedValueOnce(new Error('Cancel unavailable'));
  vi.mocked(getArrowResult).mockResolvedValue(result);
  render(<SqlConsole manifest={manifest} />);
  fireEvent.click(screen.getByRole('button', { name: 'Run query' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Cancel' }));
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'was not confirmed'
  );
  expect(vi.mocked(waitForQuery).mock.calls[0][1]?.aborted).toBe(true);
  await act(async () => finishOldPoll(succeeded));
  expect(getArrowResult).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Resume tracking' }));
  expect(await screen.findByText('123')).toBeVisible();
  expect(cancelQuery).toHaveBeenCalledWith('query-one');
  expect(submitQuery).toHaveBeenCalledTimes(1);
});
