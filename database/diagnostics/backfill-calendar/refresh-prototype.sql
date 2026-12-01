-- Run as the prototype owner with psql -v ON_ERROR_STOP=1.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL statement_timeout = '60s';
SET LOCAL lock_timeout = '2s';

SELECT pg_try_advisory_xact_lock(hashtext('backfill_calendar.ready')) AS acquired \gset
\if :acquired
    REFRESH MATERIALIZED VIEW CONCURRENTLY backfill_calendar.ready;
    UPDATE backfill_calendar.snapshot
    SET captured_at = transaction_timestamp(),
        ready_revision = (SELECT revision FROM output_ready_revision WHERE id = 1)
    WHERE singleton;
    COMMIT;
\else
    \echo Backfill Calendar refresh already running.
    ROLLBACK;
\endif
