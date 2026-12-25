import { useEffect, useRef, useState } from 'react';

import { platformRequest } from '../api';

type ListingPage = {
  totals: Record<string, number>;
  sync: { latest: string | null; active: number };
  runs: {
    id: string;
    status: string;
    triggered_at: string;
    finished_at: string | null;
  }[];
  items: {
    revision: number;
    code: string;
    isin: string;
    name: string;
    origin?: string;
    exchange: string;
    label?: string;
    day: string;
    matches: number;
  }[];
};
const timestamp = (value: string | null) =>
  value
    ? new Date(value).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh' })
    : '—';

export function ListingSyncView() {
  const [busy, setBusy] = useState(false);
  const [requestId, setRequestId] = useState<string | null>(null);
  const [error, setError] = useState('');
  const pendingKey = useRef<string | null>(null);

  const [data, setData] = useState<ListingPage | null>(null);
  const [loadError, setLoadError] = useState('');
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [search, setSearch] = useState('');
  const [venue, setVenue] = useState('');
  const [mode, setMode] = useState('Directory');
  const [refresh, setRefresh] = useState(0);
  const transfers = mode === 'Transfers';
  const history = mode === 'Sync history';
  const total = data?.items[0]?.matches ?? 0;
  const active = !!data?.sync.active;

  useEffect(() => {
    const abort = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const params = new URLSearchParams({
      q: search,
      exchange: venue,
      page: String(page),
      transfers: String(transfers),
    });
    async function load() {
      try {
        const result = await platformRequest<ListingPage>(
          '/api/v1/jobs/listings?' + params,
          { signal: abort.signal }
        );
        if (abort.signal.aborted) return;
        if (
          !result?.sync ||
          !result.totals ||
          !Array.isArray(result.items) ||
          !Array.isArray(result.runs)
        )
          throw new Error('Listing data unavailable.');
        setData(result);
        setLoadError('');
        if (result.sync.active) timer = setTimeout(load, 5000);
      } catch (reason) {
        if (!abort.signal.aborted)
          setLoadError(
            reason instanceof Error ? reason.message : 'Listings unavailable.'
          );
      } finally {
        if (!abort.signal.aborted) setLoading(false);
      }
    }
    setLoading(true);
    setLoadError('');
    if (search) timer = setTimeout(load, 250);
    else void load();
    return () => {
      abort.abort();
      clearTimeout(timer);
    };
  }, [search, venue, page, transfers, refresh]);

  async function sync() {
    if (busy) return;
    setBusy(true);
    setError('');
    setRequestId(null);
    try {
      pendingKey.current ??= crypto.randomUUID();
      const result = await platformRequest<{ requestId: string }>(
        '/api/v1/jobs/listing-sync',
        { method: 'POST', headers: { 'Idempotency-Key': pendingKey.current } }
      );
      pendingKey.current = null;
      setRequestId(result.requestId);
      setRefresh((v) => v + 1);
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Could not queue the listing sync.'
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      aria-labelledby="listing-sync-heading"
      className="listing-management grid min-w-0 gap-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="eyebrow">VSDC · Securities</p>
          <h2
            id="listing-sync-heading"
            className="m-0 text-2xl font-semibold tracking-tight"
          >
            Listings Management
          </h2>
          <p className="mt-2 text-sm text-console-muted">
            Last successful sync (Vietnam) ·{' '}
            {timestamp(data?.sync.latest ?? null)}{' '}
            {active && ' · Sync in progress'}
          </p>
        </div>
        <div className="work-toolbar">
          <button
            type="button"
            disabled={loading || busy}
            onClick={() => setRefresh((v) => v + 1)}
          >
            Refresh
          </button>
          <button
            type="button"
            disabled={busy || active}
            onClick={() => void sync()}
            style={{ background: 'var(--accent)', color: 'var(--canvas)' }}
          >
            {busy ? 'Queuing…' : 'Sync Listings'}
          </button>
        </div>
      </div>
      {requestId && (
        <p role="status" className="break-all">
          Sync queued. Request ID {requestId}
        </p>
      )}
      {error && (
        <p role="alert" className="text-red-300">
          {error}
        </p>
      )}
      <div className="stat-grid work-stats">
        {['Total', 'HOSE', 'HNX', 'UPCOM'].map((key) => (
          <div key={key}>
            <span>{key === 'Total' ? 'Directory securities' : key}</span>
            <strong>{data?.totals[key.toLowerCase()] ?? '—'}</strong>
          </div>
        ))}
      </div>
      <section className="panel work-panel min-w-0">
        <div
          role="group"
          aria-label="Listing views"
          className="calendar-view-switch flex-wrap"
        >
          {['Directory', 'Transfers', 'Sync history'].map((name) => (
            <button
              type="button"
              key={name}
              aria-pressed={mode === name}
              onClick={() => {
                setMode(name);
                setPage(0);
                setVenue('');
                setSearch('');
              }}
            >
              {name}
            </button>
          ))}
        </div>
        {!history && (
          <>
            <p className="muted">
              {transfers
                ? 'VSDC transfer notices. Effective dates do not establish trading sessions.'
                : 'Latest VSDC observation per ISIN. Directory status does not confirm trading eligibility.'}
            </p>
            <div className="work-toolbar">
              <label>
                Search
                <input
                  type="search"
                  placeholder="Ticker, ISIN or name"
                  maxLength={120}
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(0);
                  }}
                />
              </label>
              <label>
                {transfers ? 'Destination' : 'Exchange'}
                <select
                  value={venue}
                  onChange={(e) => {
                    setVenue(e.target.value);
                    setPage(0);
                  }}
                >
                  <option value="">All exchanges</option>
                  {['HOSE', 'HNX', 'UPCOM'].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
              {(venue || search) && (
                <button
                  type="button"
                  onClick={() => {
                    setVenue('');
                    setSearch('');
                    setPage(0);
                  }}
                >
                  Clear filters
                </button>
              )}
            </div>
          </>
        )}
        {loading ? (
          <p className="busy-indicator" aria-live="polite">
            Loading listings…
          </p>
        ) : loadError ? (
          <p role="alert">{loadError} Use Refresh to retry.</p>
        ) : (
          data &&
          (history ? (
            <>
              <p className="muted">
                20 most recent sync requests · Vietnam time
              </p>
              {data.runs.length === 0 ? (
                <p>No sync requests recorded.</p>
              ) : (
                <div className="work-table">
                  <table>
                    <thead>
                      <tr>
                        <th>Requested</th>
                        <th>Status</th>
                        <th>Finished</th>
                        <th>Request ID</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.runs.map((run) => (
                        <tr key={run.id}>
                          <td>{timestamp(run.triggered_at)}</td>
                          <td>
                            <span className="status-chip">{run.status}</span>
                          </td>
                          <td>{timestamp(run.finished_at)}</td>
                          <td>
                            <code>{run.id}</code>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : (
            <>
              {!data.items.length ? (
                <p>
                  {search || venue
                    ? 'No matches. Try clearing the filters.'
                    : transfers
                    ? 'No transfer notices recorded.'
                    : 'No directory observations yet. Use Sync Listings to fetch records.'}
                </p>
              ) : (
                <div className="work-table">
                  <table>
                    <thead>
                      <tr>
                        <th>Ticker</th>
                        <th>Security</th>
                        <th>ISIN</th>
                        <th>{transfers ? 'From → To' : 'Exchange'}</th>
                        {!transfers && <th>VSDC status</th>}
                        <th>{transfers ? 'Effective' : 'Observed'}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.items.map((item) => (
                        <tr key={item.revision}>
                          <td>
                            <strong className="text-console-accent">
                              {item.code}
                            </strong>
                          </td>
                          <td>{item.name || '—'}</td>
                          <td>
                            <code>{item.isin}</code>
                          </td>
                          <td>
                            {transfers && item.origin + ' → '}
                            {item.exchange}
                          </td>
                          {!transfers && <td>{item.label || 'Unknown'}</td>}
                          <td>{item.day}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <div className="work-toolbar">
                {total > 0 && (
                  <span>
                    {page * 25 + 1}–{page * 25 + data.items.length} of {total}
                  </span>
                )}
                <button
                  type="button"
                  disabled={!page}
                  onClick={() => setPage(page - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={(page + 1) * 25 >= total}
                  onClick={() => setPage(page + 1)}
                >
                  Next
                </button>
              </div>
            </>
          ))
        )}
      </section>
    </section>
  );
}
