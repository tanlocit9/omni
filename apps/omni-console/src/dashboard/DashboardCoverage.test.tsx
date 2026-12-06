import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

import { requireWidget } from './registry';

function Widget({ id }: { id: string }) {
  const definition = requireWidget(id);
  const Component = definition.component;
  return <Component definition={definition} />;
}

const provenance = {
  effectiveDataDate: '2026-12-04',
  generatedAt: '2026-12-04T12:00:00Z',
  dataVersions: {},
  truncated: false,
};

afterEach(() => vi.unstubAllGlobals());

it.each([
  ['eod.top-movers', 'Exchange', 'HNX', 'exchange=HNX'],
  ['signals.ichimoku', 'Ichimoku exchange', 'HNX', 'exchange=HNX'],
  [
    'signals.history',
    'Signal history strategy',
    'ICHIMOKU_V1',
    'strategy=ICHIMOKU_V1',
  ],
])(
  'lets the user change the scope of %s after a 503',
  async (id, label, value, query) => {
    const fetchMock = vi.fn(async () =>
      Response.json({ detail: 'Selected scope unavailable' }, { status: 503 })
    );
    vi.stubGlobal('fetch', fetchMock);

    render(<Widget id={id} />);
    await screen.findByText('Selected scope unavailable');
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
    await waitFor(() =>
      expect(fetchMock).toHaveBeenLastCalledWith(
        expect.stringContaining(query),
        expect.anything()
      )
    );
  }
);

it('keeps the Signal History symbol filter editable after an empty result', async () => {
  const fetchMock = vi.fn(async (url: string) => {
    const symbol = new URL(url, 'http://localhost').searchParams.get('symbol');
    return Response.json({
      ...provenance,
      exchange: 'HOSE',
      availableExchanges: ['HOSE'],
      strategy: 'CONFIRMED_TREND_EQUALS',
      symbol,
      limit: 10,
      history:
        symbol === 'MISSING'
          ? []
          : [
              {
                code: 'HPG',
                signalDate: '2026-12-04',
                signal: 'BULLISH',
                score: 0.5,
                reasonCodes: [],
                components: null,
                actualReturnT5: null,
                actualReturnT10: null,
                actualReturnT15: null,
                actualReturnT20: null,
              },
            ],
    });
  });
  vi.stubGlobal('fetch', fetchMock);

  render(<Widget id="signals.history" />);
  await screen.findByText('HPG');
  fireEvent.change(screen.getByLabelText('Signal history symbol'), {
    target: { value: 'MISSING' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Apply' }));
  await screen.findByText(/history is available for MISSING/);

  fireEvent.change(screen.getByLabelText('Signal history symbol'), {
    target: { value: 'HPG' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Apply' }));
  expect(await screen.findByText('HPG')).toBeInTheDocument();
  expect(fetchMock).toHaveBeenLastCalledWith(
    expect.stringContaining('symbol=HPG'),
    expect.anything()
  );
});

it('identifies limited coverage and missing comparable prices for HOSE breadth', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json({
        ...provenance,
        dataVersions: { AAA: 'v1', BBB: 'v2', CCC: 'v3' },
        truncated: true,
        metrics: { advancing: 1, declining: 0, unchanged: 0, total: 2 },
      })
    )
  );

  render(<Widget id="eod.market-breadth" />);
  expect(await screen.findByText('partial')).toBeInTheDocument();
  expect(screen.getByText('Exchange HOSE')).toBeInTheDocument();
  expect(screen.getByText(/limited set of rows/)).toBeInTheDocument();
  expect(
    screen.getByText(/2 rows returned from 3 catalog partitions/)
  ).toBeInTheDocument();
  expect(
    screen.getByText(/Comparable prices for 1 of 2 returned rows/)
  ).toBeInTheDocument();
  expect(screen.queryByText('ready')).not.toBeInTheDocument();
});

it('shows the date of each Ichimoku signal when the rows come from different dates', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json({
        ...provenance,
        signals: [
          {
            code: 'AAA',
            signal: 'BULLISH',
            signalDate: '2026-12-04',
            score: 2,
            reasonCodes: [],
          },
          {
            code: 'BBB',
            signal: 'BEARISH',
            signalDate: '2026-12-03',
            score: -1,
            reasonCodes: [],
          },
        ],
      })
    )
  );

  render(<Widget id="signals.ichimoku" />);
  expect(await screen.findByText('2026-12-03')).toHaveAttribute(
    'datetime',
    '2026-12-03'
  );
});
