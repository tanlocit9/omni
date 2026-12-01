WITH RECURSIVE symbols AS MATERIALIZED (
    SELECT * FROM jsonb_to_recordset(?::jsonb) AS row(day date, work_id text, sector text)
), expected AS MATERIALIZED (
    SELECT day, work_id, NULL::text AS sector FROM symbols
    UNION ALL
    SELECT day, work_id, sector FROM symbols WHERE ? AND sector IS NOT NULL
), active_targets AS MATERIALIZED (
    SELECT DISTINCT a.work_id, a.id
    FROM atomic_work_requests request
    JOIN atomic_work_request_members member ON member.request_id = request.id AND member.is_target
    JOIN atomic_work_attempts a ON a.id = member.attempt_id
    JOIN job_execution_histories e ON e.id = a.execution_id AND e.status IN ('PENDING', 'RUNNING')
    WHERE request.mode = 'BACKFILL' AND request.state = 'PREPARED'
), scoped_attempts(day, sector, attempt_id) AS (
    SELECT target.day, target.sector, a.id
    FROM expected target
    JOIN active_targets a ON a.work_id = target.work_id
    UNION
    SELECT scope.day, scope.sector, dependency.upstream_attempt_id
    FROM scoped_attempts scope
    JOIN atomic_work_dependencies dependency ON dependency.attempt_id = scope.attempt_id
), running AS (
    SELECT scope.day, scope.sector, count(*) AS attempts
    FROM scoped_attempts scope
    JOIN atomic_work_attempts a ON a.id = scope.attempt_id
    JOIN job_execution_histories e ON e.id = a.execution_id
    WHERE e.status = 'RUNNING' AND e.meta_json->>'workerStarted' = 'true'
    GROUP BY scope.day, scope.sector
)
SELECT expected.day, expected.sector, count(*) AS expected,
       count(ready.atomic_work_id) AS ready,
       count(*) FILTER (WHERE ready.policy = 'PREFER_EXISTING') AS prefer_existing,
       count(*) FILTER (WHERE ready.policy = 'REFRESH') AS refreshed,
       count(*) FILTER (WHERE ready.policy = 'MIXED') AS mixed,
       count(*) FILTER (WHERE ready.policy = 'UNKNOWN' OR
           (ready.atomic_work_id IS NOT NULL AND ready.policy IS NULL)) AS unknown,
       coalesce(running.attempts, 0) AS running
FROM expected
LEFT JOIN backfill_calendar.ready ready ON ready.atomic_work_id = expected.work_id
LEFT JOIN running
    ON running.day = expected.day AND running.sector IS NOT DISTINCT FROM expected.sector
GROUP BY expected.day, expected.sector, running.attempts
ORDER BY expected.day, expected.sector NULLS FIRST
