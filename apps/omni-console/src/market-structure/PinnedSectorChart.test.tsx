import { act, fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import fixtureText from '../../../../libs/contracts/fixtures/market-structure-scanner-v1.json?raw';
import { PinnedSectorChart } from './PinnedSectorChart';
import {
  parseSectorScanner,
  type SectorChartResponse,
  type SectorPin,
} from './scannerContract';
import type { SectorChartRow } from './SectorChart';

vi.mock('./SectorChart', () => ({
  SectorChart: ({ row }: { row: SectorChartRow }) => (
    <output aria-label="Phiên trên biểu đồ">
      {row.state} {row.businessDate} {row.bars.at(-1)?.close}
    </output>
  ),
}));

const fixture = JSON.parse(fixtureText) as {
  scanner: unknown;
  charts: SectorChartResponse[];
};
const [ready, validEmpty, stale, missing] = parseSectorScanner(
  fixture.scanner
).rows;

function chartFor(pin: SectorPin) {
  return fixture.charts.find(
    (chart) => chart.pin.analysisDataVersion === pin.analysisDataVersion
  );
}

describe('PinnedSectorChart', () => {
  it('renders the exact OHLC for an eligible empty evaluation', async () => {
    render(
      <PinnedSectorChart
        selected={validEmpty}
        loadChart={async (pin) => chartFor(pin)}
      />
    );
    expect(
      await screen.findByLabelText('Phiên trên biểu đồ')
    ).toHaveTextContent(
      `VALID_EMPTY ${validEmpty.pin?.businessDate} ${
        chartFor(validEmpty.pin!)?.bars.at(-1)?.close
      }`
    );
  });

  it('rejects a different version and retries the same pin', async () => {
    const loadChart = vi.fn<
      (
        pin: SectorPin,
        signal: AbortSignal
      ) => Promise<SectorChartResponse | undefined>
    >(async () => chartFor(ready.pin!));
    render(<PinnedSectorChart selected={stale} loadChart={loadChart} />);
    const retry = await screen.findByRole('button', { name: 'Thử lại' });
    expect(screen.queryByLabelText('Phiên trên biểu đồ')).toBeNull();
    loadChart.mockImplementation(async (pin) => chartFor(pin));
    fireEvent.click(retry);
    expect(
      await screen.findByLabelText('Phiên trên biểu đồ')
    ).toHaveTextContent('STALE');
    expect(loadChart.mock.calls.map(([pin]) => pin)).toEqual([
      stale.pin,
      stale.pin,
    ]);
  });

  it('discards a late response after a new pin is explicitly selected', async () => {
    let finishFirst: (
      chart: SectorChartResponse | undefined
    ) => void = () => {};
    const loadChart = vi.fn<
      (
        pin: SectorPin,
        signal: AbortSignal
      ) => Promise<SectorChartResponse | undefined>
    >((pin) =>
      pin.analysisDataVersion === ready.pin?.analysisDataVersion
        ? new Promise<SectorChartResponse | undefined>((resolve) => {
            finishFirst = resolve;
          })
        : Promise.resolve(chartFor(pin))
    );
    const view = render(
      <PinnedSectorChart selected={ready} loadChart={loadChart} />
    );
    view.rerender(<PinnedSectorChart selected={stale} loadChart={loadChart} />);
    await act(async () => finishFirst(chartFor(ready.pin!)));
    expect(loadChart.mock.calls[0][1].aborted).toBe(true);
    expect(
      await screen.findByLabelText('Phiên trên biểu đồ')
    ).toHaveTextContent('STALE');
  });

  it('does not request a chart for a row without a pin', () => {
    const loadChart = vi.fn();
    render(<PinnedSectorChart selected={missing} loadChart={loadChart} />);
    expect(
      screen.getByText('Phiên đã chọn chưa có biểu đồ.')
    ).toBeInTheDocument();
    expect(loadChart).not.toHaveBeenCalled();
  });
});
