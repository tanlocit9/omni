import { Fragment, useEffect, useRef, useState } from 'react';
import { ApiError } from '../api';
import { getAtomicRequestDetail } from './api';
import { OutputReadinessPanel } from './OutputReadinessPanel';
import { RequestIssueDetail } from './RequestIssueDetail';
import type { AtomicRequestDetail, AtomicRequestMember } from './types';

const marketStructureState = {
  READY: 'Ready',
  WAITING: 'Waiting',
  FAILED: 'Failed',
  DISABLED: 'Disabled',
};

const marketStructureReason: Record<string, string> = {
  OUTPUT_READY: 'Output ready',
  MS_ATTEMPT_FAILED: 'Market Structure attempt failed',
  MS_OUTPUT_PENDING: 'Market Structure output pending',
  PILOT_DISABLED: 'Pilot disabled',
  EOD_ATTEMPT_FAILED: 'EOD attempt failed',
  MS_ADMISSION_PENDING: 'Waiting for Market Structure admission',
  EOD_ATTEMPT_PENDING: 'Waiting for EOD',
};

interface Props {
  requestId: string;
  onClose: () => void;
  onInspectWork?: (atomicWorkId: string) => void;
  standalone?: boolean;
}

function issue(member: AtomicRequestMember) {
  if (member.executionStatus === 'FAILED' || member.executionStatus === 'ERROR')
    return 'failed';
  if (member.executionStatus === 'BLOCKED' || member.outboxStatus === 'BLOCKED')
    return 'blocked';
  return null;
}

function timestamp(value: string | null) {
  return value
    ? new Date(value).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh' })
    : 'Unknown';
}

function errorText(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 404)
      return 'This request no longer exists or is unavailable.';
    if (error.status === 401)
      return 'Your private operator session is missing or expired.';
    if (error.status === 403)
      return 'This operator cannot read request details.';
  }
  return 'Request detail is unavailable. Execution and output state remain unknown.';
}

export function RequestDetail(props: Props) {
  return <DetailContent key={props.requestId} {...props} />;
}

