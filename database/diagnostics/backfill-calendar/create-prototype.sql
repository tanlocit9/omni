-- Historical local prototype, kept for migration-adoption fixtures.
-- For current setup, apply Flyway V29 and run refresh-prototype.sql separately.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL statement_timeout = '60s';
SET LOCAL lock_timeout = '2s';
CREATE SCHEMA backfill_calendar;

CREATE MATERIALIZED VIEW backfill_calendar.ready AS
WITH current_proofs AS MATERIALIZED (
    SELECT atomic_work_id, atomic_attempt_id, execution_id, business_date,
           dataset, partition_values, data_version
    FROM output_work_ready_catalog
    WHERE dataset IN ('eod', 'indicators', 'signals')
), historical_proofs AS MATERIALIZED (
    SELECT r.atomic_work_id, r.atomic_attempt_id, r.execution_id,
           (r.payload->>'businessDate')::date AS business_date,
           o.dataset, o.partition_values, o.data_version
    FROM output_work_ready_history h
    JOIN output_registrations r USING (registration_id)
    JOIN output_registration_outputs o USING (registration_id, output_index)
    JOIN output_completion_contracts c
        ON c.execution_id = r.execution_id AND c.atomic_attempt_id = r.atomic_attempt_id
    JOIN atomic_work_attempts a
        ON a.id = r.atomic_attempt_id AND a.execution_id = r.execution_id
        AND a.work_id = r.atomic_work_id
    JOIN job_execution_histories e ON e.id = r.execution_id AND e.status = 'SUCCESS'
    WHERE c.storage_policy = 'VERSIONED'
      AND o.dataset IN ('eod', 'indicators')
      AND o.payload->>'storageVersionId' IS NOT NULL
      AND NOT EXISTS (
          SELECT 1 FROM output_attempt_timeouts t WHERE t.execution_id = r.execution_id
      )
      AND NOT EXISTS (
          SELECT 1 FROM current_proofs p
          WHERE p.atomic_attempt_id = r.atomic_attempt_id AND p.dataset = o.dataset
            AND p.partition_values = o.partition_values
      )
), input_proofs AS MATERIALIZED (
    SELECT * FROM current_proofs WHERE dataset IN ('eod', 'indicators')
    UNION ALL
    SELECT * FROM historical_proofs
), targets AS MATERIALIZED (
    SELECT DISTINCT p.atomic_work_id, p.atomic_attempt_id, p.execution_id, p.business_date,
           j.job_type, e.meta_json->>'workKey' AS work_key,
           e.meta_json->'approvedInputs' AS approvals
    FROM current_proofs p
    JOIN job_execution_histories e ON e.id = p.execution_id AND e.status = 'SUCCESS'
    JOIN job_definitions j ON j.id = e.job_id
    JOIN output_completion_contracts c ON c.execution_id = p.execution_id
        AND c.atomic_attempt_id = p.atomic_attempt_id
    WHERE (p.dataset = 'indicators' AND j.job_type = 'SYNC_INDICATORS'
           OR p.dataset = 'signals' AND j.job_type = 'SYNC_SIGNALS')
      AND jsonb_array_length(c.required_outputs) > 0
      AND NOT EXISTS (
          SELECT 1 FROM jsonb_array_elements(c.required_outputs) req
          WHERE NOT EXISTS (
              SELECT 1 FROM current_proofs proof
              WHERE proof.atomic_work_id = p.atomic_work_id
                AND proof.atomic_attempt_id = p.atomic_attempt_id
                AND proof.dataset = req->>'dataset' AND proof.partition_values = req->'partition'
          )
      )
), first_edges AS MATERIALIZED (
    SELECT t.atomic_work_id, t.atomic_attempt_id, t.business_date, approval.value
    FROM targets t
    CROSS JOIN LATERAL jsonb_array_elements(
        CASE WHEN jsonb_typeof(t.approvals) = 'array' THEN t.approvals ELSE '[]'::jsonb END
    ) approval
    WHERE approval.value->>'dataset' IN ('eod', 'indicators')
), eod_edges AS MATERIALIZED (
    SELECT atomic_work_id, atomic_attempt_id, business_date, value
    FROM first_edges WHERE value->>'dataset' = 'eod'
    UNION ALL
    SELECT f.atomic_work_id, f.atomic_attempt_id, f.business_date, approval.value
    FROM first_edges f
    LEFT JOIN input_proofs p
        ON p.atomic_attempt_id::text = f.value->>'atomicAttemptId'
        AND p.atomic_work_id = f.value->>'atomicWorkId' AND p.business_date = f.business_date
        AND p.dataset = 'indicators' AND p.partition_values = f.value->'partition'
        AND p.data_version = f.value->>'dataVersion'
    LEFT JOIN job_execution_histories e ON e.id = p.execution_id
    LEFT JOIN LATERAL jsonb_array_elements(
        CASE WHEN jsonb_typeof(e.meta_json->'approvedInputs') = 'array'
            THEN e.meta_json->'approvedInputs' ELSE '[]'::jsonb END
    ) approval ON approval.value->>'dataset' = 'eod'
    WHERE f.value->>'dataset' = 'indicators'
), eod_policies AS MATERIALIZED (
    SELECT p.*, CASE
        WHEN parent.meta_json->>'dispatchDataPolicy' = 'REFRESH' THEN 'REFRESH'
        WHEN parent.meta_json ? 'dispatchDataPolicy' THEN NULL
        WHEN message.payload::jsonb #>> '{metadata,backfillPolicy,dataPolicy}' IN ('PREFER_EXISTING', 'REFRESH')
            THEN message.payload::jsonb #>> '{metadata,backfillPolicy,dataPolicy}'
        END AS policy
    FROM input_proofs p
    JOIN atomic_work_attempts a ON a.id = p.atomic_attempt_id
    JOIN job_execution_histories parent ON parent.id = a.parent_execution_id
    JOIN scheduler_outbox_messages message ON message.execution_id = p.execution_id
        AND message.message_index = 0 AND message.status = 'PUBLISHED'
    WHERE p.dataset = 'eod'
), policy_summary AS (
    SELECT f.atomic_work_id, f.atomic_attempt_id, bool_or(p.policy IS NULL) AS unknown,
           count(DISTINCT p.policy) AS modes, min(p.policy) AS policy
    FROM eod_edges f
    LEFT JOIN eod_policies p
        ON p.atomic_attempt_id::text = f.value->>'atomicAttemptId'
        AND p.atomic_work_id = f.value->>'atomicWorkId' AND p.business_date = f.business_date
        AND p.partition_values = f.value->'partition' AND p.data_version = f.value->>'dataVersion'
    GROUP BY f.atomic_work_id, f.atomic_attempt_id
)
SELECT t.atomic_work_id, t.atomic_attempt_id, t.execution_id, t.business_date, t.job_type, t.work_key,
       CASE WHEN coalesce(s.unknown, true) THEN 'UNKNOWN'
            WHEN s.modes > 1 THEN 'MIXED'
            ELSE s.policy END AS policy
FROM targets t
LEFT JOIN policy_summary s USING (atomic_work_id, atomic_attempt_id)
WHERE NOT EXISTS (
    SELECT 1 FROM targets conflict
    WHERE conflict.atomic_work_id = t.atomic_work_id
      AND conflict.atomic_attempt_id <> t.atomic_attempt_id
);

CREATE UNIQUE INDEX backfill_calendar_ready_work ON backfill_calendar.ready (atomic_work_id);
CREATE INDEX backfill_calendar_ready_month ON backfill_calendar.ready (job_type, business_date, work_key);
CREATE TABLE backfill_calendar.snapshot (
    singleton boolean PRIMARY KEY CHECK (singleton),
    captured_at timestamptz NOT NULL,
    ready_revision bigint
);
INSERT INTO backfill_calendar.snapshot
SELECT true, transaction_timestamp(), revision FROM output_ready_revision WHERE id = 1;
ANALYZE backfill_calendar.ready;
COMMIT;
