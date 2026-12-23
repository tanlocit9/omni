import { describe, expect, it } from 'vitest';
import fixtureText from '../../../../libs/contracts/fixtures/market-structure-scanner-v1.json?raw';
import {
  parseSectorChart,
  parseSectorScanner,
  type SectorChartResponse,
  type SectorPin,
  type SectorScannerResponse,
} from './scannerContract';

const fixture = JSON.parse(fixtureText) as {
  scanner: SectorScannerResponse;
  charts: SectorChartResponse[];
};
const scanner = fixture.scanner;
const [ready, validEmpty, stale, missing] = scanner.rows;
const [chart] = fixture.charts;

describe('market structure scanner consumer contract', () => {
  it('parses the shared scanner and each matching pinned chart', () => {
    const parsed = parseSectorScanner(scanner);
    expect(parsed).toEqual(scanner);
    expect(parsed.rows).toHaveLength(20);
    expect(new Set(parsed.rows.map((row) => row.state))).toEqual(
      new Set([
        'READY',
        'VALID_EMPTY',
        'STALE',
        'MISSING_EOD',
        'PENDING',
        'NON_TRADING',
      ])
    );
    expect(
      parsed.rows.find((row) => row.observation?.state === 'BREAK')?.observation
        ?.distanceAtr
    ).toBeNull();
    for (const item of fixture.charts) {
      const pin = parsed.rows.find(
        (row) => row.pin?.instrumentId === item.pin.instrumentId
      )?.pin;
      expect(pin).toBeDefined();
      if (pin) expect(parseSectorChart(item, pin)).toEqual(item);
    }
  });

  it('requires each scanner state to carry the appropriate dated evidence', () => {
    for (const row of [
      { ...ready, observation: null },
      { ...validEmpty, observation: ready.observation },
      { ...stale, pin: ready.pin },
      { ...stale, pin: null },
      { ...missing, pin: ready.pin },
      { ...missing, observation: ready.observation },
    ]) {
      expect(() => parseSectorScanner({ ...scanner, rows: [row] })).toThrow();
    }
    expect(() =>
      parseSectorScanner({ ...scanner, rows: [ready, ready] })
    ).toThrow(/uniqueness/);
    for (const symbol of ['acb', 'ACB\n', 'A'.repeat(21)]) {
      expect(() =>
        parseSectorScanner({ ...scanner, rows: [{ ...ready, symbol }] })
      ).toThrow(/row.symbol/);
    }
  });

  it('validates qualified fingerprints and uses Vietnam dates for cutoff clocks', () => {
    const pin = chart.pin;
    const parseReady = (next: SectorPin) =>
      parseSectorScanner({ ...scanner, rows: [{ ...ready, pin: next }] });
    const next = { ...pin, asOfAt: '2031-01-06T23:30:00Z' };
    expect(parseReady(next).rows[0].pin).toEqual(next);
    expect(() =>
      parseReady({ ...pin, asOfAt: '2031-01-07T19:00:00Z' })
    ).toThrow(/asOfAt/);
    expect(() => parseReady({ ...pin, asOfAt: '2031-01-07T18:00:00' })).toThrow(
      /asOfAt/
    );
    expect(() =>
      parseReady({ ...pin, asOfAt: '2031-01-07T18:00:00.1234+07:00' })
    ).toThrow(/asOfAt/);
    expect(() =>
      parseReady({ ...pin, eodDataVersion: pin.eodDataVersion.slice(7) })
    ).toThrow(/eodDataVersion/);
    expect(() =>
      parseReady({ ...pin, eodDataVersion: pin.eodDataVersion + '\n' })
    ).toThrow(/eodDataVersion/);
    expect(() =>
      parseReady({ ...pin, analysisDataVersion: 'sha256:' + 'A'.repeat(64) })
    ).toThrow(/analysisDataVersion/);
    expect(() =>
      parseSectorScanner({ ...scanner, businessDate: '2031-02-29' })
    ).toThrow(/businessDate/);
  });

  it('matches an equivalent pinned timestamp using a different explicit offset', () => {
    expect(
      parseSectorChart(chart, {
        ...chart.pin,
        asOfAt: '2031-01-07T11:00:00.000Z',
      })
    ).toEqual(chart);
  });

  it.each([
    { instrumentId: 'another-instrument' },
    { listingId: 'another-listing' },
    { businessDate: '2031-01-08' },
    { asOfAt: '2031-01-07T18:30:00+07:00' },
    { analysisDataVersion: 'sha256:' + 'a'.repeat(64) },
    { eodDataVersion: 'sha256:' + 'b'.repeat(64) },
  ])('rejects a chart when an expected pin field differs %j', (change) => {
    expect(() => parseSectorChart(chart, { ...chart.pin, ...change })).toThrow(
      /pin mismatch/
    );
  });

  it('rejects invalid, duplicate and future candles or a missing exact cutoff', () => {
    const [first, last] = chart.bars;
    for (const bars of [
      [],
      [first],
      [first, first, last],
      [last, first],
      [...chart.bars, { ...last, date: '2031-01-08' }],
      [first, { ...last, high: last.low - 1 }],
    ]) {
      expect(() => parseSectorChart({ ...chart, bars }, chart.pin)).toThrow(
        /bars|bar.OHLC/
      );
    }
  });
});
