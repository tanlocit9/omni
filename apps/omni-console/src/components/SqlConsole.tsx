import Editor, { type Monaco } from '@monaco-editor/react';
import { useEffect, useMemo, useRef, useState } from 'react';

import {
  cancelQuery,
  getArrowResult,
  submitQuery,
  waitForQuery,
  type DatasetManifest,
  type QueryResult,
  type QueryStatus,
} from '../api';
import { ResultTable } from './ResultTable';
import { formatResultValue } from './resultValue';

interface Props {
  manifest: DatasetManifest | null;
}

interface HistoryItem {
  sql: string;
  ranAt: string;
  durationMs: number | null;
  state: string;
}

type AcceptedQuery = { id: string; sql: string };
type QueryAction = 'submitting' | 'tracking' | 'cancelling';

const HISTORY_KEY = 'omni-console.query-history.v1';

function initialHistory(): HistoryItem[] {
  try {
    return JSON.parse(
      localStorage.getItem(HISTORY_KEY) ?? '[]'
    ) as HistoryItem[];
  } catch {
    return [];
  }
}

function csvValue(value: unknown): string {
  const text = value == null ? '' : formatResultValue(value);
  return `"${text.replaceAll('"', '""')}"`;
}

export function SqlConsole({ manifest }: Props) {
  const alias =
    manifest?.dataset.replaceAll('-', '_').replaceAll('.', '_') ?? 'dataset';
  const defaultSql = `SELECT *\nFROM "${alias}"\nLIMIT 200`;
  const [sql, setSql] = useState(defaultSql);
  const [query, setQuery] = useState<AcceptedQuery | null>(null);
  const [status, setStatus] = useState<QueryStatus | null>(null);
  const [result, setResult] = useState<QueryResult | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>(initialHistory);
  const [error, setError] = useState<string | null>(null);
  const [action, setAction] = useState<QueryAction | null>(null);
  const [trackingInterrupted, setTrackingInterrupted] = useState(false);
  const operation = useRef<{
    action: QueryAction;
    abort: AbortController;
  } | null>(null);
  const running = status?.state === 'QUEUED' || status?.state === 'RUNNING';

  useEffect(() => () => operation.current?.abort.abort(), []);

  const schemaSuggestions = useMemo(
    () => manifest?.columns.map((column) => column.name) ?? [],
    [manifest]
  );

  function configureMonaco(monaco: Monaco) {
    monaco.languages.registerCompletionItemProvider('sql', {
      provideCompletionItems: () => ({
        suggestions: [alias, ...schemaSuggestions].map((label) => ({
          label,
          kind: monaco.languages.CompletionItemKind.Field,
          insertText: `"${label}"`,
          range: undefined as never,
        })),
      }),
    });
  }

  function recordHistory(sql: string, finalStatus: QueryStatus) {
    const next = [
      {
        sql,
        ranAt: new Date().toISOString(),
        durationMs: finalStatus.durationMs,
        state: finalStatus.state,
      },
      ...history.filter((item) => item.sql !== sql),
    ].slice(0, 20);
    setHistory(next);
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
    } catch {
      // Query history is optional when browser storage is unavailable.
    }
  }

  function start(next: QueryAction) {
    operation.current?.abort.abort();
    const abort = new AbortController();
    operation.current = { action: next, abort };
    setAction(next);
    setTrackingInterrupted(false);
    setError(null);
    return abort;
  }

  function finish(abort: AbortController) {
    if (abort.signal.aborted || operation.current?.abort !== abort) return;
    operation.current = null;
    setAction(null);
  }

  async function observe(
    accepted: AcceptedQuery,
    abort: AbortController,
    observed?: QueryStatus
  ) {
    try {
      const state = observed ?? (await waitForQuery(accepted.id, abort.signal));
      if (abort.signal.aborted) return;
      setStatus(state);
      if (state.state === 'RUNNING' || state.state === 'QUEUED') {
        setTrackingInterrupted(true);
        return;
      }
      if (status?.queryId !== state.queryId || status.state !== state.state) {
        recordHistory(accepted.sql, state);
      }
      if (state.state === 'SUCCEEDED') {
        const nextResult = await getArrowResult(accepted.id, state);
        if (!abort.signal.aborted) setResult(nextResult);
      } else if (state.state !== 'CANCELLED') {
        setError(state.error ?? state.state);
      }
    } catch (reason) {
      if (abort.signal.aborted) return;
      setTrackingInterrupted(true);
      setError(
        `Could not finish tracking query ${accepted.id}. ${
          reason instanceof Error ? reason.message : ''
        }`.trim()
      );
    }
  }

  async function run() {
    if (operation.current || running) return;
    if (!manifest) {
      setError('Select a catalog partition in Explorer first.');
      return;
    }
    const abort = start('submitting');
    setResult(null);
    setQuery(null);
    setStatus(null);
    try {
      const id = await submitQuery(
        sql,
        [
          {
            dataset: manifest.dataset,
            partition: manifest.partition,
            dataVersion: manifest.dataVersion,
          },
        ],
        5000
      );
      if (abort.signal.aborted) return;
      const accepted = { id, sql };
      setQuery(accepted);
      setStatus({
        queryId: id,
        state: 'QUEUED',
        createdAt: new Date().toISOString(),
        startedAt: null,
        completedAt: null,
        durationMs: null,
        rowCount: null,
        truncated: false,
        dataVersions: {},
        error: null,
      });
      operation.current = { action: 'tracking', abort };
      setAction('tracking');
      await observe(accepted, abort);
    } catch (reason) {
      if (!abort.signal.aborted)
        setError(reason instanceof Error ? reason.message : 'Query failed');
    } finally {
      finish(abort);
    }
  }

  async function resume() {
    if (!query || operation.current) return;
    const abort = start('tracking');
    try {
      await observe(query, abort, running ? undefined : status ?? undefined);
    } finally {
      finish(abort);
    }
  }

  async function cancel() {
    if (
      !query ||
      (operation.current && operation.current.action !== 'tracking')
    )
      return;
    const abort = start('cancelling');
    try {
      const state = await cancelQuery(query.id);
      if (!abort.signal.aborted) await observe(query, abort, state);
    } catch (reason) {
      if (abort.signal.aborted) return;
      setTrackingInterrupted(true);
      setError(
        `Cancellation of query ${query.id} was not confirmed. ${
          reason instanceof Error ? reason.message : ''
        }`.trim()
      );
    } finally {
      finish(abort);
    }
  }

  function exportCsv() {
    if (!result) return;
    const csv = [
      result.columns.map(csvValue).join(','),
      ...result.rows.map((row) =>
        result.columns.map((column) => csvValue(row[column])).join(',')
      ),
    ].join('\n');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    link.download = `omni-query-${query?.id ?? 'result'}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <section className="console-grid">
      <aside className="panel schema-browser">
        <div className="panel-heading">
          <h2>Schema</h2>
        </div>
        {manifest ? (
          <>
            <button
              className="list-item active"
              onClick={() => setSql(defaultSql)}
            >
              <strong>{alias}</strong>
              <small>{manifest.dataVersion.slice(0, 20)}…</small>
            </button>
            <details className="schema-card">
              <summary>Selected catalog version</summary>
              <code>{manifest.dataVersion}</code>
              <p>
                Source execution:{' '}
                <code>{manifest.sourceExecutionId ?? 'Not reported'}</code>
              </p>
            </details>
            <div className="schema-list">
              {manifest.columns.map((column) => (
                <button
                  key={column.name}
                  onClick={() =>
                    setSql(`${sql}\n-- ${column.name}: ${column.type}`)
                  }
                >
                  <code>{column.name}</code>
                  <span>{column.type}</span>
                </button>
              ))}
            </div>
          </>
        ) : (
          <div className="empty-state">Select a dataset in Explorer.</div>
        )}
        <h3>Recent queries</h3>
        <div className="history-list">
          {history.map((item) => (
            <button
              key={`${item.ranAt}-${item.sql}`}
              onClick={() => setSql(item.sql)}
            >
              <code>{item.sql.split('\n')[0]}</code>
              <small>
                {item.state} · {item.durationMs ?? '—'} ms
              </small>
            </button>
          ))}
        </div>
      </aside>
      <main className="panel sql-workbench">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Server-side DuckDB</p>
            <h2>SQL Console</h2>
          </div>
          <div className="actions">
            <button
              className="secondary"
              onClick={exportCsv}
              disabled={!result}
            >
              Export CSV
            </button>
            {trackingInterrupted && query && (
              <button className="secondary" onClick={resume}>
                Resume tracking
              </button>
            )}
            {running ? (
              <button
                className="danger"
                onClick={cancel}
                disabled={action === 'cancelling'}
              >
                Cancel
              </button>
            ) : (
              <button
                className="primary"
                onClick={run}
                disabled={action !== null}
              >
                Run query
              </button>
            )}
          </div>
        </div>
        <p className="muted">
          Queries pin the selected catalog data version. Catalog partition
          status is separate from exact-date work readiness; query versions
          below describe the accepted query, not the latest catalog.
        </p>
        <div className="editor-shell">
          <Editor
            height="330px"
            defaultLanguage="sql"
            theme="vs-dark"
            value={sql}
            beforeMount={configureMonaco}
            onChange={(value) => setSql(value ?? '')}
            options={{
              minimap: { enabled: false },
              fontSize: 14,
              wordWrap: 'on',
            }}
          />
        </div>
        {status ? (
          <div className={`status-line ${status.state.toLowerCase()}`}>
            <strong>
              {trackingInterrupted
                ? `Last observed: ${status.state}`
                : status.state}
            </strong>
            <span>{status.durationMs ?? '—'} ms</span>
            <span>{status.rowCount ?? result?.rowCount ?? '—'} rows</span>
            {Object.entries(status.dataVersions).map(([name, version]) => (
              <code key={name}>
                {name}: {version.slice(0, 18)}…
              </code>
            ))}
          </div>
        ) : null}
        {status && (
          <details className="schema-card">
            <summary>Accepted query data versions</summary>
            {Object.keys(status.dataVersions).length ? (
              <ul>
                {Object.entries(status.dataVersions).map(([name, version]) => (
                  <li key={name}>
                    {name}: <code>{version}</code>
                  </li>
                ))}
              </ul>
            ) : (
              <p>Data versions have not been reported for this query.</p>
            )}
          </details>
        )}
        {action === 'submitting' && <p role="status">Submitting query…</p>}
        {action === 'cancelling' && <p role="status">Cancelling query…</p>}
        {error && (
          <div role="alert" className="error-banner">
            {error}
          </div>
        )}
        <ResultTable result={result} />
      </main>
    </section>
  );
}
