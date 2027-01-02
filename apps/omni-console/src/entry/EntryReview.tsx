import { useState, useEffect, useRef } from 'react';
import {
  review,
  recoverWatches,
  watchForSession,
  type Evidence,
  type Watch,
} from './review';
import { Research } from './Research';
import { fillCloses } from './prices';
const historyKey = 'omni.entry.watches.v1';
import './entry.css';

export function EntryReview() {
  const today = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Ho_Chi_Minh',
  }).format(new Date());
  const [session, setSession] = useState(today);
  const [input, setInput] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState<ReturnType<typeof review>>();
  const [history] = useState(() => {
    try {
      const raw = localStorage.getItem(historyKey);
      const result = recoverWatches(raw, today);
      return {
        ...result,
        raw,
        backup: result.original ?? localStorage.getItem(historyKey + '.backup'),
      };
    } catch {
      return null;
    }
  });
  const [watches, save] = useState<Watch[] | null>(history?.watches ?? null);
  const previous = useRef(history?.raw);
  const [unit, choose] = useState('');
  const [evidence, setEvidence] = useState<Evidence>();
  const versions = evidence?.dataVersions;
  const [confirmed, confirmUnit] = useState(false);
  const [busy, setBusy] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  function persist(next: Watch[]) {
    try {
      if (localStorage.getItem(historyKey) !== previous.current) {
        setError('History changed in another tab. Reload before saving.');
        return;
      }
      if (history?.original != null && previous.current === history.original)
        localStorage.setItem(historyKey + '.backup', history.original);
      const raw = JSON.stringify(next);
      localStorage.setItem(historyKey, raw);
      previous.current = raw;
      save(next);
      setError('');
    } catch {
      setError('Unable to save this watchlist locally.');
    }
  }
  function storeWatch() {
    if (!watches) return;
    if (
      watches.some((w) => w.session === session) &&
      !window.confirm('Replace this session in local history?')
    )
      return;
    persist(
      [
        { session, input, evidence },
        ...watches.filter((w) => w.session !== session),
      ].slice(0, 30)
    );
  }
  async function lookup() {
    if (!unit || busy) return;
    clear();
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    const timeout = window.setTimeout(() => controller.abort(), 60000);
    try {
      const fetched = await fillCloses(
        input,
        session,
        today,
        unit === '1' ? 1 : 1000,
        controller.signal
      );
      setInput(fetched.input);
      setEvidence(fetched.evidence);
      setResult(review(fetched.input, session, today, fetched.evidence));
    } catch {
      setError(
        'No verified batch returned. Check the EOD catalog, units, session and five input fields. Previous input retained.'
      );
    } finally {
      window.clearTimeout(timeout);
      setBusy(false);
    }
  }
  const flagged =
    result?.rows.filter((r) => r.suspicious).map((r) => r.symbol) ?? [];
  function clear() {
    setEvidence(undefined);
    confirmUnit(false);
    setResult(undefined);
    setError('');
  }
  return (
    <section className="entry-review">
      <h2>Entry Intelligence</h2>
      <p>
        End-of-day review · Unadjusted VND per share. Match the trading session
        and verify any corporate actions before comparing levels.
      </p>
      <fieldset disabled={busy}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            try {
              confirmUnit(false);
              setResult(review(input, session, today, evidence));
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
          <details>
            <summary>Optional · Fill closes from Omni</summary>
            <p>
              Choose the verified unit of the raw EOD feed. Leave close blank in
              CSV or replace the existing close. The query uses the selected day
              only.
            </p>
            <label>
              Unadjusted source unit
              <select
                value={unit}
                onChange={(e) => {
                  choose(e.target.value);
                  clear();
                }}
              >
                <option value="">Confirm source unit</option>
                <option value="1">VND / share</option>
                <option value="1000">Thousand VND / share</option>
              </select>
            </label>
            <button type="button" disabled={!unit} onClick={lookup}>
              Fetch session closes
            </button>
          </details>
          <button className="primary" type="submit">
            Review watchlist
          </button>
        </form>
        {history && history.backup != null && (
          <p role="status">
            {history.rejected
              ? 'Skipped invalid or duplicate entries: ' +
                history.rejected +
                '. '
              : ''}
            <a
              download="omni-watchlists-backup.json"
              href={
                'data:application/json;charset=utf-8,' +
                encodeURIComponent(history.backup)
              }
            >
              Download original watchlist history
            </a>
          </p>
        )}
        {watches === null ? (
          <p role="alert">
            Local watchlist unavailable. Check browser storage.
          </p>
        ) : (
          watches.length > 0 && (
            <details>
              <summary>Saved watchlists · {watches.length} / 30</summary>
              <p>
                Stored in this browser. Reuse zones for the selected day without
                copying old prices.
              </p>
              {watches.map((w) => (
                <div className="entry-actions" key={w.session}>
                  {w.session}
                  <button
                    type="button"
                    onClick={() => {
                      clear();
                      setSession(w.session);
                      setInput(w.input);
                      setEvidence(w.evidence);
                    }}
                  >
                    Restore
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      clear();
                      setInput(
                        watchForSession(w.input, w.session, session, today)
                      );
                    }}
                  >
                    Reuse zones
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      persist(watches.filter((other) => other !== w))
                    }
                  >
                    Remove
                  </button>
                </div>
              ))}
            </details>
          )
        )}
      </fieldset>
      {busy && <p role="status">Checking the EOD catalog…</p>}
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p role="status">
            {result.rows.filter((r) => r.state === 'In range').length} in range
            · {session} · {versions ? 'Omni Query' : 'Manual snapshot'}
          </p>
          <table>
            <thead>
              <tr>
                <th>Symbol</th>
                <th>Zone (VND)</th>
                <th>Close</th>
                <th>Gap to zone</th>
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
                  <td data-label="Gap to zone">{r.gap.toFixed(2)}%</td>
                  <td data-label="Status">
                    <strong data-active={r.state === 'In range'}>
                      {r.state}
                    </strong>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {versions && (
            <details>
              <summary>Source versions</summary>
              {Object.entries(versions).map(([code, version]) => (
                <p key={code}>
                  {code} · {version}
                </p>
              ))}
            </details>
          )}
          {flagged.length > 0 && (
            <label className="entry-warning">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => confirmUnit(e.target.checked)}
              />{' '}
              Check unusual price or zone for {flagged.join(', ')}. I verified
              raw VND per share.
            </label>
          )}
          <div className="entry-actions">
            <button type="button" disabled={!watches} onClick={storeWatch}>
              Save watchlist
            </button>
            {(!flagged.length || confirmed) && (
              <a
                download={'close-' + session + '.json'}
                href={
                  'data:application/json;charset=utf-8,' +
                  encodeURIComponent(JSON.stringify(result.snapshot))
                }
              >
                Download prices for Personal Hub (.json)
              </a>
            )}
          </div>
          <details>
            <summary>Research and events · optional</summary>
            {result.rows.map((r) => (
              <Research
                key={r.symbol}
                symbol={r.symbol}
                price={r.price}
                session={session}
              />
            ))}
          </details>
        </>
      )}
    </section>
  );
}
