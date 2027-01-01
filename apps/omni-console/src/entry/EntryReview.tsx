import { useState } from 'react';
import { review } from './review';
import './entry.css';

export function EntryReview() {
  const today = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Ho_Chi_Minh',
  }).format(new Date());
  const [session, setSession] = useState(today);
  const [input, setInput] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState<ReturnType<typeof review>>();
  function clear() {
    setResult(undefined);
    setError('');
  }
  return (
    <section className="entry-review">
      <h2>Entry Intelligence</h2>
      <p>
        Manual EOD review · Unadjusted VND per share. Match the trading session
        and verify any corporate actions before comparing levels.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          try {
            setResult(review(input, session, today));
            setError('');
          } catch (err) {
            setResult(undefined);
            setError(String(err));
          }
        }}
      >
        <label>
          Trading session{' '}
          <input
            type="date"
            required
            max={today}
            value={session}
            onChange={(e) => {
              clear();
              setSession(e.target.value);
            }}
          />
        </label>
        <label>
          Symbol, zone low, zone high, close, session (one per line)
          <textarea
            required
            rows={5}
            value={input}
            placeholder={'ABC,10000,10500,10200,' + session}
            onChange={(e) => {
              clear();
              setInput(e.target.value);
            }}
          />
        </label>
        <button className="primary" type="submit">
          Review watchlist
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p role="status">
            {result.rows.filter((r) => r.state === 'In range').length} in range
            · {session} · Manual snapshot
          </p>
          <table>
            <thead>
              <tr>
                <th>Symbol</th>
                <th>Zone (VND)</th>
                <th>Close</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {result.rows.map((r) => (
                <tr key={r.symbol}>
                  <td data-label="Symbol">{r.symbol}</td>
                  <td data-label="Zone (VND)">
                    {r.floor.toLocaleString('en-US')} –{' '}
                    {r.ceiling.toLocaleString('en-US')}
                  </td>
                  <td data-label="Close">{r.price.toLocaleString('en-US')}</td>
                  <td data-label="Status">
                    <strong data-active={r.state === 'In range'}>
                      {r.state}
                    </strong>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <a
            download={'close-' + session + '.json'}
            href={
              'data:application/json;charset=utf-8,' +
              encodeURIComponent(JSON.stringify(result.snapshot))
            }
          >
            Download prices for Personal Hub (.json)
          </a>
        </>
      )}
    </section>
  );
}
