import { useEffect, useState } from 'react';

import {
  ApiError,
  getJobDefinition,
  listJobDefinitions,
  type JobDefinitionDetail,
  type JobDefinitionPage,
} from '../api';

function describeError(error: unknown): string {
  if (!(error instanceof ApiError)) return 'The job service is unavailable.';
  if (error.status === 401)
    return 'Your private operator session is missing or expired.';
  if (error.status === 403)
    return 'This operator is not allowed to perform that action.';
  if (error.status === 404)
    return 'The job definition or execution no longer exists.';
  if (error.status === 409)
    return error.message || 'The job catalog changed. Refresh and try again.';
  if (error.status === 422)
    return error.message || 'The catalog request is invalid.';
  return error.message || `The job service returned ${error.status}.`;
}

function formatTime(value: string | null | undefined): string {
  return value ? new Date(value).toLocaleString() : '—';
}

export function JobsPanel({ onOpenWork }: { onOpenWork?: () => void } = {}) {
  const [catalog, setCatalog] = useState<JobDefinitionPage | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<JobDefinitionDetail | null>(null);
  const [filters, setFilters] = useState({
    query: '',
    activeOnly: true,
    page: 0,
  });
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    const timer = window.setTimeout(() => {
      setLoading(true);
      setMessage(null);
      listJobDefinitions({
        q: filters.query.trim() || undefined,
        active: filters.activeOnly ? true : undefined,
        page: filters.page,
      })
        .then((page) => {
          if (!current) return;
          setCatalog(page);
          setSelectedId((value) =>
            value && page.items.some((job) => job.id === value)
              ? value
              : page.items[0]?.id ?? null
          );
        })
        .catch((error) => current && setMessage(describeError(error)))
        .finally(() => current && setLoading(false));
    }, 200);
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [filters]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    let current = true;
    setDetail(null);
    getJobDefinition(selectedId)
      .then((value) => current && setDetail(value))
      .catch((error) => current && setMessage(describeError(error)));
    return () => {
      current = false;
    };
  }, [selectedId]);

  const jobs = catalog?.items ?? [];
  const selected = jobs.find((job) => job.id === selectedId) ?? null;
  const hasNextPage =
    catalog != null && (catalog.page + 1) * catalog.size < catalog.total;

  return (
    <section className="jobs-grid" aria-label="Job operations">
      <aside className="panel jobs-list">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Operations</p>
            <h2>Job catalog</h2>
          </div>
          {catalog && <span>{catalog.total}</span>}
        </div>
        <label>
          <span className="field-label">Search jobs</span>
          <input
            value={filters.query}
            onChange={(event) =>
              setFilters({ ...filters, query: event.target.value, page: 0 })
            }
            placeholder="Type or source"
          />
        </label>
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={filters.activeOnly}
            onChange={(event) =>
              setFilters({
                ...filters,
                activeOnly: event.target.checked,
                page: 0,
              })
            }
          />
          Active definitions only
        </label>
        <div className="stack-list" aria-busy={loading}>
          {loading && <p className="muted">Loading definitions…</p>}
          {!loading && jobs.length === 0 && (
            <p className="muted">No matching definitions.</p>
          )}
          {jobs.map((job) => (
            <button
              key={job.id}
              className={`list-item ${selectedId === job.id ? 'active' : ''}`}
              onClick={() => setSelectedId(job.id)}
            >
              <strong>{job.title || job.jobType}</strong>
              <small>
                {job.source} · {job.jobType}
              </small>
              <span
                className={`status-chip ${job.active ? 'ready' : 'blocked'}`}
              >
                {job.active ? 'ACTIVE' : 'INACTIVE'}
              </span>
            </button>
          ))}
        </div>
        {catalog && (catalog.page > 0 || hasNextPage) && (
          <div className="actions" aria-label="Job catalog pagination">
            <button
              type="button"
              className="secondary"
              disabled={loading || catalog.page === 0}
              onClick={() => setFilters({ ...filters, page: catalog.page - 1 })}
            >
              Previous page
            </button>
            <span>Page {catalog.page + 1}</span>
            <button
              type="button"
              className="secondary"
              disabled={loading || !hasNextPage}
              onClick={() => setFilters({ ...filters, page: catalog.page + 1 })}
            >
              Next page
            </button>
          </div>
        )}
      </aside>

      <div className="panel job-detail">
        <p className="muted">
          This catalog shows stored job definitions and execution history. An
          active definition does not prove cron scheduling is enabled or that
          its outputs are READY.
        </p>
        {onOpenWork && (
          <button className="secondary" type="button" onClick={onOpenWork}>
            Open backfills and work requests
          </button>
        )}
        <div aria-live="polite">
          {message && <p className="callout warning">{message}</p>}
        </div>
        {!selected && <p className="muted">Select a job definition.</p>}
        {selected && !detail && <p className="muted">Loading job details…</p>}
        {detail && (
          <>
            <div className="panel-heading">
              <div>
                <p className="eyebrow">{detail.source}</p>
                <h2>{detail.title || detail.jobType}</h2>
              </div>
              <span>{detail.active ? 'ACTIVE' : 'INACTIVE'}</span>
            </div>
            <div className="stat-grid job-stats">
              <div>
                <span>Job type</span>
                <strong>{detail.jobType}</strong>
              </div>
              <div>
                <span>Stored next-run timestamp</span>
                <strong>{formatTime(detail.nextRun)}</strong>
              </div>
              <div>
                <span>Last status</span>
                <strong>{detail.lastExecution?.status ?? 'NEVER'}</strong>
              </div>
              <div>
                <span>Last triggered</span>
                <strong>{formatTime(detail.lastExecution?.triggeredAt)}</strong>
              </div>
            </div>

            <div className="job-sections">
              <section className="schema-card job-card">
                <h3>Dependencies</h3>
                <p>
                  <b>Jobs:</b>{' '}
                  {detail.dependencies.jobs.join(', ') || 'None declared'}
                </p>
                <p>
                  <b>Datasets:</b>{' '}
                  {detail.dependencies.datasets.join(', ') || 'None declared'}
                </p>
                <p>
                  <b>Produces:</b>{' '}
                  {detail.dependencies.produces.join(', ') || 'None declared'}
                </p>
              </section>
            </div>

            <section className="recent-runs">
              <h3>Recent executions</h3>
              {detail.recentExecutions.length === 0 ? (
                <p className="muted">No execution history.</p>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Status</th>
                      <th>Triggered</th>
                      <th>Finished</th>
                      <th>Records</th>
                      <th>Execution</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.recentExecutions.map((run) => (
                      <tr key={run.id}>
                        <td>{run.status}</td>
                        <td>{formatTime(run.triggeredAt)}</td>
                        <td>{formatTime(run.finishedAt)}</td>
                        <td>{run.recordsSynced ?? '—'}</td>
                        <td>
                          <code>{run.id}</code>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </>
        )}
      </div>
    </section>
  );
}
