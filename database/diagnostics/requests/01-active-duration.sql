WITH params AS (
    SELECT
        NULL::uuid AS target_id,
        statement_timestamp() AS observed
),

-- 1. Lấy 30 request gần nhất
requests AS (
    SELECT
        r.id,
        r.state,
        r.created_at,
        e.started_at AS lo,
        COALESCE(e.finished_at, p.observed) AS hi,
        p.observed
    FROM atomic_work_requests r
    CROSS JOIN params p
    LEFT JOIN job_execution_histories e
        ON e.id = r.execution_id
    WHERE p.target_id IS NULL
       OR r.id = p.target_id
    ORDER BY r.created_at DESC, r.id DESC
    LIMIT 30
),

-- 2. Lấy execution history của từng member
members AS (
    SELECT
        r.*,
        m.attempt_id,
        h.id AS execution_id,
        h.status,
        h.started_at AS s,
        h.finished_at AS f,

        CASE
            WHEN h.meta_json ->> 'durationMs'
                 ~ '^[0-9]{1,19}$'
            THEN (h.meta_json ->> 'durationMs')::numeric
        END AS worker_ms

    FROM requests r
    JOIN atomic_work_request_members m
        ON m.request_id = r.id
    LEFT JOIN atomic_work_attempts a
        ON a.id = m.attempt_id
    LEFT JOIN job_execution_histories h
        ON h.id = a.execution_id
),

-- 3. Kiểm tra chất lượng dữ liệu
checked AS (
    SELECT
        *,
        CASE
            WHEN execution_id IS NULL
                THEN 'missing_execution'

            WHEN f IS NULL
                THEN 'open_or_missing_finish'

            WHEN s IS NULL
              OR f < s
              OR f > observed
                THEN 'invalid_time'

            WHEN lo IS NULL
              OR hi < lo
              OR hi > observed
                THEN 'invalid_root'

            WHEN worker_ms IS NULL
                THEN 'missing_worker_duration'

            WHEN ABS(
                EXTRACT(EPOCH FROM (f - s)) * 1000
                - worker_ms
            ) > 1
                THEN 'duration_mismatch'

            WHEN f <= lo OR s >= hi
                THEN 'outside_request'

            WHEN f = s
                THEN 'zero_length'

            ELSE 'usable'
        END AS quality

    FROM members
),

-- 4. Thống kê dữ liệu và hợp các khoảng chạy song song
stats AS (
    SELECT
        id,

        COUNT(*) AS members,

        COUNT(*) FILTER (
            WHERE quality = 'usable'
        ) AS usable,

        COUNT(*) FILTER (
            WHERE quality = 'open_or_missing_finish'
        ) AS open_or_missing_finish,

        COUNT(*) FILTER (
            WHERE quality = 'missing_worker_duration'
        ) AS missing_worker_duration,

        COUNT(*) FILTER (
            WHERE quality = 'duration_mismatch'
        ) AS duration_mismatch,

        COUNT(*) FILTER (
            WHERE quality IN (
                'invalid_time',
                'invalid_root',
                'missing_execution'
            )
        ) AS invalid,

        COUNT(*) FILTER (
            WHERE quality IN (
                'outside_request',
                'zero_length'
            )
        ) AS outside_or_zero,

        MAX(f - s) FILTER (
            WHERE quality = 'usable'
        ) AS longest_execution,

        -- Hợp các khoảng thời gian để tránh tính trùng
        -- khi nhiều worker chạy song song
        RANGE_AGG(
            TSTZRANGE(
                GREATEST(s, lo),
                LEAST(f, hi),
                '[)'
            )
        ) FILTER (
            WHERE quality = 'usable'
        ) AS spans

    FROM checked
    GROUP BY id
)

-- 5. Kết quả cuối cùng
SELECT
    r.id AS request_id,
    r.state,
    r.created_at,

    -- Elapsed hiện tại của Omni
    CASE
        WHEN r.hi BETWEEN r.lo AND r.observed
        THEN r.hi - r.lo
    END AS elapsed,

    -- Thống kê member
    COALESCE(t.members, 0) AS members,
    COALESCE(t.usable, 0) AS usable,

    ROUND(
        100.0 * t.usable / NULLIF(t.members, 0),
        1
    ) AS usable_pct,

    -- Chất lượng dữ liệu
    t.open_or_missing_finish,
    t.missing_worker_duration,
    t.duration_mismatch,
    t.invalid,
    t.outside_or_zero,

    -- Execution dài nhất
    t.longest_execution,

    -- Active duration ước tính
    d.recorded_duration,

    -- Khoảng gián đoạn lớn nhất
    d.largest_internal_gap,

    -- Thời gian chưa được giải thích bởi execution hợp lệ
    CASE
        WHEN r.hi BETWEEN r.lo AND r.observed
        THEN (r.hi - r.lo) - d.recorded_duration
    END AS unaccounted_duration,

    -- Tỷ lệ thời gian xử lý đã ghi nhận
    ROUND(
        100.0
        * EXTRACT(EPOCH FROM d.recorded_duration)
        / NULLIF(
            EXTRACT(EPOCH FROM (r.hi - r.lo)),
            0
        ),
        2
    ) AS recorded_duration_pct,

    -- Đánh giá độ đầy đủ dữ liệu
    CASE
        WHEN r.lo IS NULL
          OR r.hi < r.lo
          OR r.hi > r.observed
            THEN 'INVALID_ROOT'

        WHEN t.id IS NULL
            THEN 'NO_MEMBERS'

        WHEN t.usable = 0
            THEN 'NO_USABLE_INTERVAL'

        WHEN t.usable < t.members
            THEN 'PARTIAL'

        ELSE 'ALL_INTERVALS_PRESENT'
    END AS coverage

FROM requests r

LEFT JOIN stats t
    ON t.id = r.id

CROSS JOIN LATERAL (
    SELECT
        SUM(b - a) AS recorded_duration,
        MAX(a - prev_end) AS largest_internal_gap
    FROM (
        SELECT
            LOWER(x) AS a,
            UPPER(x) AS b,
            LAG(UPPER(x)) OVER (
                ORDER BY LOWER(x)
            ) AS prev_end
        FROM UNNEST(t.spans) AS u(x)
    ) gaps
) d

ORDER BY r.created_at DESC, r.id DESC;