function DetailContent({
  requestId,
  onClose,
  onInspectWork,
  standalone,
}: Props) {
  const [detail, setDetail] = useState<AtomicRequestDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const [search, setSearch] = useState('');
  const [role, setRole] = useState('all');
  const [status, setStatus] = useState<string>();
  const [page, setPage] = useState(0);
  const [selectedAttempt, setSelectedAttempt] = useState<string | null>(null);
  const [expandedIssue, setExpandedIssue] = useState<string | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (standalone) heading.current?.focus();
  }, [standalone]);

  useEffect(() => {
    const abort = new AbortController();
    setDetail(null);
    setError(null);
    setPage(0);
    setSelectedAttempt(null);
    setExpandedIssue(null);
    getAtomicRequestDetail(requestId, abort.signal)
      .then((result) => {
        if (!abort.signal.aborted) setDetail(result);
      })
      .catch((reason) => {
        if (!abort.signal.aborted) setError(errorText(reason));
      });
    return () => abort.abort();
  }, [requestId, revision]);

  const failures =
    detail?.members.filter((member) => issue(member) === 'failed').length ?? 0;
  const blocked =
    detail?.members.filter((member) => issue(member) === 'blocked').length ?? 0;
  const statusFilter =
    status ?? (standalone && failures + blocked > 0 ? 'issues' : '');
  const needle = search.trim().toLowerCase();
  const members =
    detail?.members.filter(
      (member) =>
        (role === 'all' || member.isTarget === (role === 'target')) &&
        (!statusFilter ||
          (statusFilter === 'issues' && issue(member) !== null) ||
          issue(member) === statusFilter ||
          member.executionStatus === statusFilter) &&
        [
          member.work?.workKey,
          member.work?.jobType,
          member.work?.businessDate,
          member.atomicWorkId,
          member.atomicAttemptId,
          member.executionId,
        ].some((value) => value?.toLowerCase().includes(needle))
    ) ?? [];
  const shown = members.slice(page * 50, (page + 1) * 50);
  const selected = detail?.members.find(
    (member) => member.atomicAttemptId === selectedAttempt
  );

  return (
    <section className="panel work-panel" aria-label="Request detail">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Read-only evidence</p>
          <h3 ref={heading} tabIndex={standalone ? -1 : undefined}>
            Request detail
          </h3>
        </div>
        <div className="actions">
          <button
            type="button"
            onClick={() => setRevision((value) => value + 1)}
          >
            Refresh detail
          </button>
          <button type="button" onClick={onClose}>
            {standalone ? 'Back to requests' : 'Close request'}
          </button>
        </div>
      </div>
      <code>{requestId}</code>
      {!detail && !error && <p role="status">Loading request detail…</p>}
      {error && (
        <p role="alert" className="callout warning">
          {error}
        </p>
      )}
      {detail && (
        <>
          <div className="stat-grid work-stats">
            <div>
              <span>Request state</span>
              <strong>{detail.request.state}</strong>
            </div>
            <div>
              <span>Member settlement</span>
              <strong>{detail.isSettled ? 'Settled' : 'Not settled'}</strong>
            </div>
            <div>
              <span>Unfinished members</span>
              <strong>{detail.unfinishedMembers}</strong>
            </div>
            <div>
              <span>Failed or blocked members</span>
              <strong>
                {failures} failed · {blocked} blocked
              </strong>
            </div>
          </div>
          <dl className="request-identity">
            <div>
              <dt>Execution</dt>
              <dd>
                <code>{detail.request.executionId}</code>
              </dd>
            </div>
            <div>
              <dt>Target definition</dt>
              <dd>
                <code>{detail.request.targetDefinitionId}</code>
              </dd>
            </div>
            <div>
              <dt>Created</dt>
              <dd>{timestamp(detail.request.createdAt)}</dd>
            </div>
          </dl>
          <p className="muted">
            Request closure, member settlement and output READY are separate
            observations.
          </p>
          {detail.marketStructure && detail.marketStructure.length > 0 && (
            <details>
              <summary>
                Market Structure progress ({detail.marketStructure.length}{' '}
                sessions)
              </summary>
              <div className="work-table">
                <table aria-label="Market Structure progress">
                  <thead>
                    <tr>
                      <th>Symbol</th>
                      <th>Session</th>
                      <th>State</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.marketStructure.map((row) => (
                      <tr key={row.eodAttemptId}>
                        <td>{row.symbol}</td>
                        <td>{row.businessDate}</td>
                        <td>{marketStructureState[row.state]}</td>
                        <td>
                          {marketStructureReason[row.reason] ??
                            'Status unavailable'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          )}
          <h4>Members and attempt evidence</h4>
          <p className="muted">
            Times are in Asia/Ho_Chi_Minh. This endpoint loads the complete
            member and graph response. Frontend pages limit rendered rows only.
            Refresh is manual.
          </p>
          <div className="work-toolbar">
            <label>
              Find member
              <input
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setPage(0);
                }}
                placeholder="Symbol, job, date or ID"
              />
            </label>
            <label>
              Member role
              <select
                value={role}
                onChange={(event) => {
                  setRole(event.target.value);
                  setPage(0);
                }}
              >
                <option value="all">All roles</option>
                <option value="target">Target</option>
                <option value="upstream">Upstream</option>
              </select>
            </label>
            <label>
              Member execution status
              <select
                value={statusFilter}
                onChange={(event) => {
                  setStatus(event.target.value);
                  setPage(0);
                }}
              >
                <option value="">All statuses</option>
                <option value="issues">Failed or blocked</option>
                <option value="failed">Failed</option>
                <option value="blocked">Blocked</option>
                {[
                  ...new Set(
                    detail.members
                      .map((member) => member.executionStatus)
                      .filter(
                        (value) =>
                          !['FAILED', 'ERROR', 'BLOCKED'].includes(value)
                      )
                  ),
                ]
                  .sort()
                  .map((value) => (
                    <option key={value}>{value}</option>
                  ))}
              </select>
            </label>
          </div>
          {!detail.members.length && (
            <p>
              No members are recorded for this request. This does not establish
              request completion.
            </p>
          )}
          {!!detail.members.length && !members.length && (
            <p>No members match these filters.</p>
          )}
          {!!shown.length && (
            <div className="work-table">
              <table>
                <thead>
                  <tr>
                    <th>Symbol / work</th>
                    <th>Attempt / execution</th>
                    <th>Execution / outbox</th>
                    <th>Times</th>
                    <th>Review / outputs</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map((member) => (
                    <Fragment key={member.atomicAttemptId}>
                      <tr
                        className={
                          member.atomicAttemptId === selectedAttempt
                            ? 'selected-member'
                            : undefined
                        }
                      >
                        <td>
                          {member.work && (
                            <>
                              <strong>{member.work.workKey}</strong>
                              <p>
                                {member.work.jobType} ·{' '}
                                {member.work.businessDate}
                              </p>
                            </>
                          )}
                          {!member.work && standalone && (
                            <p>Scope unavailable</p>
                          )}
                          <code>{member.atomicWorkId}</code>
                          <p>{member.isTarget ? 'Target' : 'Upstream'}</p>
                        </td>
                        <td>
                          <code>{member.atomicAttemptId}</code>
                          <p>
                            <code>{member.executionId}</code>
                          </p>
                        </td>
                        <td>
                          <strong>{member.executionStatus}</strong>
                          <p>Outbox: {member.outboxStatus ?? 'Unknown'}</p>
                        </td>
                        <td>
                          Started: {timestamp(member.startedAt)}
                          <p>Finished: {timestamp(member.finishedAt)}</p>
                        </td>
                        <td>
                          <p>Reason: {member.reasonCode ?? 'None reported'}</p>
                          {member.orphaned && (
                            <p className="callout warning">
                              No active request owner
                            </p>
                          )}
                          {member.requiresExecutionReview && (
                            <p className="callout warning">
                              Execution review required
                            </p>
                          )}
                          {(issue(member) || member.reasonCode) && (
                            <button
                              type="button"
                              aria-expanded={
                                expandedIssue === member.atomicAttemptId
                              }
                              aria-label={`View issue details ${member.atomicAttemptId}`}
                              onClick={() =>
                                setExpandedIssue((current) =>
                                  current === member.atomicAttemptId
                                    ? null
                                    : member.atomicAttemptId
                                )
                              }
                            >
                              {expandedIssue === member.atomicAttemptId
                                ? 'Hide issue details'
                                : 'View issue details'}
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() =>
                              setSelectedAttempt(member.atomicAttemptId)
                            }
                            aria-label={`View outputs ${member.atomicAttemptId}`}
                          >
                            View outputs
                          </button>
                        </td>
                      </tr>
                      {expandedIssue === member.atomicAttemptId && (
                        <tr>
                          <td colSpan={5}>
                            <RequestIssueDetail
                              member={member}
                              members={detail.members}
                            />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {!!members.length && (
            <div className="actions">
              <button
                type="button"
                disabled={page === 0}
                onClick={() => setPage((value) => value - 1)}
              >
                Previous members
              </button>
              <span>
                Member page {page + 1} of {Math.ceil(members.length / 50)} ·{' '}
                {members.length} matching members
              </span>
              <button
                type="button"
                disabled={(page + 1) * 50 >= members.length}
                onClick={() => setPage((value) => value + 1)}
              >
                Next members
              </button>
            </div>
          )}
          {selected && (
            <>
              {onInspectWork && (
                <button
                  type="button"
                  onClick={() => onInspectWork(selected.atomicWorkId)}
                >
                  Inspect work provenance
                </button>
              )}
              <OutputReadinessPanel
                key={`${selected.atomicWorkId}:${selected.atomicAttemptId}`}
                member={selected}
              />
            </>
          )}
        </>
      )}
    </section>
  );
}
