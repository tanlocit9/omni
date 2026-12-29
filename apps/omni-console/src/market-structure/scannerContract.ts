export type SectorScannerState =
  | 'READY'
  | 'VALID_EMPTY'
  | 'STALE'
  | 'MISSING_EOD'
  | 'PENDING'
  | 'NON_TRADING';

export type SectorObservationState =
  | 'APPROACHING'
  | 'TOUCHED_THIS_SESSION'
  | 'NEAR_ZONE'
  | 'BREAK';

export type SectorPin = {
  instrumentId: string;
  listingId: string;
  businessDate: string;
  asOfAt: string;
  analysisDataVersion: string;
  eodDataVersion: string;
};

export type SectorObservation = {
  state: SectorObservationState;
  side: 'SUPPORT' | 'RESISTANCE';
  low: number;
  high: number;
  distanceAtr: number | null;
  reason: string;
  episode?: {
    startedOn: string | null;
    observedSessions: number;
  };
};

export type SectorScannerRow = {
  symbol: string;
  state: SectorScannerState;
  pin: SectorPin | null;
  observation: SectorObservation | null;
};

export type SectorScannerResponse = {
  groupId: string;
  membershipVersion: string;
  businessDate: string;
  rows: readonly SectorScannerRow[];
};

export type SectorChartBar = {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
};

export type SectorChartResponse = {
  pin: SectorPin;
  priceUnit: string;
  bars: readonly SectorChartBar[];
};

const scannerStates = [
  'READY',
  'VALID_EMPTY',
  'STALE',
  'MISSING_EOD',
  'PENDING',
  'NON_TRADING',
] as const;
const observationStates = [
  'APPROACHING',
  'TOUCHED_THIS_SESSION',
  'NEAR_ZONE',
  'BREAK',
] as const;
const sides = ['SUPPORT', 'RESISTANCE'] as const;
const datePattern = /^\d{4}-\d{2}-\d{2}$/;
const timestampPattern =
  /^\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,3})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$/;
const dataVersion = /^sha256:[a-f0-9]{64}$/;
const symbolPattern = /^[A-Z0-9][A-Z0-9._-]{0,19}$/;
const vietnamDate = new Intl.DateTimeFormat('en', {
  timeZone: 'Asia/Ho_Chi_Minh',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

function fail(field: string): never {
  throw new TypeError('Invalid market structure contract field ' + field);
}

function object(value: unknown, field: string): Record<string, unknown> {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    return fail(field);
  }
  return value as Record<string, unknown>;
}

function array(value: unknown, field: string): unknown[] {
  if (!Array.isArray(value)) return fail(field);
  return value as unknown[];
}

function text(value: unknown, field: string): string {
  if (typeof value !== 'string' || !value.trim()) return fail(field);
  return value;
}

function choice<T extends string>(
  value: unknown,
  options: readonly T[],
  field: string
): T {
  for (const option of options) {
    if (value === option) return option;
  }
  return fail(field);
}

function date(value: unknown, field: string): string {
  const day = text(value, field);
  if (!datePattern.test(day) || day.startsWith('0000-')) return fail(field);
  const parsed = new Date(day);
  if (
    Number.isNaN(parsed.getTime()) ||
    parsed.toISOString().slice(0, 10) !== day
  ) {
    return fail(field);
  }
  return day;
}

function version(value: unknown, field: string): string {
  const hash = text(value, field);
  if (hash.length !== 71 || !dataVersion.test(hash)) return fail(field);
  return hash;
}

function nonnegative(value: unknown, field: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) {
    return fail(field);
  }
  return value;
}

function positive(value: unknown, field: string): number {
  const price = nonnegative(value, field);
  if (price === 0) return fail(field);
  return price;
}

function parsePin(value: unknown): SectorPin {
  const record = object(value, 'pin');
  const businessDate = date(record.businessDate, 'pin.businessDate');
  const asOfAt = text(record.asOfAt, 'pin.asOfAt');
  if (timestampPattern.exec(asOfAt)?.[0] !== asOfAt) return fail('pin.asOfAt');
  date(asOfAt.slice(0, 10), 'pin.asOfAt');
  const timestamp = Date.parse(asOfAt);
  if (!Number.isFinite(timestamp)) return fail('pin.asOfAt');
  const parts = new Map(
    vietnamDate.formatToParts(timestamp).map(({ type, value }) => [type, value])
  );
  const localDate = [
    parts.get('year')?.padStart(4, '0'),
    parts.get('month'),
    parts.get('day'),
  ].join('-');
  if (localDate !== businessDate) return fail('pin.asOfAt');

  return {
    instrumentId: text(record.instrumentId, 'pin.instrumentId'),
    listingId: text(record.listingId, 'pin.listingId'),
    businessDate,
    asOfAt,
    analysisDataVersion: version(
      record.analysisDataVersion,
      'pin.analysisDataVersion'
    ),
    eodDataVersion: version(record.eodDataVersion, 'pin.eodDataVersion'),
  };
}

