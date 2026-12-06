import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { App } from './App';

vi.stubGlobal(
  'fetch',
  vi.fn((input: RequestInfo | URL) => {
    const url = String(input);
    const payload = url.includes('/dashboard/freshness')
      ? {
          generatedAt: '2026-08-31T12:00:00Z',
          datasets: [
            {
              dataset: 'eod',
              status: 'READY',
              generatedAt: '2026-08-31T11:00:00Z',
              effectiveDataDate: '2026-08-29',
              dataVersion: `sha256:${'a'.repeat(64)}`,
              partitionCount: 2,
            },
          ],
        }
      : url.includes('/dashboard/market-breadth')
      ? {
          effectiveDataDate: '2026-08-29',
          generatedAt: '2026-08-31T11:00:00Z',
          dataVersions: { AAA: `sha256:${'a'.repeat(64)}` },
          truncated: false,
          metrics: { advancing: 1, declining: 0, unchanged: 0, total: 1 },
        }
      : url.includes('/dashboard/top-movers')
      ? {
          effectiveDataDate: '2026-08-29',
          generatedAt: '2026-08-31T11:00:00Z',
          dataVersions: { AAA: `sha256:${'a'.repeat(64)}` },
          truncated: false,
          limit: 5,
          gainers: [
            { code: 'AAA', close: 110, previousClose: 100, changePercent: 10 },
          ],
          losers: [
            { code: 'BBB', close: 90, previousClose: 100, changePercent: -10 },
          ],
        }
      : url.includes('/dashboard/ichimoku-signals')
      ? {
          effectiveDataDate: '2026-08-29',
          generatedAt: '2026-08-31T11:00:00Z',
          dataVersions: { signals: `sha256:${'a'.repeat(64)}` },
          truncated: false,
          exchange: 'HOSE',
          limit: 10,
          signals: [
            {
              code: 'AAA',
              signalDate: '2026-08-29',
              signal: 'BULLISH',
              price: 110,
              score: 4,
              reasonCodes: ['PRICE_ABOVE_CLOUD', 'SCORE_4'],
            },
          ],
        }
      : url.includes('/dashboard/signal-history')
      ? {
          effectiveDataDate: '2026-08-29',
          generatedAt: '2026-08-31T11:00:00Z',
          dataVersions: { signals: `sha256:${'b'.repeat(64)}` },
          truncated: false,
          exchange: 'HOSE',
          availableExchanges: ['HOSE'],
          symbol: null,
          limit: 10,
          history: [
            {
              code: 'AAA',
              signalDate: '2026-08-29',
              signal: 'BULLISH',
              price: 110,
              score: 4,
              reasonCodes: ['PRICE_ABOVE_MA50', 'SCORE_4'],
              actualReturnT5: 0.035,
              actualReturnT10: null,
              actualReturnT15: null,
              actualReturnT20: null,
            },
          ],
        }
      : [];
    return Promise.resolve({ ok: true, json: () => Promise.resolve(payload) });
  })
);

beforeEach(() => window.history.replaceState(null, '', '/'));
afterEach(cleanup);

