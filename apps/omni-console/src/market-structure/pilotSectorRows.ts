import fixtures from './pilotSectorFixtures.json';

export type ZoneState =
  | 'APPROACHING'
  | 'TOUCHED_THIS_SESSION'
  | 'NEAR_ZONE'
  | 'BREAK'
  | 'UNAVAILABLE'
  | 'NO_FIXTURE';

export type SectorRow = {
  id: string;
  symbol: string;
  cutoff: string | null;
  side: 'SUPPORT' | 'RESISTANCE' | null;
  state: ZoneState;
  reason: string;
  distanceAtr: number | null;
  low: number | null;
  high: number | null;
  priceUnit: string | null;
  bars: readonly {
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
  }[];
};

export const pilotSectorName = 'Cổ phiếu cơ sở CW · TCBS';

const pilotMembers = [
  'ACB',
  'FPT',
  'HDB',
  'HPG',
  'LPB',
  'MBB',
  'MSN',
  'MWG',
  'SHB',
  'SSB',
  'STB',
  'TCB',
  'TPB',
  'VHM',
  'VIB',
  'VIC',
  'VJC',
  'VNM',
  'VPB',
  'VRE',
] as const;

// This checked-in snapshot contains only the synthetic Analyzer examples.
const sampleRows = new Map(
  (fixtures as readonly SectorRow[]).map((row) => [row.symbol, row])
);

export const pilotSectorRows: readonly SectorRow[] = pilotMembers.map(
  (symbol) =>
    sampleRows.get(symbol) ?? {
      id: `${symbol.toLowerCase()}-no-fixture`,
      symbol,
      cutoff: null,
      side: null,
      state: 'NO_FIXTURE',
      reason: 'Chưa có dữ liệu mô phỏng cho mã này.',
      distanceAtr: null,
      low: null,
      high: null,
      priceUnit: null,
      bars: [],
    }
);
