-- Online snapshot extension. Each sampled attempt contributes at most once per group.
WITH sample AS MATERIALIZED (
    SELECT a.id, a.execution_id, a.created_at, j.job_type, e.status
    FROM atomic_work_attempts a
    JOIN job_execution_histories e ON e.id=a.execution_id
    JOIN job_definitions j ON j.id=e.job_id
    WHERE a.id IN (SELECT value::uuid FROM jsonb_array_elements_text(:sample::jsonb))
), messages AS MATERIALIZED (
    SELECT s.id, o.status, o.published_at, o.available_at, o.claim_until,
           CASE WHEN o.dependency_reason IS JSON OBJECT
                THEN o.dependency_reason::json->>'code' END AS reason
    FROM sample s JOIN scheduler_outbox_messages o ON o.execution_id=s.execution_id
), waits AS MATERIALIZED (
    SELECT id, reason, bool_or(status='PENDING') AS pending,
           bool_or(status='PENDING' AND available_at>statement_timestamp()
                   AND (claim_until IS NULL OR claim_until<=statement_timestamp())) AS delayed
    FROM messages
    WHERE reason IN ('OUTPUT_WRITE_WAITING','UPSTREAM_IDENTITY_NOT_READY',
                     'INPUT_PARTITIONS_UNRESOLVED','INPUT_DATE_NOT_COVERED','DEPENDENCY_WAITING')
    GROUP BY id, reason
), reasons AS (
    SELECT reason, count(*) AS executions, count(*) FILTER (WHERE pending) AS pending,
           count(*) FILTER (WHERE delayed) AS delayed
    FROM waits GROUP BY reason
), writers AS (
    SELECT DISTINCT s.id, output, w.id IS NOT NULL AS waited, coalesce(w.pending,false) AS pending
    FROM sample s JOIN output_completion_contracts c ON c.execution_id=s.execution_id
    CROSS JOIN LATERAL jsonb_array_elements(c.required_outputs) AS r(output)
    LEFT JOIN waits w ON w.id=s.id AND w.reason='OUTPUT_WRITE_WAITING'
), outputs AS (
    SELECT output, count(*) AS writers, count(*) FILTER (WHERE waited) AS waiting,
           count(*) FILTER (WHERE pending) AS pending
    FROM writers GROUP BY output HAVING bool_or(waited) OR count(*)>1
), ranked AS (
    SELECT output->>'dataset' AS dataset, left((output->'partition')::text,240) AS partition,
           writers, waiting, pending
    FROM outputs ORDER BY pending DESC,waiting DESC,writers DESC,output LIMIT 20
), timings AS (
    SELECT s.job_type AS job, s.id, m.ack,
           extract(epoch FROM m.ack-s.created_at)*1000 AS elapsed,
           CASE WHEN u.missing=0 AND u.last_end IS NOT NULL THEN
               extract(epoch FROM m.ack-greatest(s.created_at,u.last_end))*1000 END AS residual
    FROM sample s
    LEFT JOIN (SELECT id,min(published_at) AS ack FROM messages
               WHERE status='PUBLISHED' GROUP BY id) m ON m.id=s.id
    CROSS JOIN LATERAL (
        SELECT max(h.finished_at) AS last_end, count(*)-count(h.finished_at) AS missing
        FROM atomic_work_dependencies d JOIN atomic_work_attempts a ON a.id=d.upstream_attempt_id
        JOIN job_execution_histories h ON h.id=a.execution_id WHERE d.attempt_id=s.id
    ) u
), latency AS (
    SELECT job,count(*) AS executions,count(*) FILTER (WHERE elapsed>=0) AS measured,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY elapsed) FILTER (WHERE elapsed>=0) AS median,
           percentile_cont(0.95) WITHIN GROUP (ORDER BY elapsed) FILTER (WHERE elapsed>=0) AS p95,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY residual) FILTER (WHERE residual>=0) AS upstream
    FROM timings GROUP BY job
)
SELECT jsonb_build_object(
    'executions',(SELECT count(*) FROM sample),
    'waiting',(SELECT count(DISTINCT id) FROM waits),
    'pending',(SELECT count(DISTINCT id) FROM waits WHERE pending),
    'outputCount',(SELECT count(*) FROM outputs),
    'outputs',coalesce((SELECT jsonb_agg(r ORDER BY pending DESC,waiting DESC,writers DESC,dataset,partition) FROM ranked r),'[]'::jsonb),
    'reasons',coalesce((SELECT jsonb_agg(r ORDER BY pending DESC,executions DESC,reason) FROM reasons r),'[]'::jsonb),
    'latency',coalesce((SELECT jsonb_agg(l ORDER BY p95 DESC NULLS LAST,job) FROM latency l),'[]'::jsonb)
)::text