function parseObservation(value: unknown): SectorObservation {
  const record = object(value, 'observation');
  const state = choice(record.state, observationStates, 'observation.state');
  const low = nonnegative(record.low, 'observation.low');
  const high = positive(record.high, 'observation.high');
  if (low >= high) return fail('observation.range');
  let episode: SectorObservation['episode'];
  if (record.episode !== undefined && record.episode !== null) {
    const raw = object(record.episode, 'observation.episode');
    const count = positive(raw.observedSessions, 'episode.observedSessions');
    if (!Number.isSafeInteger(count)) return fail('episode.observedSessions');
    episode = {
      startedOn:
        raw.startedOn === null
          ? null
          : date(raw.startedOn, 'episode.startedOn'),
      observedSessions: count,
    };
  }
  return {
    state,
    side: choice(record.side, sides, 'observation.side'),
    low,
    high,
    distanceAtr:
      state === 'BREAK' && record.distanceAtr === null
        ? null
        : nonnegative(record.distanceAtr, 'observation.distanceAtr'),
    reason: text(record.reason, 'observation.reason'),
    ...(episode ? { episode } : {}),
  };
}

function parseRow(value: unknown, businessDate: string): SectorScannerRow {
  const record = object(value, 'rows');
  const state = choice(record.state, scannerStates, 'row.state');
  const pin = record.pin === null ? null : parsePin(record.pin);
  const observation =
    record.observation === null ? null : parseObservation(record.observation);
  const started = observation?.episode?.startedOn;
  if (started && (!pin || started > pin.businessDate)) {
    return fail('episode.startedOn');
  }
  if (state === 'READY' || state === 'VALID_EMPTY') {
    if (
      pin?.businessDate !== businessDate ||
      Boolean(observation) !== (state === 'READY')
    ) {
      return fail('row.state evidence');
    }
  } else if (state === 'STALE') {
    if (pin === null || pin.businessDate >= businessDate)
      return fail('row.stale pin');
  } else if (pin !== null || observation !== null) {
    return fail('row.unavailable evidence');
  }
  const symbol = text(record.symbol, 'row.symbol');
  if (symbolPattern.exec(symbol)?.[0] !== symbol) return fail('row.symbol');
  return { symbol, state, pin, observation };
}

export function parseSectorScanner(value: unknown): SectorScannerResponse {
  const record = object(value, 'scanner');
  const businessDate = date(record.businessDate, 'businessDate');
  const rows = array(record.rows, 'rows').map((row) =>
    parseRow(row, businessDate)
  );
  if (new Set(rows.map((row) => row.symbol)).size !== rows.length) {
    return fail('rows.symbol uniqueness');
  }
  return {
    groupId: text(record.groupId, 'groupId'),
    membershipVersion: text(record.membershipVersion, 'membershipVersion'),
    businessDate,
    rows,
  };
}

function parseBar(value: unknown): SectorChartBar {
  const record = object(value, 'bar');
  const open = positive(record.open, 'bar.open');
  const high = positive(record.high, 'bar.high');
  const low = positive(record.low, 'bar.low');
  const close = positive(record.close, 'bar.close');
  if (low > Math.min(open, close) || high < Math.max(open, close)) {
    return fail('bar.OHLC');
  }
  return { date: date(record.date, 'bar.date'), open, high, low, close };
}

export function parseSectorChart(
  value: unknown,
  expectedPin: SectorPin
): SectorChartResponse {
  const record = object(value, 'chart');
  const pin = parsePin(record.pin);
  if (
    pin.instrumentId !== expectedPin.instrumentId ||
    pin.listingId !== expectedPin.listingId ||
    pin.businessDate !== expectedPin.businessDate ||
    timestampPattern.exec(expectedPin.asOfAt)?.[0] !== expectedPin.asOfAt ||
    Date.parse(pin.asOfAt) !== Date.parse(expectedPin.asOfAt) ||
    pin.analysisDataVersion !== expectedPin.analysisDataVersion ||
    pin.eodDataVersion !== expectedPin.eodDataVersion
  ) {
    return fail('chart.pin mismatch');
  }
  const bars = array(record.bars, 'bars').map(parseBar);
  if (
    bars.at(-1)?.date !== pin.businessDate ||
    bars.some((bar, index) => index > 0 && bar.date <= bars[index - 1].date)
  ) {
    return fail('bars.order and cutoff');
  }
  return { pin, priceUnit: text(record.priceUnit, 'priceUnit'), bars };
}
