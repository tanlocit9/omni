import { expect, it } from 'vitest';
import { review } from './review';
const day = '2026-01-05';
it('includes both boundaries and exports only closes', () => {
  const result = review(
    ['aaa 10 12 10', 'BBB 10 12 12', 'CCC 10 12 9', 'DDD 10 12 13']
      .map((x) => x + ' ' + day)
      .join('\n'),
    day,
    day,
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
