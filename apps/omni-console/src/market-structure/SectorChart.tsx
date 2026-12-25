import { useEffect, useId, useMemo, useRef } from 'react';
import type { SectorRow } from './pilotSectorRows';

export type SectorChartRow = Omit<SectorRow, 'state'> & {
  state: SectorRow['state'] | 'VALID_EMPTY' | 'STALE';
  businessDate?: string;
};

const statusLabel = {
  APPROACHING: 'Đang tiến gần',
  TOUCHED_THIS_SESSION: 'Đã chạm trong phiên',
  NEAR_ZONE: 'Vẫn gần vùng',
  BREAK: 'Đóng cửa xuyên vùng',
  UNAVAILABLE: 'Thiếu EOD tại phiên',
  NO_FIXTURE: 'Chưa có dữ liệu mẫu',
  VALID_EMPTY: 'Đã đánh giá · Không có cảnh báo',
  STALE: 'Phiên đã chọn là phiên cũ',
} satisfies Record<SectorChartRow['state'], string>;

const priceFormat = new Intl.NumberFormat('vi-VN', {
  maximumFractionDigits: 4,
});
const axisFormat = new Intl.NumberFormat('vi-VN', {
  notation: 'compact',
  maximumFractionDigits: 2,
});
const distanceFormat = new Intl.NumberFormat('vi-VN', {
  maximumFractionDigits: 2,
});
const cutoffFormat = new Intl.DateTimeFormat('vi-VN', {
  dateStyle: 'short',
  timeStyle: 'short',
  timeZone: 'Asia/Ho_Chi_Minh',
});
const missing = 'Chưa có dữ liệu';

const formatPrice = (value: number | null | undefined) =>
  value == null || !Number.isFinite(value)
    ? missing
    : priceFormat.format(value);

type PriceBand = { low: number; high: number };

function drawChart(
  canvas: HTMLCanvasElement,
  bars: SectorRow['bars'],
  band: PriceBand | null,
  side: SectorRow['side'],
  broken: boolean
) {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  const context = canvas.getContext('2d');
  if (!context) return;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  context.scale(ratio, ratio);

  const styles = window.getComputedStyle(canvas);
  const accent = styles.getPropertyValue('--color-console-accent').trim();
  const muted = styles.getPropertyValue('--color-console-muted').trim();
  const line = styles.getPropertyValue('--color-console-line').trim();
  const danger = styles.getPropertyValue('--color-console-danger').trim();
  const prices = bars.map((bar) => bar.close);
  if (band) prices.push(band.low, band.high);
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const padding = Math.max((max - min) * 0.1, Math.abs(max) * 0.005, 0.001);
  const top = 15;
  const bottom = height - 26;
  const left = 49;
  const right = width - 10;
  const x = (index: number) =>
    bars.length === 1
      ? right
      : left + (index * (right - left)) / (bars.length - 1);
  const y = (value: number) =>
    top +
    ((max + padding - value) * (bottom - top)) / (max - min + 2 * padding);

  context.font = '11px system-ui';
  context.strokeStyle = line;
  context.fillStyle = muted;
  for (let tick = 0; tick < 5; tick++) {
    const value = min - padding + (tick * (max - min + 2 * padding)) / 4;
    const topAt = y(value);
    context.beginPath();
    context.moveTo(left, topAt);
    context.lineTo(right, topAt);
    context.stroke();
    context.fillText(axisFormat.format(value), 3, topAt + 4);
  }

  if (band) {
    const bandColor = side === 'RESISTANCE' ? danger : accent;
    context.fillStyle = bandColor;
    context.globalAlpha = 0.15;
    const bandTop = y(band.high);
    context.fillRect(
      left,
      bandTop,
      right - left,
      Math.max(1, y(band.low) - bandTop)
    );
    context.globalAlpha = 1;
    context.strokeStyle = bandColor;
    context.setLineDash(broken ? [5, 4] : []);
    for (const level of [band.low, band.high]) {
      context.beginPath();
      context.moveTo(left, y(level));
      context.lineTo(right, y(level));
      context.stroke();
    }
    context.setLineDash([]);
  }

  context.strokeStyle = accent;
  context.lineWidth = 2;
  context.beginPath();
  bars.forEach((bar, index) => {
    if (index === 0) context.moveTo(x(index), y(bar.close));
    else context.lineTo(x(index), y(bar.close));
  });
  context.stroke();
  const last = bars[bars.length - 1];
  context.fillStyle = accent;
  context.beginPath();
  context.arc(x(bars.length - 1), y(last.close), 3, 0, Math.PI * 2);
  context.fill();
  context.fillStyle = muted;
  if (bars.length > 1) context.fillText(bars[0].date, left, height - 7);
  context.textAlign = 'right';
  context.fillText(last.date, right, height - 7);
}

