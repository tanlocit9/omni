export function review(input: string, session: string, today: string) {
  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(session) ||
    !Number.isFinite(Date.parse(session)) ||
    new Date(session).toISOString().slice(0, 10) !== session ||
    session > today
  )
    throw Error('Choose a valid session through today.');
  const seen = new Set<string>();
  const rows = input
    .trim()
    .split(/\r?\n/)
    .map((line, index) => {
      const [raw, low, high, close, date, ...extra] = line
        .trim()
        .split(/[\s,]+/);
      const symbol = raw.toUpperCase();
      const numbers = [low, high, close].map(Number);
      if (
        !/^[A-Z][A-Z0-9]{2,9}$/.test(symbol) ||
        seen.has(symbol) ||
        date !== session ||
        extra.length ||
        ![low, high, close].every((v) => /^\d+$/.test(v)) ||
        numbers.some((v) => !Number.isSafeInteger(v) || v <= 0) ||
        numbers[0] > numbers[1]
      )
        throw Error(
          'Check row ' +
            (index + 1) +
            ' for symbol, duplicate, bounds, close or session.',
        );
      seen.add(symbol);
      const [floor, ceiling, price] = numbers;
      return {
        symbol,
        floor,
        ceiling,
        price,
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
      prices: Object.fromEntries(rows.map((r) => [r.symbol, r.price])),
    },
  };
}
