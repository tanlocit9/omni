import { render, screen } from '@testing-library/react';
import {
  DateDay,
  Field,
  Int64,
  Struct,
  Table,
  tableToIPC,
  vectorFromArray,
} from 'apache-arrow';
import { afterEach, expect, it, vi } from 'vitest';

import { getArrowResult } from '../api';
import { ResultTable } from './ResultTable';

afterEach(() => vi.unstubAllGlobals());

it('renders Arrow dates and preserves nested 64-bit numbers', async () => {
  const quantity = 9223372036854775807n;
  const table = new Table({
    position: vectorFromArray(
      [{ quantity }, null],
      new Struct([new Field('quantity', new Int64())])
    ),
    tradeDate: vectorFromArray(
      [new Date('2026-12-04T00:00:00Z'), null],
      new DateDay()
    ),
    quantity: vectorFromArray([quantity, null], new Int64()),
  });
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(Uint8Array.from(tableToIPC(table)).buffer))
  );

  const result = await getArrowResult('fixture', {
    queryId: 'fixture',
    state: 'SUCCEEDED',
    createdAt: '2026-12-04T00:00:00Z',
    startedAt: null,
    completedAt: null,
    durationMs: null,
    rowCount: 2,
    truncated: false,
    dataVersions: {},
    error: null,
  });

  render(<ResultTable result={result} />);
  expect(
    screen.getByText('{"quantity":"9223372036854775807"}')
  ).toBeInTheDocument();
  expect(screen.getByText('9223372036854775807')).toBeInTheDocument();
  expect(screen.getByText('2026-12-04')).toBeInTheDocument();
  expect(screen.getAllByText('—')).toHaveLength(3);
});
