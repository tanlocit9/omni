import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import { Scenarios } from './Scenarios';

it('weights estimates, validates assumptions and clears stale results', () => {
  render(<Scenarios symbol="AAA" />);
  const fields = screen.getAllByRole('spinbutton', { hidden: true });
  const change = (value: string, i: number) =>
    fireEvent.change(fields[i], { target: { value } });
  ['100', '150', '200', '20', '50', '30', '10', '20'].forEach(change);
  expect(screen.getByText(/Expected value 155 .*124–140/)).toBeTruthy();
  change('29', 5);
  expect(screen.getByText(/total 100%/)).toBeTruthy();
  expect(screen.queryByText(/Expected value/)).toBeNull();
  change('30', 5);
  change('25', 6);
  expect(screen.getByText(/ordered discounts/)).toBeTruthy();
  change('10', 6);
  change('160', 0);
  expect(screen.getByText(/positive whole/)).toBeTruthy();
  change('', 0);
  expect(screen.getByText(/Enter all values/)).toBeTruthy();
});
