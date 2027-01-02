import { Scenarios } from './Scenarios';
import { useState } from 'react';

const metrics = {
  asOf: 'Report date',
  source: 'Source / filing',
  eps: 'Trailing EPS (VND)',
  bvps: 'Book value / share (VND)',
  roe: 'ROE (%)',
  cash: 'Operating cash flow (VND)',
  debt: 'Borrowings (VND)',
  funds: 'Fund holdings / reporting date',
  dividend: 'Ex-dividend date',
  report: 'Next results date',
  event: 'Corporate events',
  thesis: 'Investment thesis',
  risk: 'What would change the thesis?',
};
type Notes = Partial<Record<keyof typeof metrics, string>>;
const dates = ['asOf', 'dividend', 'report'];
const numbers = ['eps', 'bvps', 'roe', 'cash', 'debt'];

function load(key: string): Notes {
  const fields = JSON.parse(localStorage.getItem(key) ?? '{}');
  return Object.fromEntries(
    Object.keys(metrics)
      .filter((k) => typeof fields?.[k] === 'string')
      .map((k) => [k, fields[k]])
  );
}
export function Research({
  symbol,
  price,
  session,
}: {
  symbol: string;
  price: number;
  session: string;
}) {
  const key = 'omni.entry.notes.' + symbol;
  const [saved, save] = useState<Notes | null>(() => {
    try {
      return load(key);
    } catch {
      return null;
    }
  });
  const [draft, edit] = useState<Notes>(saved ?? {});
  const [message, notify] = useState('');
  const changed =
    saved?.thesis &&
    (saved.thesis !== draft.thesis || saved.risk !== draft.risk);
  const supported = draft.asOf && draft.asOf <= session && draft.source?.trim();
  const ratio = (value?: string) =>
    supported && Number(value) > 0
      ? (price / Number(value)).toFixed(2) + '×'
      : '—';
  return (
    <details className="entry-notes">
      <summary>
        {symbol} · P/E {ratio(draft.eps)} · P/B {ratio(draft.bvps)}{' '}
        {draft.risk && ' · Review risk'}{' '}
      </summary>
      <p>
        Optional notes in this browser only. Use the publication date and source
        available at the close. Ratios require positive per-share amounts.
        Upcoming events are reminders only.
      </p>
      {saved === null ? (
        <p role="alert">Unable to read saved notes.</p>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (
              changed &&
              !window.confirm(
                'Replace the saved thesis or risk for ' + symbol + '?'
              )
            )
              return;
            try {
              localStorage.setItem(key, JSON.stringify(draft));
              save(draft);
              notify('Saved locally.');
            } catch {
              notify('Unable to save notes.');
            }
          }}
        >
          <div className="entry-fields">
            {Object.entries(metrics).map(([id, label]) => {
              const name = id as keyof typeof metrics;
              return (
                <label key={id}>
                  {label}
                  <input
                    type={
                      dates.includes(id)
                        ? 'date'
                        : numbers.includes(id)
                        ? 'number'
                        : 'text'
                    }
                    step="any"
                    max={id === 'asOf' ? session : undefined}
                    min={id === 'debt' ? 0 : undefined}
                    value={draft[name] ?? ''}
                    onChange={(e) => {
                      edit({ ...draft, [id]: e.target.value });
                      notify('');
                    }}
                  />
                </label>
              );
            })}
          </div>
          {changed && (
            <p role="alert">
              Thesis changed. Review the original assumptions before saving.
            </p>
          )}
          <button type="submit">Save research</button>
          <span role="status">{message}</span>
        </form>
      )}
      <Scenarios key={session} symbol={symbol} />
    </details>
  );
}
