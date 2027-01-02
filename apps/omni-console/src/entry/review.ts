export type Evidence = {
  dataVersions: Record<string, string>;
  sourceUnit: string;
  fetchedAt: string;
};

export function sessionDate(session: string, today: string) {
  const date = new Date(session);
  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(session) ||
    !Number.isFinite(date.getTime()) ||
    date.toISOString().slice(0, 10) !== session ||
    session > today ||
    [0, 6].includes(date.getUTCDay())
  )
    throw Error(
      'Choose a weekday through today. Check exchange holidays separately.'
    );
  return session;
}

export function review(
  input: string,
  session: string,
  today: string,
  evidence?: Evidence
) {
  sessionDate(session, today);
  const seen = new Set<string>();
  const rows = input
    .trim()
    .split(/\r?\n/)
    .map((line, index) => {
      const cells = line.includes(',')
        ? line.split(',').map((x) => x.trim())
        : line.trim().split(/\s+/);
      const [raw, low, high, close, date] = cells;
      const symbol = raw.toUpperCase();
      const [floor, ceiling, price] = [low, high, close].map(Number);
      if (
        cells.length !== 5 ||
        !/^[A-Z][A-Z0-9]{2,9}$/.test(symbol) ||
        seen.has(symbol) ||
        date !== session ||
        ![low, high, close].every((v) => /^\d+$/.test(v)) ||
        ![floor, ceiling, price].every(
          (v) => Number.isSafeInteger(v) && v > 0
        ) ||
        floor > ceiling
      )
        throw Error(
          'Check row ' +
            (index + 1) +
            ' for five fields, symbol, duplicate, bounds, close or session.'
        );
      seen.add(symbol);
      const edge = Math.min(ceiling, Math.max(floor, price));
      return {
        symbol,
        floor,
        ceiling,
        price,
        gap: (price / edge - 1) * 100,
        suspicious:
          Math.min(price, floor) < 1000 ||
          price < floor / 5 ||
          price > ceiling * 5,
        state:
          price < floor
            ? 'Below range'
            : price > ceiling
            ? 'Above range'
            : 'In range',
      };
    });
  return {
    rows,
    snapshot: {
      format: 'omni-close-v1',
      session,
      currency: 'VND',
      unit: 'per-share',
      adjusted: false,
      source: evidence ? 'omni-query' : 'manual',
      ...evidence,
      prices: Object.fromEntries(rows.map((r) => [r.symbol, r.price])),
    },
  };
}

export type Watch = { session: string; input: string; evidence?: Evidence };
export function savedWatches(raw: string | null, today: string): Watch[] {
  const entries: unknown = JSON.parse(raw ?? '[]');
  if (!Array.isArray(entries)) throw Error('Invalid watchlist history.');
  return entries.slice(0, 30).map(({ session, input, evidence }) => {
    const { rows } = review(input, session, today);
    if (evidence) {
      const { dataVersions, sourceUnit, fetchedAt } = evidence;
      if (
        !['VND', 'thousand-VND'].includes(sourceUnit) ||
        typeof fetchedAt !== 'string' ||
        !Number.isFinite(Date.parse(fetchedAt)) ||
        new Date(fetchedAt).toISOString() !==
          (fetchedAt.includes('.')
            ? fetchedAt
            : fetchedAt.replace('Z', '.000Z')) ||
        !dataVersions ||
        Object.keys(dataVersions).length !== rows.length ||
        rows.some(
          ({ symbol }) =>
            typeof dataVersions[symbol] !== 'string' || !dataVersions[symbol]
        )
      )
        throw Error('Invalid price evidence.');
      return {
        session,
        input,
        evidence: { dataVersions, sourceUnit, fetchedAt },
      };
    }
    return { session, input };
  });
}

export function watchForSession(
  input: string,
  day: string,
  requested: string,
  today: string
) {
  return review(input, day, today)
    .rows.map(({ symbol, floor, ceiling }) =>
      [symbol, floor, ceiling, '', requested].join(',')
    )
    .join('\n');
}

// Preserve the original bytes for export even when the top-level JSON is broken.
export function recoverWatches(raw: string | null, today: string) {
  const watches: Watch[] = [];
  let rejected = 0;
  try {
    const entries: unknown = JSON.parse(raw ?? '[]');
    if (!Array.isArray(entries)) throw Error('Invalid watchlist history.');
    for (const entry of entries) {
      try {
        const [watch] = savedWatches(JSON.stringify([entry]), today);
        if (
          watches.length >= 30 ||
          watches.some((w) => w.session === watch.session)
        )
          rejected++;
        else watches.push(watch);
      } catch {
        rejected++;
      }
    }
  } catch {
    rejected++;
  }
  return { watches, rejected, original: rejected ? raw : null };
}
