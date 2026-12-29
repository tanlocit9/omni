import { useEffect, useState } from 'react';
import { ApiError, queryServiceRequest } from '../api';
import { PinnedSectorChart } from './PinnedSectorChart';
import { pilotSectorName } from './pilotSectorRows';
import {
  parseSectorScanner,
  type SectorPin,
  type SectorScannerResponse,
  type SectorScannerRow,
  type SectorScannerState,
} from './scannerContract';

const labels: Record<SectorScannerState, string> = {
  READY: 'Đã đánh giá · Có cảnh báo',
  VALID_EMPTY: 'Đã đánh giá · Không có cảnh báo',
  STALE: 'Có kết quả từ phiên trước',
  MISSING_EOD: 'Thiếu dữ liệu cuối phiên',
  PENDING: 'Đang chờ kết quả',
  NON_TRADING: 'Không giao dịch',
};

function loadChart(pin: SectorPin, signal: AbortSignal) {
  return queryServiceRequest<unknown>('/v1/market-structure/chart', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(pin),
    signal,
  });
}

export function QuerySectorScannerPage() {
  const [scanner, setScanner] = useState<SectorScannerResponse | null>(null);
  const [selected, setSelected] = useState<SectorScannerRow | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(true);
  const [request, setRequest] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const wire = await queryServiceRequest<unknown>(
          '/v1/market-structure/scanner',
          { signal: controller.signal }
        );
        if (!controller.signal.aborted) setScanner(parseSectorScanner(wire));
      } catch (failure) {
        if (!controller.signal.aborted) {
          setScanner(null);
          setError(
            failure instanceof ApiError && failure.status === 503
              ? 'Query chưa được cấu hình nguồn Market Structure.'
              : 'Không đọc được danh sách từ Query.'
          );
        }
      } finally {
        if (!controller.signal.aborted) setPending(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [request]);

  function reload() {
    setError(null);
    setPending(true);
    setRequest((value) => value + 1);
  }

  return (
    <section aria-labelledby="query-sector-title" className="min-w-0 space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="query-sector-title" className="m-0 text-2xl font-semibold">
            Quét cấu trúc thị trường
          </h2>
          <p className="mt-2 mb-0 text-sm text-console-muted">
            Nguồn thử nghiệm qua Query
          </p>
        </div>
        <button
          type="button"
          disabled={pending}
          onClick={reload}
          className="rounded-md border border-solid border-console-line px-3 py-2 text-sm disabled:opacity-50"
        >
          Tải lại danh sách
        </button>
      </header>
      {pending && <p role="status">Đang tải danh sách từ Query…</p>}
      {error && <p role="alert">{error}</p>}
      <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(17rem,0.9fr)_minmax(0,1.65fr)]">
        {scanner && (
          <section className="min-w-0 rounded-xl border border-solid border-console-line bg-console-panel p-4">
            <h3 className="m-0 text-sm font-semibold">
              {scanner.groupId === 'system-cw-tcbs'
                ? pilotSectorName
                : scanner.groupId === 'system-cw-tcbs-acb-pilot'
                ? `${pilotSectorName} · thử nghiệm ACB`
                : scanner.groupId}
            </h3>
            <p className="text-sm text-console-muted">
              Phiên{' '}
              <time dateTime={scanner.businessDate}>
                {scanner.businessDate}
              </time>
            </p>
            {scanner.rows.length === 0 ? (
              <p>Không có mã trong danh sách.</p>
            ) : (
              <ul
                aria-label="Kết quả quét từ Query"
                className="m-0 max-h-96 list-none space-y-1 overflow-auto p-0"
              >
                {scanner.rows.map((row) => (
                  <li key={row.symbol}>
                    <button
                      type="button"
                      aria-pressed={selected === row}
                      onClick={() => setSelected(row)}
                      className="flex w-full flex-wrap items-center justify-between gap-2 rounded-md px-2 py-2 text-left hover:bg-console-raised aria-pressed:bg-console-accent-soft"
                    >
                      <span className="font-semibold">{row.symbol}</span>
                      <span className="text-sm text-console-muted">
                        {labels[row.state]}
                      </span>
                      {row.observation?.episode && (
                        <span className="basis-full text-xs text-console-muted">
                          {row.observation.episode.observedSessions} phiên liên
                          tiếp
                          {row.observation.episode.startedOn ? (
                            <>
                              {' · Từ '}
                              <time
                                dateTime={row.observation.episode.startedOn}
                              >
                                {row.observation.episode.startedOn}
                              </time>
                            </>
                          ) : (
                            ' · Chưa rõ phiên bắt đầu'
                          )}
                        </span>
                      )}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}
        <section aria-label="Biểu đồ từ Query" className="min-w-0">
          {selected ? (
            <PinnedSectorChart selected={selected} loadChart={loadChart} />
          ) : (
            scanner && <p>Chọn một mã để xem biểu đồ theo phiên.</p>
          )}
        </section>
      </div>
    </section>
  );
}
