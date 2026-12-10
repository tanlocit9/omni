-- Run after every Platform symbol writer has been upgraded or stopped.
-- This data migration is outside Flyway so it can run separately from startup.
WITH retired_keys (names) AS (
    VALUES (ARRAY[
        'companyName', 'sectorTaxonomy', 'sectorLevel',
        'sourceSectorCode', 'classificationUpdatedAt'
    ])
)
UPDATE symbols
SET meta_json = symbols.meta_json - retired_keys.names
FROM retired_keys
WHERE jsonb_typeof(symbols.meta_json) = 'object'
  AND jsonb_exists_any(symbols.meta_json, retired_keys.names);
