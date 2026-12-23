import { useState } from 'react';
import { SectorChart } from './SectorChart';
import {
  pilotSectorName,
  pilotSectorRows,
  type SectorRow,
  type ZoneState,
} from './pilotSectorRows';

const statusLabels: Record<ZoneState, string> = {
  APPROACHING: 'Đang tiến gần',
  TOUCHED_THIS_SESSION: 'Đã chạm trong phiên',
  NEAR_ZONE: 'Vẫn gần vùng',
  BREAK: 'Đóng cửa xuyên vùng',
  UNAVAILABLE: 'Thiếu EOD tại phiên',
  NO_FIXTURE: 'Chưa có dữ liệu mẫu',
};

const statusOptions = Object.keys(statusLabels) as ZoneState[];
const distanceFormat = new Intl.NumberFormat('vi-VN', {
  maximumFractionDigits: 2,
});

function sideLabel(side: SectorRow['side']) {
  if (side === 'SUPPORT') return 'Hỗ trợ';
  if (side === 'RESISTANCE') return 'Kháng cự';
  return null;
}

export function SectorScannerPage() {
  const [symbol, setSymbol] = useState('');
  const [status, setStatus] = useState('all');
  const [selection, setSelection] = useState<string | null>(null);
  const search = symbol.trim().toUpperCase();
  const visibleRows = pilotSectorRows.filter(
    (row) =>
      row.symbol.toUpperCase().includes(search) &&
      (status === 'all' || row.state === status)
  );
  const selectedRow =
    visibleRows.find((row) => row.id === selection) ??
    visibleRows.find((row) => row.bars.length > 0) ??
    visibleRows[0] ??
    null;

  return (
    <section
      aria-labelledby="sector-scanner-title"
      className="min-w-0 px-(--page-gutter) py-6"
    >
      <header className="mb-5">
        <h2
          id="sector-scanner-title"
          className="m-0 text-2xl font-semibold tracking-tight"
        >
          Quét cấu trúc thị trường
        </h2>
        <p className="mt-2 mb-0 text-sm text-console-muted">
          Dữ liệu mô phỏng · Chọn một mã để xem vùng giá và lý do cuối phiên.
        </p>
      </header>

      <div className="grid items-start gap-4 xl:grid-cols-[minmax(17rem,0.9fr)_minmax(0,1.65fr)]">
        <section
          aria-label="Danh sách mã"
          className="min-w-0 rounded-xl border border-solid border-console-line bg-console-panel"
        >
          <div className="space-y-3 p-3 sm:p-4">
            <h3 className="m-0 text-sm font-semibold">{pilotSectorName}</h3>
            <div className="grid grid-cols-2 gap-3">
              <label className="min-w-0 text-xs font-semibold text-console-muted">
                Mã cổ phiếu
                <input
                  type="search"
                  value={symbol}
                  onChange={(event) => setSymbol(event.currentTarget.value)}
                  placeholder="Tìm theo mã"
                  className="mt-1.5 block min-h-10 w-full min-w-0 rounded-md border border-solid border-console-line bg-console-inset px-2.5 text-sm text-white focus-visible:outline-2 focus-visible:outline-console-accent"
                />
              </label>
              <label className="min-w-0 text-xs font-semibold text-console-muted">
                Trạng thái
                <select
                  value={status}
                  onChange={(event) => setStatus(event.currentTarget.value)}
                  className="mt-1.5 block min-h-10 w-full min-w-0 rounded-md border border-solid border-console-line bg-console-inset px-2.5 text-sm text-white focus-visible:outline-2 focus-visible:outline-console-accent"
                >
                  <option value="all">Tất cả trạng thái</option>
                  {statusOptions.map((option) => (
                    <option key={option} value={option}>
                      {statusLabels[option]}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p role="status" className="m-0 text-xs text-console-muted">
              {visibleRows.length}/{pilotSectorRows.length} mã
            </p>
          </div>

          {visibleRows.length > 0 ? (
            <ul
              aria-label="Kết quả quét"
              className="m-0 max-h-72 list-none space-y-1 overflow-auto border-0 border-t border-solid border-console-line p-2 sm:max-h-96 xl:max-h-[min(34rem,65vh)]"
            >
              {visibleRows.map((row) => {
                const selected = selectedRow?.id === row.id;
                const side = sideLabel(row.side);
                return (
                  <li key={row.id}>
                    <button
                      type="button"
                      aria-pressed={selected}
                      onClick={() => setSelection(row.id)}
                      className={[
                        'flex min-h-12 w-full min-w-0 items-center justify-between gap-2 rounded-md border border-solid px-2.5 py-2 text-left text-white',
                        selected
                          ? 'border-console-accent bg-console-accent-soft'
                          : 'border-transparent bg-console-panel hover:bg-console-raised',
                      ].join(' ')}
                    >
                      <span className="min-w-0">
                        <span className="block font-semibold">
                          {row.symbol}
                        </span>
                        <span className="block text-xs text-console-muted">
                          {statusLabels[row.state]}
                          {side && <> · {side}</>}
                        </span>
                      </span>
                      <span className="shrink-0 text-right font-mono text-xs text-console-muted">
                        {row.distanceAtr !== null && (
                          <span className="block">
                            {distanceFormat.format(row.distanceAtr)} ATR
                          </span>
                        )}
                        {row.cutoff && (
                          <time dateTime={row.cutoff}>
                            {row.cutoff
                              .slice(0, 10)
                              .split('-')
                              .reverse()
                              .join('/')}
                          </time>
                        )}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="m-0 border-0 border-t border-solid border-console-line p-4 text-sm text-console-muted">
              Không có mã phù hợp với bộ lọc.
            </p>
          )}
        </section>

        <section aria-label="Chi tiết mã đã chọn" className="min-w-0">
          <SectorChart row={selectedRow} />
        </section>
      </div>
    </section>
  );
}
