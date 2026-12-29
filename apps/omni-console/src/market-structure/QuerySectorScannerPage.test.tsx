import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import fixtureText from '../../../../libs/contracts/fixtures/market-structure-scanner-v1.json?raw';
import { QuerySectorScannerPage } from './QuerySectorScannerPage';
import {
  parseSectorScanner,
  type SectorChartResponse,
} from './scannerContract';
import type { SectorChartRow } from './SectorChart';

vi.mock('./SectorChart', () => ({
  SectorChart: ({ row }: { row: SectorChartRow }) => (
    <output aria-label="Phiên đang xem">
      {row.state} {row.businessDate} {row.bars.at(-1)?.close}
    </output>
  ),
}));

const fixture = JSON.parse(fixtureText) as {
  scanner: unknown;
  charts: SectorChartResponse[];
};
const scanner = parseSectorScanner(fixture.scanner);

afterEach(() => vi.unstubAllGlobals());

describe('QuerySectorScannerPage', () => {
  it.each([null, '2026-12-25'])(
    'shows the active episode start %s',
    async (startedOn) => {
      const row = scanner.rows.find((item) => item.state === 'READY')!;
      vi.stubGlobal(
        'fetch',
        vi.fn().mockResolvedValue(
          Response.json({
            ...scanner,
            rows: [
              {
                ...row,
                observation: {
                  ...row.observation!,
                  episode: { startedOn, observedSessions: 2 },
                },
              },
            ],
          })
        )
      );

      render(<QuerySectorScannerPage />);
      expect(await screen.findByText(/2 phiên liên tiếp/)).toHaveTextContent(
        startedOn ? `Từ ${startedOn}` : 'Chưa rõ phiên bắt đầu'
      );
    }
  );

  it('opens valid-empty OHLC by the exact pin and keeps it on Scanner refresh', async () => {
    const row = scanner.rows.find((item) => item.state === 'VALID_EMPTY')!;
    const chart = fixture.charts.find(
      (item) => item.pin.listingId === row.pin?.listingId
    )!;
    const updated = {
      ...scanner,
      rows: scanner.rows.map((item) =>
        item.symbol === row.symbol
          ? {
              ...row,
              pin: { ...row.pin!, eodDataVersion: `sha256:${'9'.repeat(64)}` },
            }
          : item
      ),
    };
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(Response.json(scanner))
      .mockResolvedValueOnce(Response.json(chart))
      .mockResolvedValueOnce(Response.json(updated));
    vi.stubGlobal('fetch', fetch);

    render(<QuerySectorScannerPage />);
    const name = new RegExp(`${row.symbol}.*Không có cảnh báo`);
    fireEvent.click(await screen.findByRole('button', { name }));
    expect(await screen.findByLabelText('Phiên đang xem')).toHaveTextContent(
      `VALID_EMPTY ${row.pin?.businessDate} ${chart.bars.at(-1)?.close}`
    );
    expect(fetch).toHaveBeenNthCalledWith(
      2,
      expect.stringContaining('/v1/market-structure/chart'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify(row.pin),
        signal: expect.any(AbortSignal),
      })
    );
    fireEvent.click(screen.getByRole('button', { name: 'Tải lại danh sách' }));
    await waitFor(() =>
      expect(screen.getByRole('button', { name })).toHaveAttribute(
        'aria-pressed',
        'false'
      )
    );
    expect(screen.getByLabelText('Phiên đang xem')).toHaveTextContent(
      'VALID_EMPTY'
    );
    expect(fetch).toHaveBeenCalledTimes(3);
  });

  it('keeps the stale pin when Query reports that its chart is unavailable', async () => {
    const row = scanner.rows.find((item) => item.state === 'STALE')!;
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(Response.json(scanner))
      .mockResolvedValueOnce(
        Response.json({ detail: 'Not available' }, { status: 404 })
      )
      .mockResolvedValueOnce(
        Response.json({ detail: 'Not available' }, { status: 404 })
      );
    vi.stubGlobal('fetch', fetch);

    render(<QuerySectorScannerPage />);
    fireEvent.click(
      await screen.findByRole('button', {
        name: new RegExp(`${row.symbol}.*Có kết quả từ phiên trước`),
      })
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Thử lại' }));
    expect(
      await screen.findByText('Không đọc được biểu đồ của phiên bản đã chọn.')
    ).toBeInTheDocument();
    expect(fetch.mock.calls.slice(1).map(([, init]) => init.body)).toEqual([
      JSON.stringify(row.pin),
      JSON.stringify(row.pin),
    ]);
    expect(screen.queryByLabelText('Phiên đang xem')).not.toBeInTheDocument();
  });

  it.each([
    [
      Response.json({ detail: 'Unavailable' }, { status: 503 }),
      'Query chưa được cấu hình nguồn Market Structure.',
    ],
    [Response.json({ rows: [] }), 'Không đọc được danh sách từ Query.'],
  ])(
    'reports unavailable or invalid Scanner data without local fallback',
    async (response, message) => {
      const fetch = vi.fn().mockResolvedValue(response);
      vi.stubGlobal('fetch', fetch);
      render(<QuerySectorScannerPage />);
      expect(await screen.findByRole('alert')).toHaveTextContent(message);
      expect(
        screen.queryByRole('list', { name: 'Kết quả quét từ Query' })
      ).not.toBeInTheDocument();
      expect(fetch).toHaveBeenCalledTimes(1);
    }
  );
});