export function SectorChart({ row }: { row: SectorChartRow | null }) {
  const headingId = useId();
  const chart = useRef<HTMLCanvasElement>(null);
  const cutoffTime = row?.cutoff ? new Date(row.cutoff) : null;
  const cutoff = row?.businessDate ?? row?.cutoff?.slice(0, 10);
  const cutoffDate =
    cutoff && /^\d{4}-\d{2}-\d{2}$/.test(cutoff) ? cutoff : null;
  const sourceBars = row?.bars;
  const bars = useMemo(
    () =>
      cutoffDate
        ? (sourceBars ?? [])
            .filter(
              (bar) => bar.date <= cutoffDate && Number.isFinite(bar.close)
            )
            .sort((left, right) => left.date.localeCompare(right.date))
        : [],
    [sourceBars, cutoffDate]
  );
  const low = row?.low ?? null;
  const high = row?.high ?? null;
  const side = row?.side ?? null;
  const band = useMemo(
    () =>
      low !== null &&
      high !== null &&
      Number.isFinite(low) &&
      Number.isFinite(high) &&
      low <= high
        ? { low, high }
        : null,
    [low, high]
  );
  const broken = row?.state === 'BREAK';
  const exactClose = bars.find((bar) => bar.date === cutoffDate)?.close;

  useEffect(() => {
    const canvas = chart.current;
    if (!canvas || !bars.length || typeof ResizeObserver === 'undefined')
      return;
    const redraw = () => drawChart(canvas, bars, band, side, broken);
    redraw();
    const observer = new ResizeObserver(redraw);
    observer.observe(canvas);
    return () => observer.disconnect();
  }, [bars, band, side, broken]);

  return (
    <section
      aria-labelledby={headingId}
      className="min-w-0 rounded-xl border border-solid border-console-line bg-console-panel p-4"
    >
      <h2 className="mt-0 mb-2 text-lg" id={headingId}>
        {row
          ? row.symbol + ' · Cấu trúc thị trường'
          : 'Chi tiết cấu trúc thị trường'}
      </h2>
      {!row ? (
        <p className="mb-0 text-console-muted">Chọn một mã để xem dữ liệu.</p>
      ) : (
        <>
          <p className="my-1 font-semibold">{statusLabel[row.state]}</p>
          <p
            className="mt-1 mb-4 text-sm text-console-muted"
            aria-label="Lý do"
          >
            {row.reason}
          </p>
          <dl className="my-4 grid grid-cols-[repeat(auto-fit,minmax(8rem,1fr))] gap-3">
            <div>
              <dt className="text-xs text-console-muted">Cutoff dữ liệu</dt>
              <dd className="m-0 tabular-nums">
                {row.cutoff &&
                cutoffTime &&
                Number.isFinite(cutoffTime.getTime()) ? (
                  <time dateTime={row.cutoff} title={row.cutoff}>
                    {cutoffFormat.format(cutoffTime)}
                  </time>
                ) : (
                  missing
                )}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-console-muted">
                Giá đóng cửa tại cutoff
              </dt>
              <dd className="m-0 tabular-nums">{formatPrice(exactClose)}</dd>
            </div>
            <div>
              <dt className="text-xs text-console-muted">
                {side === 'SUPPORT'
                  ? 'Vùng hỗ trợ'
                  : side === 'RESISTANCE'
                  ? 'Vùng kháng cự'
                  : 'Vùng giá'}
              </dt>
              <dd className="m-0 tabular-nums">
                {band
                  ? formatPrice(band.low) + '–' + formatPrice(band.high)
                  : missing}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-console-muted">Khoảng cách</dt>
              <dd className="m-0 tabular-nums">
                {row.distanceAtr == null
                  ? missing
                  : distanceFormat.format(row.distanceAtr) + ' ATR'}
              </dd>
            </div>
          </dl>
          {bars.length ? (
            <>
              <figure className="m-0 min-w-0">
                <canvas
                  ref={chart}
                  role="img"
                  aria-label={
                    row.symbol + ' · Giá đóng cửa điều chỉnh đến ' + cutoffDate
                  }
                  data-cutoff={cutoffDate}
                  className="block h-56 w-full rounded-lg bg-console-inset sm:h-72"
                />
                <figcaption className="mt-2 text-xs text-console-muted">
                  Giá đóng cửa điều chỉnh{' '}
                  {row.priceUnit && '(' + row.priceUnit + ')'}
                  {band &&
                    (broken
                      ? ' · Nét đứt: vùng đã phá tại cutoff'
                      : ' · Dải tô: vùng tại cutoff')}
                </figcaption>
              </figure>
              <details className="mt-4 border-t border-solid border-console-line pt-3">
                <summary className="cursor-pointer text-sm text-console-accent">
                  Bảng giá OHLC điều chỉnh ({bars.length} phiên)
                </summary>
                <div
                  role="region"
                  aria-label={row.symbol + ' · Bảng giá OHLC điều chỉnh'}
                  tabIndex={0}
                  className="mt-3 overflow-x-auto rounded-lg focus-visible:outline-2 focus-visible:outline-console-accent"
                >
                  <table className="w-full border-collapse text-left text-sm tabular-nums">
                    <caption className="sr-only">
                      Giá điều chỉnh đến {cutoffDate}
                    </caption>
                    <thead className="text-console-muted">
                      <tr>
                        {[
                          'Ngày',
                          'Mở cửa',
                          'Cao nhất',
                          'Thấp nhất',
                          'Đóng cửa',
                        ].map((value) => (
                          <th className="px-2 py-2" scope="col" key={value}>
                            {value}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {bars.map((bar) => (
                        <tr
                          className="border-t border-solid border-console-line whitespace-nowrap"
                          data-date={bar.date}
                          key={bar.date}
                        >
                          <th className="px-2 py-2 font-normal" scope="row">
                            <time dateTime={bar.date}>{bar.date}</time>
                          </th>
                          <td className="px-2 py-2">{formatPrice(bar.open)}</td>
                          <td className="px-2 py-2">{formatPrice(bar.high)}</td>
                          <td className="px-2 py-2">{formatPrice(bar.low)}</td>
                          <td className="px-2 py-2">
                            {formatPrice(bar.close)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </>
          ) : (
            <p className="mb-0 text-console-muted">
              Chưa có giá điều chỉnh tại cutoff.
            </p>
          )}
        </>
      )}
    </section>
  );
}
