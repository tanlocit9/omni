WITH sample AS (
    SELECT id,state FROM atomic_work_requests
    ORDER BY created_at DESC,id DESC LIMIT 30
), quality AS (
    SELECT s.id AS request_id,s.state AS request_state,h.status AS execution_status,
           h.started_at,h.finished_at,
           CASE
               WHEN h.id IS NULL THEN 'MISSING_EXECUTION'
               WHEN h.started_at IS NULL AND h.finished_at IS NULL THEN 'NOT_STARTED'
               WHEN h.started_at IS NULL THEN 'FINISHED_WITHOUT_START'
               WHEN h.finished_at IS NULL THEN 'UNFINISHED'
               WHEN h.finished_at<h.started_at THEN 'NEGATIVE_DURATION'
               WHEN h.finished_at>statement_timestamp() THEN 'FUTURE_TIMESTAMP'
               WHEN h.finished_at=h.started_at THEN 'ZERO_DURATION'
               WHEN h.meta_json->>'durationMs' IS NULL THEN 'MISSING_WORKER_DURATION'
               ELSE 'VALID_TIMESTAMPS'
           END AS quality
    FROM sample s
    JOIN atomic_work_request_members m ON m.request_id=s.id
    LEFT JOIN atomic_work_attempts a ON a.id=m.attempt_id
    LEFT JOIN job_execution_histories h ON h.id=a.execution_id
)
SELECT request_id,request_state,execution_status,quality,count(*) AS total_members,
       min(started_at) AS first_started_at,max(finished_at) AS last_finished_at
FROM quality
GROUP BY request_id,request_state,execution_status,quality
ORDER BY total_members DESC,request_id;