describe('App', () => {
  it('restores a linked request without the empty catalog overriding Work Operations', async () => {
    window.history.replaceState(
      null,
      '',
      '/?view=work&requestId=request-linked&keep=yes'
    );
    render(<App />);
    expect(
      screen.getByRole('heading', { name: 'Work Operations' })
    ).toBeInTheDocument();
    await screen.findByRole('heading', { name: 'Request detail' });
    await waitFor(() =>
      expect(
        screen.getByRole('button', { name: 'Work Operations' })
      ).toHaveAttribute('aria-current', 'page')
    );
    fireEvent.click(screen.getByRole('button', { name: 'Close request' }));
    expect(new URLSearchParams(window.location.search).has('requestId')).toBe(
      false
    );
    expect(new URLSearchParams(window.location.search).get('keep')).toBe('yes');
  });

  it('opens a request-only deep link even when the catalog is empty', async () => {
    window.history.replaceState(null, '', '/?requestId=%20request-linked%20');
    render(<App />);

    expect(
      await screen.findByRole('heading', { name: 'Request detail' })
    ).toBeInTheDocument();
    expect(screen.getByText('request-linked')).toBeInTheDocument();
  });

  it('prioritizes an explicit non-work view over an incidental request ID', async () => {
    window.history.replaceState(
      null,
      '',
      '/?view=explorer&requestId=request-other'
    );
    render(<App />);

    expect(
      await screen.findByText('No metadata partition found.')
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('heading', { name: 'Request detail' })
    ).not.toBeInTheDocument();
  });

  it('falls back to Explorer only when navigation is implicit', async () => {
    render(<App />);

    expect(
      await screen.findByText('No metadata partition found.')
    ).toBeInTheDocument();
    expect(new URLSearchParams(window.location.search).has('view')).toBe(false);
  });

  it('follows browser history route changes and persists manual navigation', async () => {
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: 'Work Operations' }));
    expect(new URLSearchParams(window.location.search).get('view')).toBe(
      'work'
    );
    window.history.replaceState(
      null,
      '',
      '/?view=work&requestId=history-request'
    );
    fireEvent.popState(window);
    expect(
      await screen.findByRole('heading', { name: 'Request detail' })
    ).toBeInTheDocument();
    expect(screen.getByText('history-request')).toBeInTheDocument();
  });
  it('opens on Market Review before implicit catalog fallback', () => {
    render(<App />);

    expect(
      screen.getByRole('heading', { name: 'Omni Console' })
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: 'Market Review' })
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Market Review' })
    ).toHaveAttribute('aria-current', 'page');
    expect(screen.getByText('Market breadth')).toBeInTheDocument();
    expect(screen.getByText('Data freshness')).toBeInTheDocument();
    expect(screen.getAllByLabelText('Loading widget')).toHaveLength(5);
    expect(screen.getByText('Ichimoku signals')).toBeInTheDocument();
    expect(screen.getByText('Signal history')).toBeInTheDocument();
  });

  it.each(['requests', 'backfill', 'diagnostics'])(
    'does not mount unrelated operations views for %s',
    (view) => {
      const fetch = vi.mocked(globalThis.fetch);
      fetch.mockClear();
      window.history.replaceState(null, '', `/?view=${view}`);
      render(<App />);

      expect(
        screen.queryByRole('region', { name: 'Backfill calendar' }) !== null
      ).toBe(view === 'backfill');
      const urls = fetch.mock.calls.map(([input]) => String(input));
      expect(urls.some((url) => url.includes('/atomic-work/snapshot'))).toBe(
        view === 'diagnostics'
      );
      expect(urls.some((url) => url.includes('/atomic-work/requests'))).toBe(
        view === 'requests'
      );
      expect(
        urls.some((url) => url.includes('/atomic-work/published-unfinished'))
      ).toBe(view === 'diagnostics');
    }
  );

  it.each([
    ['Dataset Explorer', 'Datasets'],
    ['SQL Console', 'SQL Console'],
    ['Job Definitions', 'Job catalog'],
    ['Work Operations', 'Work Operations'],
  ])('keeps %s reachable', (buttonName, expectedHeading) => {
    render(<App />);

    fireEvent.click(screen.getByRole('button', { name: buttonName }));

    expect(screen.getByRole('button', { name: buttonName })).toHaveAttribute(
      'aria-current',
      'page'
    );
    expect(
      screen.getByRole('heading', { name: expectedHeading })
    ).toBeInTheDocument();
  });

  it('keeps an empty Dataset Explorer read-only while manual recovery is deferred', async () => {
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: 'Dataset Explorer' }));

    expect(
      await screen.findByText('No metadata partition found.')
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /sync.*metadata/i })
    ).not.toBeInTheDocument();
  });

  it('returns to Market Review using the original dashboard route ID', () => {
    render(<App />);

    fireEvent.click(screen.getByRole('button', { name: 'Dataset Explorer' }));
    fireEvent.click(screen.getByRole('button', { name: 'Market Review' }));

    expect(new URLSearchParams(window.location.search).get('view')).toBe(
      'dashboard'
    );
    expect(
      screen.getByRole('heading', { name: 'Market Review' })
    ).toBeInTheDocument();
  });
});
