-- Review only. Stop Platform and back up listing metadata before executing.
-- Drops the four tables in the four-table V28; indexes are dropped with their tables.
-- Keep Flyway history intact. A retained environment needs a coordinated forward migration or restore.
-- For an earlier V28 draft, use reviewed_listing in place of security_listing.
-- For the six-table draft, also review the two optional drops below.

BEGIN;
DROP TABLE listing_day_fact;
DROP TABLE listing_import_event;
DROP TABLE security_listing;
DROP TABLE listing_security;
-- DROP TABLE listing_revision;
-- DROP TABLE listing_write_gate;
COMMIT;
