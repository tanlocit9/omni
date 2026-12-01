WITH RECURSIVE expected AS MATERIALIZED (
    SELECT * FROM jsonb_to_recordset(?::jsonb) AS row(day date, work_id text)
), latest AS (
    SELECT attempt.id, attempt.execution_id
    FROM expected target
    CROSS JOIN LATERAL (
        SELECT a.id, a.execution_id
        FROM atomic_work_attempts a
        WHERE a.work_id = target.work_id
          AND EXISTS (
              SELECT 1 FROM atomic_work_request_members member
              JOIN atomic_work_requests request ON request.id = member.request_id
              WHERE member.attempt_id = a.id AND member.is_target AND request.mode = 'BACKFILL'
          )
        ORDER BY a.created_at DESC, a.id DESC
        LIMIT 1
    ) attempt
), scoped_attempts(attempt_id) AS (
    (
        SELECT latest.id FROM latest
        JOIN job_execution_histories e ON e.id = latest.execution_id AND e.status <> 'SUCCESS'
        UNION
        SELECT a.id FROM expected target
        JOIN atomic_work_attempts a ON a.work_id = target.work_id
        JOIN job_execution_histories e ON e.id = a.execution_id AND e.status IN ('PENDING', 'RUNNING')
        WHERE EXISTS (
            SELECT 1 FROM atomic_work_request_members member
            JOIN atomic_work_requests request ON request.id = member.request_id
            WHERE member.attempt_id = a.id AND member.is_target
              AND request.mode = 'BACKFILL' AND request.state = 'PREPARED'
        )
    )
    UNION
    SELECT dependency.upstream_attempt_id
    FROM scoped_attempts scope
    JOIN atomic_work_dependencies dependency ON dependency.attempt_id = scope.attempt_id
)
SELECT a.id AS attempt_id, e.meta_json->>'workKey' AS work_key, j.job_type,
       CASE j.job_type
           WHEN 'SYNC_STOCK_PRICE' THEN 'Ingestor'
           WHEN 'SYNC_SYMBOLS' THEN 'Ingestor'
           WHEN 'SYNC_INDICATORS' THEN 'Analyzer'
           WHEN 'SYNC_SIGNALS' THEN 'Analyzer'
           ELSE 'Unknown'
       END AS worker,
       CASE
           WHEN e.status IN ('FAILED', 'ERROR', 'BLOCKED', 'CANCELLED') THEN initcap(e.status)
           WHEN o.status = 'BLOCKED' THEN 'Outbox blocked'
           WHEN e.status = 'RUNNING' AND e.meta_json->>'workerStarted' = 'true' THEN 'Running'
           WHEN o.published_at IS NOT NULL THEN 'Waiting for worker receipt'
           WHEN upstream.job_type IS NOT NULL THEN 'Waiting upstream'
           WHEN o.available_at > statement_timestamp() THEN 'Waiting for retry'
           ELSE 'Waiting for dispatch'
       END AS stage,
       upstream.job_type AS upstream_job_type,
       coalesce(e.finished_at, CASE WHEN e.meta_json->>'workerStarted' = 'true' THEN e.started_at END,
           o.published_at, a.created_at) AS since,
       owner.request_id
FROM scoped_attempts scope
JOIN atomic_work_attempts a ON a.id = scope.attempt_id
JOIN job_execution_histories e ON e.id = a.execution_id AND e.status <> 'SUCCESS'
JOIN job_definitions j ON j.id = e.job_id
LEFT JOIN scheduler_outbox_messages o ON o.execution_id = e.id AND o.message_index = 0
LEFT JOIN LATERAL (
    SELECT definition.job_type
    FROM atomic_work_dependencies dependency
    JOIN atomic_work_attempts attempt ON attempt.id = dependency.upstream_attempt_id
    JOIN job_execution_histories history ON history.id = attempt.execution_id
    JOIN job_definitions definition ON definition.id = history.job_id
    WHERE dependency.attempt_id = a.id AND history.status <> 'SUCCESS'
    ORDER BY (history.status IN ('FAILED', 'ERROR', 'BLOCKED')) DESC, attempt.created_at, attempt.id
    LIMIT 1
) upstream ON true
JOIN LATERAL (
    SELECT request.id AS request_id
    FROM atomic_work_request_members member
    JOIN atomic_work_requests request ON request.id = member.request_id
    WHERE member.attempt_id = a.id AND request.mode = 'BACKFILL'
    ORDER BY (request.state = 'PREPARED') DESC, request.created_at DESC, request.id
    LIMIT 1
) owner ON true
ORDER BY (e.status IN ('PENDING', 'RUNNING')) DESC, since DESC, a.id
LIMIT 41
