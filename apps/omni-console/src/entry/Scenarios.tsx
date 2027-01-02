import { useState } from 'react';

const labels = [
  'Bear value',
  'Base value',
  'Bull value',
  'Bear probability (%)',
  'Base probability (%)',
  'Bull probability (%)',
  'Minimum discount (%)',
  'Maximum discount (%)',
];

function evaluate(inputs: string[]) {
  if (inputs.some((value) => !value.trim() || !Number.isFinite(Number(value))))
    return 'Enter all values to calculate.';
  const [low, mid, high, a, b, c, min, max] = inputs.map(Number);
  if (
    ![low, mid, high].every(Number.isSafeInteger) ||
    low <= 0 ||
    low > mid ||
    mid > high
  )
    return 'Use positive whole VND in bear, base, bull order.';
  if (
    Math.min(a, b, c) < 0 ||
    Math.max(a, b, c) > 100 ||
    Math.abs(a + b + c - 100) > 1e-8
  )
    return 'Probabilities must be nonnegative and total 100%.';
  if (min < 0 || max >= 100 || min > max)
    return 'Use ordered discounts from 0 to below 100%.';
  const fair = (low * a + mid * b + high * c) / 100;
  const lower = Math.round((fair * (100 - max)) / 100);
  const upper = Math.round((fair * (100 - min)) / 100);
  if (lower < 1) return 'Discounted value is below one VND.';
  return (
    'Expected value ' +
    Math.round(fair) +
    ' VND/share. Review zone ' +
    lower +
    '–' +
    upper +
    ' VND/share.'
  );
}

export function Scenarios({ symbol }: { symbol: string }) {
  const [values, setValues] = useState(() => labels.map(() => ''));
  return (
    <details>
      <summary>{symbol} · Scenario valuation</summary>
      <p>
        Enter three estimates in raw VND per share for the same horizon and
        share count. Use dated assumptions available at the close. Weights are
        subjective. This temporary calculation leaves saved zones and exports
        unchanged.
      </p>
      <div className="entry-fields">
        {labels.map((label, i) => (
          <label key={label}>
            {label}
            <input
              type="number"
              min={i < 3 ? 1 : 0}
              step={i < 3 ? 1 : 'any'}
              value={values[i]}
              onChange={(e) => {
                const next = values.slice();
                next[i] = e.target.value;
                setValues(next);
              }}
            />
          </label>
        ))}
      </div>
      <p aria-live="polite">{evaluate(values)}</p>
    </details>
  );
}
