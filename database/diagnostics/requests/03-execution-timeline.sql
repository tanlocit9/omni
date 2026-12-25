WITH timeline AS (
    SELECT
        r.id AS request_id,
        root.started_at AS accepted_at,
        root.finished_at AS request_finished_at,

        a.id AS attempt_id,
        h.id AS execution_id,
        j.job_type,

        h.started_at AS worker_started_at,
        h.finished_at AS worker_finished_at,

        o.published_at,
        o.available_at,
        o.dependency_reason,

        upstream.last_upstream_end

    FROM atomic_work_requests r

    JOIN job_execution_histories root
        ON root.id = r.execution_id

    JOIN atomic_work_request_members m
        ON m.request_id = r.id

    JOIN atomic_work_attempts a
        ON a.id = m.attempt_id

    JOIN job_execution_histories h
        ON h.id = a.execution_id

    JOIN job_definitions j
        ON j.id = h.job_id

    LEFT JOIN scheduler_outbox_messages o
        ON o.execution_id = h.id

    LEFT JOIN LATERAL (
        SELECT
            MAX(e.finished_at) AS last_upstream_end
        FROM atomic_work_dependencies d

        JOIN atomic_work_attempts u
            ON u.id = d.upstream_attempt_id

        JOIN job_execution_histories e
            ON e.id = u.execution_id

        WHERE d.attempt_id = a.id
    ) upstream ON TRUE

    WHERE r.created_at >= '2026-11-20 12:14:40+00'
      AND r.created_at <  '2026-11-20 12:15:15+00'
)

SELECT
    request_id,
    job_type,
    execution_id,

    accepted_at,
    last_upstream_end,
    available_at,
    published_at,
    worker_started_at,
    worker_finished_at,

    dependency_reason,

    -- Thời gian từ khi upstream kết thúc
    -- hoặc request được tiếp nhận tới publish
    published_at
        - GREATEST(
            accepted_at,
            last_upstream_end
        ) AS before_publish,

    -- Khoảng cách giữa Kafka ACK và worker start
    worker_started_at
        - published_at AS publish_to_worker,

    -- Thời gian worker thực thi
    worker_finished_at
        - worker_started_at AS worker_duration,

    -- Thời gian từ member cuối hoàn thành
    -- tới khi request được đóng
    request_finished_at
        - MAX(worker_finished_at) OVER (
            PARTITION BY request_id
        ) AS reconciliation_delay

FROM timeline

ORDER BY
    accepted_at,
    worker_started_at;
