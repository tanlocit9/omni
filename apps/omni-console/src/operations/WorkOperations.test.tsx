import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '../api';
import {
  getAtomicSnapshot,
  getExecutionBacklog,
  getPublishedUnfinished,
  inspectAtomicWork,
} from './api';
import { WorkOperations } from './WorkOperations';
import type { AtomicSnapshot, BackfillAccepted } from './types';

vi.mock('./calendar/BackfillCalendar', () => ({
  BackfillCalendar: () => <div aria-label="Calendar fixture" />,
}));

vi.mock('./BackfillForm', () => ({
  BackfillForm: ({
    onAccepted,
  }: {
    onAccepted: (result: BackfillAccepted) => void;
  }) => (
    <button
      onClick={() =>
        onAccepted({
          requestId: 'accepted-request',
          executionId: 'accepted-execution',
          status: 'ACCEPTED',
          goal: 'SYNC_INDICATORS',
          dataPolicy: 'PREFER_EXISTING',
          membershipPolicy: 'CURRENT_ACTIVE_AT_ACCEPTANCE',
        })
      }
    >
      Submit backfill fixture
    </button>
  ),
}));

vi.mock('./RequestList', () => ({
  RequestList: ({
    refreshToken,
    acceptedRequestId,
  }: {
    refreshToken: number;
    acceptedRequestId?: string;
  }) => (
    <div data-testid="request-refresh">
      {refreshToken}:{acceptedRequestId ?? ''}
    </div>
  ),
}));

vi.mock('./RequestDetail', () => ({
  RequestDetail: ({
    requestId,
    onClose,
  }: {
    requestId: string;
    onClose: () => void;
  }) => (
    <section aria-label="Request detail fixture">
      <p>Selected request: {requestId}</p>
      <button onClick={onClose}>Close request fixture</button>
    </section>
  ),
}));

