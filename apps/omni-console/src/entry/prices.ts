import {
  getDatasetPartitionPage,
  submitQuery,
  cancelQuery,
  waitForQuery,
  getJsonResult,
  type DatasetManifest,
} from '../api';
import { review, sessionDate } from './review';

export function toVnd(raw: unknown, scale: 1 | 1000) {
  if (
    (typeof raw !== 'number' && typeof raw !== 'string') ||
    !/^\d+(\.\d+)?$/.test(String(raw))
  )
    throw Error('Invalid close.');
  const amount = Number(raw) * scale;
  if (
    !Number.isSafeInteger(Math.round(amount)) ||
    Math.round(amount) <= 0 ||
    Math.abs(amount - Math.round(amount)) > 1e-6
  )
    throw Error('Check the price unit.');
  return Math.round(amount);
}

// A batch is all-or-nothing. Do not fall back to a prior trading day.
export async function fillCloses(
  input: string,
  session: string,
  today: string,
  scale: 1 | 1000,
  signal: AbortSignal
) {
  sessionDate(session, today);
  const zones = input
    .trim()
    .split(/\r?\n/)
    .map((line) => {
      const fields = line.includes(',')
        ? line.split(',').map((x) => x.trim())
        : line.trim().split(/\s+/);
      if (fields.length !== 5 || fields[4] !== session)
        throw Error(
          'Use five fields for the selected session. Leave the CSV close empty to fetch it.'
        );
      return [fields[0], fields[1], fields[2], fields[1], session].join(',');
    });
  const { rows } = review(zones.join('\n'), session, today);
  if (rows.length > 30) throw Error('Fetch up to 30 symbols at a time.');
  const catalog = new Map<string, DatasetManifest>();
  let offset = 0;
  while (true) {
    const page = await getDatasetPartitionPage('eod', offset, signal);
    for (const item of page.items) {
      const code = String(item.partition.code).toUpperCase();
      if (!rows.some((r) => r.symbol === code)) continue;
      if (catalog.has(code)) throw Error('Ambiguous EOD exchange for ' + code);
      if (
        item.dataset !== 'eod' ||
        item.status !== 'READY' ||
        !item.dataVersion ||
        !['date', 'close'].every((k) => item.columns.some((c) => c.name === k))
      )
        throw Error('No verified date/close columns for ' + code);
      catalog.set(code, item);
    }
    offset += page.items.length;
    if (offset >= page.total) break;
    if (offset >= 10000)
      throw Error('EOD catalog too large for a safe lookup.');
  }
  const lines: string[] = [];
  const versions: Record<string, string> = {};
  for (const row of rows) {
    signal.throwIfAborted();
    const item = catalog.get(row.symbol);
    if (!item) throw Error('Missing READY EOD partition for ' + row.symbol);
    const id = await submitQuery(
      'SELECT "close" FROM "eod" WHERE CAST("date" AS DATE) = DATE \'' +
        session +
        "' LIMIT 2",
      [
        {
          dataset: 'eod',
          partition: item.partition,
          dataVersion: item.dataVersion,
        },
      ],
      2,
      signal
    );
    const cancel = () => {
      void cancelQuery(id).catch(() => undefined);
    };
    if (signal.aborted) {
      cancel();
      signal.throwIfAborted();
    }
    signal.addEventListener('abort', cancel, { once: true });
    try {
      const status = await waitForQuery(id, signal);
      if (status.state !== 'SUCCEEDED' || status.truncated)
        throw Error('EOD lookup failed for ' + row.symbol);
      const result = await getJsonResult(id, signal);
      if (
        result.truncated ||
        result.rows.length !== 1 ||
        result.dataVersions.eod !== item.dataVersion
      )
        throw Error('Missing, duplicate or unverified close for ' + row.symbol);
      const close = toVnd(result.rows[0].close, scale);
      lines.push(
        [row.symbol, row.floor, row.ceiling, close, session].join(',')
      );
      versions[row.symbol] = item.dataVersion;
    } finally {
      signal.removeEventListener('abort', cancel);
    }
  }
  signal.throwIfAborted();
  return {
    input: lines.join('\n'),
    evidence: {
      dataVersions: versions,
      sourceUnit: scale === 1 ? 'VND' : 'thousand-VND',
      fetchedAt: new Date().toISOString(),
    },
  };
}
