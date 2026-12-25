WITH selected_executions AS (
    SELECT DISTINCT
        a.execution_id,
        j.job_type,
        o.dependency_reason

    FROM atomic_work_requests r

    JOIN atomic_work_request_members m
        ON m.request_id = r.id

    JOIN atomic_work_attempts a
        ON a.id = m.attempt_id

    JOIN job_execution_histories h
        ON h.id = a.execution_id

    JOIN job_definitions j
        ON j.id = h.job_id

    LEFT JOIN scheduler_outbox_messages o
        ON o.execution_id = a.execution_id

    WHERE r.created_at >= '2026-11-20 12:14:40+00'
      AND r.created_at <  '2026-11-20 12:15:15+00'
),

outputs AS (
    SELECT
        e.execution_id,
        e.job_type,
        e.dependency_reason,
        c.generation,
        c.storage_policy,
        output.value AS logical_output

    FROM selected_executions e

    JOIN output_completion_contracts c
        ON c.execution_id = e.execution_id

    CROSS JOIN LATERAL
        jsonb_array_elements(
            c.required_outputs
        ) AS output(value)
)

SELECT
    job_type,
    storage_policy,
    logical_output,

    COUNT(DISTINCT execution_id)
        AS total_executions,

    COUNT(DISTINCT execution_id) FILTER (
        WHERE dependency_reason::text
              LIKE '%OUTPUT_WRITE_WAITING%'
    ) AS waiting_executions,

    ROUND(
        100.0 * COUNT(DISTINCT execution_id)
            FILTER (
                WHERE dependency_reason::text
                      LIKE '%OUTPUT_WRITE_WAITING%'
            )
        / NULLIF(
            COUNT(DISTINCT execution_id),
            0
        ),
        2
    ) AS waiting_pct,

    MIN(generation) AS first_generation,
    MAX(generation) AS last_generation

FROM outputs

GROUP BY
    job_type,
    storage_policy,
    logical_output

ORDER BY
    waiting_executions DESC,
    total_executions DESC;
