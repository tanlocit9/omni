-- Run after Flyway as the Calendar owner, with psql -v ON_ERROR_STOP=1.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL statement_timeout = '60s';
SET LOCAL lock_timeout = '2s';

SELECT backfill_calendar.refresh_snapshot(true);
COMMIT;
