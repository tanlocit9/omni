import { expect, it } from 'vitest';
import { review, savedWatches, watchForSession } from './review';
const day = '2026-01-05';
it('includes both boundaries and exports only closes', () => {
  const result = review(
    ['aaa 10 12 10', 'BBB 10 12 12', 'CCC 10 12 9', 'DDD 10 12 13']
      .map((x) => x + ' ' + day)
      .join('\n'),
    day,
    day
  );
  expect(result.rows.map((r) => r.state)).toEqual([
    'In range',
    'In range',
    'Below range',
    'Above range',
  ]);
  expect(result.snapshot).toEqual({
    format: 'omni-close-v1',
    session: day,
    currency: 'VND',
    unit: 'per-share',
    adjusted: false,
    source: 'manual',
    prices: { AAA: 10, BBB: 12, CCC: 9, DDD: 13 },
  });
});
it('rejects ambiguous or invalid batches', () => {
  for (const row of [
    '',
    'AAA 2 1 1',
    'AAA 1 2 0',
    'AAA 1 2 1.2',
    'AAA 1 2 2 ' + day + '\naaa 1 2 1',
  ])
    expect(() => review(row + ' ' + day, day, day)).toThrow();
  expect(() => review('AAA 1 2 1 2025-01-01', day, day)).toThrow();
  expect(() => review('AAA 1 2 1 ' + day, day, '2025-01-01')).toThrow();
});

it('rejects missing CSV values, weekends and invalid dates', () => {
  for (const d of ['2026-01-10', '2026-01-11', '2026-02-30'])
    expect(() => review('ABC,10,11,10,' + d, d, d)).toThrow();
  for (const line of ['ABC,10,11,,10,', 'ABC 10,11,,10,', 'ABC,10,11, ,'])
    expect(() => review(line + day, day, day)).toThrow();
});
it('preserves units, flags suspicious quotes and reuses zones without yesterday’s price', () => {
  const input = 'TNG, 19000,21000,20,' + day;
  const r = review(input, day, day);
  expect(r.rows[0].suspicious).toBe(true);
  expect(r.snapshot.prices.TNG).toBe(20);
  expect(savedWatches(JSON.stringify([{ session: day, input }]), day)).toEqual([
    { session: day, input },
  ]);
  expect(watchForSession(input, day, '2026-01-06', day)).toBe(
    'TNG,19000,21000,,2026-01-06'
  );
  expect(() => savedWatches('null', day)).toThrow();
});

it('keeps pinned versions on restore but not when reusing zones', () => {
  const input = 'TNG,19000,21000,20000,' + day;
  const evidence = {
    dataVersions: { TNG: 'v1' },
    sourceUnit: 'thousand-VND',
    fetchedAt: day + 'T09:00:00Z',
  };
  const [saved] = savedWatches(
    JSON.stringify([{ session: day, input, evidence }]),
    day
  );
  expect(review(saved.input, day, day, saved.evidence).snapshot).toMatchObject({
    source: 'omni-query',
    ...evidence,
  });
  expect(review(input, day, day).snapshot).not.toHaveProperty('dataVersions');
  expect(() =>
    savedWatches(
      JSON.stringify([
        { session: day, input, evidence: { ...evidence, dataVersions: {} } },
      ]),
      day
    )
  ).toThrow();
});