vi.mock('./api', () => ({
  getAtomicSnapshot: vi.fn(),
  getExecutionBacklog: vi.fn(),
  getPublishedUnfinished: vi.fn(),
  inspectAtomicWork: vi.fn(),
}));
const snapshot: AtomicSnapshot = {
  version: 2,
  capturedAt: '2026-10-30T10:00:00Z',
  observedAt: '2026-10-30T10:00:00Z',
  since: '2026-10-29T10:00:00Z',
  until: '2026-10-30T10:00:00Z',
  validWindow: true,
  hasMoreRequests: false,
  nextCursor: null,
  attemptsTruncated: false,
  edgesTruncated: false,
  requests: [],
  attempts: [],
  definitions: [],
};
afterEach(cleanup);
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(getAtomicSnapshot).mockResolvedValue(snapshot);
  vi.mocked(getExecutionBacklog).mockResolvedValue({
    observedAt: snapshot.observedAt,
    pendingExecutions: 2,
    runningExecutions: 3,
    pendingOutboxMessages: 9,
  });
  vi.mocked(getPublishedUnfinished).mockResolvedValue({
    version: 2,
    observedAt: snapshot.observedAt,
    hasMore: false,
    nextCursor: null,
    rows: [],
  });
});
describe('Work Operations', () => {
  it('compares writer waits, dispatch percentiles and pending reasons on one sample', async () => {
    vi.mocked(getAtomicSnapshot).mockResolvedValue({
      ...snapshot,
      attemptsTruncated: true,
      performance: {
        executions: 8,
        waiting: 7,
        pending: 2,
        outputCount: 2,
        outputs: [
          {
            dataset: 'indicators',
            partition: 'vib',
            writers: 8,
            waiting: 7,
            pending: 2,
          },
          {
            dataset: 'indicators',
            partition: 'vcb',
            writers: 0,
            waiting: 0,
            pending: 0,
          },
        ],
        latency: [
          {
            job: 'SYNC_INDICATORS',
            executions: 8,
            measured: 6,
            median: 1250,
            p95: 90000,
            upstream: null,
          },
          {
            job: 'SYNC_EOD',
            executions: 1,
            measured: 1,
            median: 0,
            p95: 0,
            upstream: 0,
          },
        ],
        reasons: [
          {
            reason: 'OUTPUT_WRITE_WAITING',
            executions: 7,
            pending: 2,
            delayed: 1,
          },
        ],
      },
    });
    render(<WorkOperations view="diagnostics" />);
    const panel = within(
      await screen.findByRole('region', { name: 'Dispatch performance' })
    );
    expect(panel.getByText('87.5%')).toBeVisible();
    expect(panel.getByText(/current request page · truncated/)).toBeVisible();
    expect(panel.getByLabelText('Share unavailable')).toBeVisible();
    fireEvent.click(panel.getByText('Dispatch Latency'));
    expect(panel.getByText('1.25 s')).toBeVisible();
    expect(panel.getByText('1.50 min')).toBeVisible();
    expect(panel.getAllByText('0 ms')).toHaveLength(3);
    expect(panel.getByText('—')).toBeVisible();
    fireEvent.click(panel.getByText('Dependency Waiting'));
    expect(panel.getByText('OUTPUT_WRITE_WAITING')).toBeVisible();
    expect(panel.getByText(/2 still pending/)).toBeVisible();
    expect(getAtomicSnapshot).toHaveBeenCalledTimes(1);
  });
  it('shows whole-history totals separately and clears them on a failed refresh', async () => {
    render(<WorkOperations view="diagnostics" />);
    const panel = within(
      screen.getByRole('region', { name: 'Execution backlog' })
    );
    const label = await panel.findByText('Unfinished executions');
    expect(label.parentElement).toHaveTextContent('5');
    expect(
      panel.getByText('Pending scheduler messages').parentElement
    ).toHaveTextContent('9');

    vi.mocked(getExecutionBacklog).mockRejectedValueOnce(
      new ApiError('failure', 503)
    );
    fireEvent.click(panel.getByRole('button', { name: 'Refresh backlog' }));
    expect(await panel.findByRole('alert')).toHaveTextContent('unavailable');
    expect(panel.queryByText('Unfinished executions')).not.toBeInTheDocument();
    expect(
      await screen.findByText('No attempts in this sample match the filters.')
    ).toBeInTheDocument();
  });

  it('separates empty snapshots from unknown worker/readiness and future tracing', async () => {
    render(<WorkOperations />);
    expect(screen.getByText('Loading work snapshot…')).toBeInTheDocument();
    expect(
      await screen.findByRole('heading', { name: 'Work diagnostics' })
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Worker processing and dataset READY are unknown/)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Query tracing is reserved, not implemented/)
    ).toBeInTheDocument();
    expect(
      await screen.findByText('No matching publications in this page.')
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /cancel|retry|trigger/i })
    ).not.toBeInTheDocument();
  });
  it.each([401, 403, 503])(
    'reports HTTP %s without presenting an empty success',
    async (status) => {
      vi.mocked(getAtomicSnapshot).mockRejectedValue(
        new ApiError('failure', status)
      );
      render(<WorkOperations />);
      expect(await screen.findByRole('alert')).toBeInTheDocument();
      expect(
        screen.queryByText('No attempts in this sample match the filters.')
      ).not.toBeInTheDocument();
    }
  );
  it('hands the accepted ID and refresh token to Requests without loading diagnostics', () => {
    const onRequestChange = vi.fn();
    const { rerender } = render(
      <WorkOperations view="backfill" onRequestChange={onRequestChange} />
    );
    fireEvent.click(screen.getByRole('button', { name: 'New backfill' }));
    const form = screen.getByRole('button', {
      name: 'Submit backfill fixture',
    });
    fireEvent.click(form);
    expect(onRequestChange).toHaveBeenCalledWith('accepted-request');

    rerender(
      <WorkOperations view="request-detail" requestId="accepted-request" />
    );
    expect(
      screen.getByText('Selected request: accepted-request')
    ).toBeInTheDocument();
    expect(screen.queryByTestId('request-refresh')).not.toBeInTheDocument();
    expect(getAtomicSnapshot).not.toHaveBeenCalled();
    expect(getPublishedUnfinished).not.toHaveBeenCalled();
  });

  it('refreshes requests and the diagnostic window after acceptance', async () => {
    render(<WorkOperations />);
    await screen.findByText('No attempts in this sample match the filters.');
    expect(screen.getByTestId('request-refresh')).toHaveTextContent('0:');
    fireEvent.click(screen.getByRole('button', { name: 'New backfill' }));
    fireEvent.click(
      screen.getByRole('button', { name: 'Submit backfill fixture' })
    );
    expect(screen.getByTestId('request-refresh')).toHaveTextContent(
      '1:accepted-request'
    );
    expect(
      screen.getByText('Selected request: accepted-request')
    ).toBeInTheDocument();
    await waitFor(() => expect(getAtomicSnapshot).toHaveBeenCalledTimes(2));
    expect(getAtomicSnapshot).toHaveBeenLastCalledWith(
      { hours: 24 },
      expect.any(AbortSignal)
    );
    fireEvent.click(
      screen.getByRole('button', { name: 'Close request fixture' })
    );
    expect(
      screen.queryByLabelText('Request detail fixture')
    ).not.toBeInTheDocument();
  });
  it('keeps the exact observation window across request pages and resets it on refresh', async () => {
    vi.mocked(getAtomicSnapshot).mockResolvedValue({
      ...snapshot,
      hasMoreRequests: true,
      nextCursor: 'next-request',
      attemptsTruncated: true,
    });
    render(<WorkOperations />);
    fireEvent.click(
      await screen.findByRole('button', { name: 'Next request page' })
    );
    await waitFor(() =>
      expect(getAtomicSnapshot).toHaveBeenLastCalledWith(
        {
          hours: 24,
          since: snapshot.since,
          until: snapshot.until,
          observedAt: snapshot.observedAt,
          afterId: 'next-request',
        },
        expect.any(AbortSignal)
      )
    );
    expect(await screen.findByText(/Partial detail:/)).toBeInTheDocument();
    await waitFor(() =>
      expect(
        screen.getByRole('button', { name: 'Refresh snapshot' })
      ).not.toBeDisabled()
    );
    fireEvent.click(screen.getByRole('button', { name: 'Refresh snapshot' }));
    await waitFor(() =>
      expect(getAtomicSnapshot).toHaveBeenLastCalledWith(
        { hours: 24 },
        expect.any(AbortSignal)
      )
    );
  });
  it('renders per-attempt identity and loads provenance on selection', async () => {
    const workId = `work:${'a'.repeat(64)}`;
    vi.mocked(getAtomicSnapshot).mockResolvedValue({
      ...snapshot,
      attempts: [
        {
          atomicWorkId: workId,
          atomicAttemptId: 'attempt-1',
          executionId: 'execution-1',
          parentExecutionId: 'parent-1',
          jobRunId: 'run-1',
          jobType: 'SYNC_STOCK_PRICE',
          workType: 'SYMBOL',
          workKey: 'HOSE-VCB',
          businessDate: '2026-10-29',
          status: 'RUNNING',
          observation: 'PUBLISHED_BUT_UNFINISHED',
          ownerCount: 2,
          activeOwnerCount: 2,
          upstreamCount: 1,
          upstreamFailed: 0,
          upstreamUnfinished: 0,
          publishedMessages: 1,
          pendingMessages: 0,
          blockedMessages: 0,
          liveLeases: 0,
          expiredTokenMessages: 0,
          retryDelayedMessages: 0,
          firstPublishedAt: snapshot.since,
          publishAgeSeconds: 3600,
          publishedUnfinishedOver30m: true,
          identityMatches: true,
          statusIdentityMatches: null,
        },
      ],
    });
    vi.mocked(inspectAtomicWork).mockResolvedValue({
      atomicWorkId: workId,
      attemptsTruncated: false,
      ownersTruncated: false,
      upstreamsTruncated: false,
      attempts: [],
      owners: [],
      upstreams: [],
    });
    render(<WorkOperations />);
    fireEvent.click(await screen.findByRole('button', { name: workId }));
    expect(
      await screen.findByRole('heading', { name: 'Work provenance' })
    ).toBeInTheDocument();
    await waitFor(() =>
      expect(inspectAtomicWork).toHaveBeenCalledWith(
        workId,
        expect.any(AbortSignal)
      )
    );
    expect(
      screen.getByText('Investigate; not automatic FAILED')
    ).toBeInTheDocument();
  });
});
