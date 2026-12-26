import { useState } from 'react';
import type { AtomicSnapshot } from './types';

function duration(ms: number | null) {
  if (ms === null) return '—';
  if (ms < 1000) return Math.round(ms) + ' ms';
  if (ms < 60000) return (ms / 1000).toFixed(2) + ' s';
  return (ms / 60000).toFixed(2) + ' min';
}

const views = ['Output Contention', 'Dispatch Latency', 'Dependency Waiting'];

export function PerformancePanel({
  snapshot,
}: {
  snapshot: AtomicSnapshot | null;
}) {
  const [tab, setTab] = useState(0);
  if (!snapshot) return null;
  const metrics = snapshot.performance;
  if (!metrics)
    return (
      <p className="muted">
        Performance metrics unavailable for this snapshot.
      </p>
    );
  return (
    <section
      className="panel work-panel performance-panel"
      aria-label="Dispatch performance"
    >
      <div className="panel-heading">
        <h3>Dispatch performance</h3>
        <span className="muted">
          {metrics.executions} distinct executions · current request page
          {snapshot.attemptsTruncated ? ' · truncated' : ''}
        </span>
      </div>
      <div
        className="work-toolbar"
        role="group"
        aria-label="Performance metrics"
      >
        {views.map((name, index) => (
          <button
            key={name}
            type="button"
            aria-pressed={index === tab}
            onClick={() => setTab(index)}
          >
            {name}
          </button>
        ))}
      </div>
      {tab === 0 && (
        <>
          <p className="muted">
            Outputs with multiple writers or a recorded output wait. Showing{' '}
            {metrics.outputs.length} of {metrics.outputCount}, pending first. A
            writer can target several outputs. Its wait reason applies to the
            execution.
          </p>
          {metrics.outputs.length === 0 ? (
            <p>No shared outputs or recorded output waits in this sample.</p>
          ) : (
            <div className="work-table">
              <table>
                <thead>
                  <tr>
                    <th>Dataset</th>
                    <th>Partition</th>
                    <th>Writers</th>
                    <th>Recorded waits</th>
                    <th>Share</th>
                    <th>Pending</th>
                  </tr>
                </thead>
                <tbody>
                  {metrics.outputs.map((row) => (
                    <tr key={JSON.stringify([row.dataset, row.partition])}>
                      <td>{row.dataset}</td>
                      <td>
                        <code>{row.partition}</code>
                      </td>
                      <td>{row.writers}</td>
                      <td>{row.waiting}</td>
                      <td>
                        {row.writers > 0 &&
                        row.waiting >= 0 &&
                        row.waiting <= row.writers ? (
                          <>
                            <meter
                              min={0}
                              max={row.writers}
                              value={row.waiting}
                              aria-label="Writers with recorded waits"
                            />{' '}
                            {((100 * row.waiting) / row.writers).toFixed(1)}%
                          </>
                        ) : (
                          <span aria-label="Share unavailable">—</span>
                        )}
                      </td>
                      <td>{row.pending}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
      {tab === 1 && (
        <>
          <p className="muted">
            Attempt creation to first publish acknowledgement, including
            upstream work. The last column starts at the later of creation and
            the final upstream finish. Missing or negative intervals are
            excluded. Measured / total describes creation-to-publish coverage.
          </p>
          {metrics.latency.length === 0 ? (
            <p>No executions in this sample.</p>
          ) : (
            <div className="work-table">
              <table>
                <thead>
                  <tr>
                    <th>Job type</th>
                    <th>Measured / total</th>
                    <th>Median</th>
                    <th>P95</th>
                    <th>Median after upstream</th>
                  </tr>
                </thead>
                <tbody>
                  {metrics.latency.map((row) => (
                    <tr key={row.job}>
                      <td>{row.job}</td>
                      <td>
                        {row.measured} / {row.executions}
                      </td>
                      <td>{duration(row.median)}</td>
                      <td>{duration(row.p95)}</td>
                      <td>{duration(row.upstream)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
      {tab === 2 && (
        <>
          <p>
            {metrics.waiting} executions with a retained wait reason ·{' '}
            {metrics.pending} still pending
          </p>
          <p className="muted">
            Each execution counts once per reason. Published messages can retain
            a previous reason. Retry counts and exact blocked time are
            unavailable.
          </p>
          {metrics.reasons.length === 0 ? (
            <p>No recorded dependency waits in this sample.</p>
          ) : (
            <div className="work-table">
              <table>
                <thead>
                  <tr>
                    <th>Reason</th>
                    <th>Executions</th>
                    <th>Pending</th>
                    <th>Retry delayed</th>
                  </tr>
                </thead>
                <tbody>
                  {metrics.reasons.map((row) => (
                    <tr key={row.reason}>
                      <td>
                        <code>{row.reason}</code>
                      </td>
                      <td>{row.executions}</td>
                      <td>{row.pending}</td>
                      <td>{row.delayed}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
