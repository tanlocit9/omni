import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { EntryReview } from './EntryReview';
import { recoverWatches } from './review';

const key = 'omni.entry.watches.v1';
const session = '2025-01-06';
const input = 'TNG,19000,21000,20000,' + session;
afterEach(() => localStorage.clear());

it('keeps working sessions and preserves the damaged original on write', () => {
  const raw = JSON.stringify([
    null,
    { session, input },
    { session, input: 'bad' },
  ]);
  localStorage.setItem(key, raw);
  render(<EntryReview />);
  expect(screen.getByText(/Skipped invalid/)).toBeInTheDocument();
  fireEvent.click(screen.getByText('Restore'));
  expect(screen.getByDisplayValue(input)).toBeInTheDocument();
  fireEvent.click(screen.getByText('Remove'));
  expect(localStorage.getItem(key + '.backup')).toBe(raw);
  expect(localStorage.getItem(key)).toBe('[]');
  fireEvent.click(screen.getByText('Review watchlist'));
  fireEvent.click(screen.getByText('Save watchlist'));
  expect(JSON.parse(localStorage.getItem(key) || '[]')).toEqual([
    { session, input },
  ]);
});

it('allows recovery when the JSON itself is corrupt and preserves concurrent edits', () => {
  expect(recoverWatches('{', session)).toEqual({
    original: '{',
    watches: [],
    rejected: 1,
  });
  localStorage.setItem(key, JSON.stringify([{ session, input }]));
  render(<EntryReview />);
  localStorage.setItem(key, '[]');
  fireEvent.click(screen.getByText('Remove'));
  expect(screen.getByRole('alert')).toHaveTextContent('another tab');
  expect(localStorage.getItem(key)).toBe('[]');
});
