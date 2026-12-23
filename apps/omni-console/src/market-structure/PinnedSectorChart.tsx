import { useEffect, useState } from 'react';
import { SectorChart } from './SectorChart';
import {
  parseSectorChart,
  type SectorChartResponse,
  type SectorPin,
  type SectorScannerRow,
} from './scannerContract';

type LoadChart = (pin: SectorPin, signal: AbortSignal) => Promise<unknown>;
type ChartState = SectorChartResponse | 'unavailable' | 'loading';

export function PinnedSectorChart({
  selected,
  loadChart,
}: {
  selected: SectorScannerRow;
  loadChart: LoadChart;
}) {
  const pin = selected.pin;
  if (!pin) return <p>Phiên đã chọn chưa có biểu đồ.</p>;
  const key = JSON.stringify([
    pin.instrumentId,
    pin.listingId,
    pin.businessDate,
    Date.parse(pin.asOfAt),
    pin.analysisDataVersion,
    pin.eodDataVersion,
  ]);
  return (
    <SelectedChart
      key={key}
      selected={selected}
      pin={pin}
      loadChart={loadChart}
    />
  );
}

function SelectedChart({
  selected,
  pin,
  loadChart,
}: {
  selected: SectorScannerRow;
  pin: SectorPin;
  loadChart: LoadChart;
}) {
  const [selection] = useState(() => ({ row: selected, pin: { ...pin } }));
  const [state, setState] = useState<ChartState>('loading');
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const raw = await loadChart(selection.pin, controller.signal);
        if (!controller.signal.aborted) {
          setState(parseSectorChart(raw, selection.pin));
        }
      } catch {
        if (!controller.signal.aborted) setState('unavailable');
      }
    }
    void load();
    return () => controller.abort();
  }, [loadChart, retry, selection]);

  if (state === 'loading') return <p role="status">Đang tải biểu đồ…</p>;
  if (state === 'unavailable') {
    return (
      <div>
        <p role="status">Không đọc được biểu đồ của phiên bản đã chọn.</p>
        <button
          type="button"
          onClick={() => {
            setState('loading');
            setRetry(retry + 1);
          }}
        >
          Thử lại
        </button>
      </div>
    );
  }

  const { row } = selection;
  const observation = row.observation;
  return (
    <SectorChart
      row={{
        id: row.symbol,
        symbol: row.symbol,
        cutoff: state.pin.asOfAt,
        businessDate: state.pin.businessDate,
        state:
          row.state === 'STALE' ? 'STALE' : observation?.state ?? 'VALID_EMPTY',
        reason:
          observation?.reason ??
          'Phiên này đã được đánh giá và không có cảnh báo vùng giá.',
        side: observation?.side ?? null,
        distanceAtr: observation?.distanceAtr ?? null,
        low: observation?.low ?? null,
        high: observation?.high ?? null,
        priceUnit: state.priceUnit,
        bars: state.bars,
      }}
    />
  );
}
