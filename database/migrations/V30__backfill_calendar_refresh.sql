-- Both callers wrap this in a bounded REPEATABLE READ transaction.
CREATE FUNCTION backfill_calendar.refresh_snapshot(force boolean)
RETURNS text
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $calendar$
DECLARE
    populated boolean;
    source_revision bigint;
BEGIN
    IF NOT pg_try_advisory_xact_lock(hashtext('backfill_calendar.ready')) THEN
        RETURN 'BUSY';
    END IF;

    SELECT relispopulated INTO STRICT populated
    FROM pg_class WHERE oid = 'backfill_calendar.ready'::regclass;
    SELECT revision INTO STRICT source_revision FROM public.output_ready_revision WHERE id = 1;

    IF populated AND NOT force AND EXISTS (
        SELECT 1 FROM backfill_calendar.snapshot
        WHERE singleton AND ready_revision = source_revision
    ) THEN
        RETURN 'CURRENT';
    END IF;

    IF populated THEN
        REFRESH MATERIALIZED VIEW CONCURRENTLY backfill_calendar.ready;
    ELSE
        REFRESH MATERIALIZED VIEW backfill_calendar.ready;
    END IF;

    INSERT INTO backfill_calendar.snapshot (singleton, captured_at, ready_revision)
    VALUES (true, transaction_timestamp(), source_revision)
    ON CONFLICT (singleton) DO UPDATE
    SET captured_at = EXCLUDED.captured_at,
        ready_revision = EXCLUDED.ready_revision;

    RETURN CASE WHEN populated THEN 'REFRESHED' ELSE 'INITIALIZED' END;
END
$calendar$;

REVOKE EXECUTE ON FUNCTION backfill_calendar.refresh_snapshot(boolean) FROM PUBLIC;
