import type { AtomicRequestMember } from './types';

const explanations = new Map([
  [
    'ATOMIC_UPSTREAM_FAILED',
    'A required upstream attempt failed or was blocked.',
  ],
  [
    'DEPENDENCY_INCOMPATIBLE',
    'An upstream dataset has an incompatible schema.',
  ],
  [
    'DEPENDENCY_WAITING',
    'A required input has not passed its readiness checks.',
  ],
  ['EXECUTION_TIMEOUT', 'The published execution exceeded its deadline.'],
  ['INPUT_DATE_MISSING', 'The input contains rows without a business date.'],
  [
    'INPUT_DATE_NOT_COVERED',
    'The input does not cover the required business date.',
  ],
  [
    'INPUT_PARTITIONS_UNRESOLVED',
    'The required input partitions could not be resolved.',
  ],
  ['OUTPUT_WRITE_WAITING', 'An earlier write still owns the output.'],
  [
    'REQUEST_CANCELLED',
    'The request was cancelled before this work completed.',
  ],
  ['REQUEST_CLOSED', 'The request closed before this work was dispatched.'],
  [
    'UPSTREAM_IDENTITY_NOT_READY',
    'The pinned upstream data is waiting for READY.',
  ],
  [
    'WORK_SCOPE_POLICY_UNSUPPORTED',
    'The configured dependency policy needs compatible work scope.',
  ],
]);
const upstreamLimit = 5;

function needsAttention(member: AtomicRequestMember) {
  return (
    member.executionStatus !== 'SUCCESS' || member.outboxStatus === 'BLOCKED'
  );
}

export function RequestIssueDetail({
  member,
  members,
}: {
  member: AtomicRequestMember;
  members: AtomicRequestMember[];
}) {
  const upstreamIds = new Set(member.upstreamWorkIds ?? []);
  const upstream = members.filter((input) =>
    upstreamIds.has(input.atomicWorkId)
  );
  const description = member.reasonCode
    ? explanations.get(member.reasonCode)
    : undefined;
  const shown = [
    ...upstream.filter(needsAttention),
    ...upstream.filter((input) => !needsAttention(input)),
  ].slice(0, upstreamLimit);

  return (
    <section
      aria-label="Issue details"
      className="rounded-md border border-solid border-console-line bg-console-panel p-3"
    >
      <h5 className="m-0 font-semibold">Issue details</h5>
      <p>
        {member.reasonCode ? (
          <code>{member.reasonCode}</code>
        ) : (
          'No error code recorded.'
        )}
        {description && <> · {description}</>}
      </p>
      {member.inputDateEvidence && (
        <dl className="request-identity">
          <div>
            <dt>Required input date</dt>
            <dd>{member.inputDateEvidence.requiredDate}</dd>
          </div>
          <div>
            <dt>Latest input date at execution</dt>
            <dd>
              {member.inputDateEvidence.latestAvailableDate ?? 'No dated rows'}
            </dd>
          </div>
        </dl>
      )}
      {!!shown.length && (
        <>
          <h6 className="m-0 font-semibold">Direct dependencies</h6>
          <ul className="my-2 pl-5">
            {shown.map((input) => (
              <li key={input.atomicAttemptId}>
                {input.work ? (
                  <>
                    {input.work.workKey} · {input.work.jobType} ·{' '}
                    {input.work.businessDate}
                  </>
                ) : (
                  <code>{input.atomicWorkId}</code>
                )}
                {' · '}
                {input.executionStatus}
                {input.outboxStatus === 'BLOCKED' &&
                  input.executionStatus !== 'BLOCKED' &&
                  ' · Outbox BLOCKED'}
              </li>
            ))}
          </ul>
          {shown.length < upstream.length && (
            <p>
              Showing {shown.length} of {upstream.length} direct dependencies.
            </p>
          )}
        </>
      )}
      <p className="muted">
        No invalid row sample was recorded for this attempt.
      </p>
    </section>
  );
}
