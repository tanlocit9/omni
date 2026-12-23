import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { pilotSectorRows, type SectorRow } from './pilotSectorRows';
import { SectorScannerPage } from './SectorScannerPage';

vi.mock('./SectorChart', () => ({
  SectorChart: ({ row }: { row: SectorRow | null }) => (
    <div aria-label="Mã trên biểu đồ">{row?.symbol ?? '—'}</div>
  ),
}));

describe('SectorScannerPage', () => {
  it('shows the 20 pilot rows and preserves the selected chart under matching filters', () => {
    render(<SectorScannerPage />);
    expect(
      screen.getByRole('heading', { name: 'Cổ phiếu cơ sở CW · TCBS' })
    ).toBeInTheDocument();
    const results = screen.getByRole('list', { name: 'Kết quả quét' });
    expect(within(results).getAllByRole('button')).toHaveLength(20);
    const row = pilotSectorRows[1];
    const button = within(results).getByRole('button', {
      name: new RegExp(row.symbol),
    });
    fireEvent.click(button);
    expect(button).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByLabelText('Mã trên biểu đồ')).toHaveTextContent(
      row.symbol
    );

    fireEvent.change(screen.getByRole('combobox', { name: 'Trạng thái' }), {
      target: { value: row.state },
    });
    fireEvent.change(screen.getByRole('searchbox', { name: 'Mã cổ phiếu' }), {
      target: { value: row.symbol.toLowerCase() },
    });
    expect(within(results).getAllByRole('button')).toHaveLength(1);
    expect(button).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByLabelText('Mã trên biểu đồ')).toHaveTextContent(
      row.symbol
    );
  });

  it('clears the chart when the filters have no results', () => {
    render(<SectorScannerPage />);
    fireEvent.change(screen.getByRole('searchbox', { name: 'Mã cổ phiếu' }), {
      target: { value: 'symbol-not-in-pilot' },
    });
    expect(screen.queryByRole('list', { name: 'Kết quả quét' })).toBeNull();
    expect(screen.getByRole('status')).toHaveTextContent('0/20 mã');
    expect(screen.getByLabelText('Mã trên biểu đồ')).toHaveTextContent('—');
  });
});
