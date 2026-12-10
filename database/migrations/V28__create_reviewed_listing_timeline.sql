CREATE TABLE listing_security (
    security_id UUID PRIMARY KEY,
    isin TEXT NOT NULL UNIQUE CHECK (isin ~ '^[A-Z]{2}[A-Z0-9]{9}[0-9]$')
);

CREATE TABLE security_listing (
    listing_id UUID PRIMARY KEY,
    security_id UUID NOT NULL REFERENCES listing_security (security_id),
    exchange TEXT NOT NULL CHECK (exchange IN ('HOSE', 'HNX', 'UPCOM')),
    code TEXT NOT NULL CHECK (code ~ '^[A-Z0-9_]{1,32}$'),
    UNIQUE (listing_id, security_id)
);

CREATE INDEX security_listing_exchange_code_idx ON security_listing (exchange, code);

CREATE TABLE listing_import_event (
    event_id UUID PRIMARY KEY,
    security_id UUID NOT NULL REFERENCES listing_security (security_id),
    event_digest TEXT NOT NULL CHECK (event_digest ~ '^[0-9a-f]{64}$'),
    revision BIGINT NOT NULL UNIQUE CHECK (revision > 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    evidence_kind TEXT NOT NULL CHECK (evidence_kind IN ('DIRECTORY', 'TRANSFER', 'EXCHANGE_NOTICE')),
    source_url TEXT NOT NULL,
    notice_id TEXT,
    observed_on DATE CHECK (observed_on IS NULL OR isfinite(observed_on)),
    effective_on DATE CHECK (effective_on IS NULL OR isfinite(effective_on)),
    retrieved_at TIMESTAMPTZ NOT NULL,
    source_digest TEXT NOT NULL CHECK (source_digest ~ '^[0-9a-f]{64}$'),
    raw_payload TEXT NOT NULL,
    UNIQUE (event_id, security_id)
);

-- Date coverage and revision visibility use half-open intervals. The listing ID
-- may be absent when exchange evidence establishes no trade between listings.
CREATE TABLE listing_day_fact (
    fact_id UUID PRIMARY KEY,
    security_id UUID NOT NULL REFERENCES listing_security (security_id),
    listing_id UUID,
    kind TEXT NOT NULL CHECK (kind IN ('LISTED', 'NO_TRADE')),
    starts_on DATE NOT NULL,
    ends_before DATE NOT NULL,
    evidence_event_id UUID NOT NULL,
    introduced_revision BIGINT NOT NULL REFERENCES listing_import_event (revision),
    retired_revision BIGINT REFERENCES listing_import_event (revision),
    FOREIGN KEY (listing_id, security_id) REFERENCES security_listing (listing_id, security_id),
    FOREIGN KEY (evidence_event_id, security_id) REFERENCES listing_import_event (event_id, security_id),
    CHECK ((kind = 'LISTED') = (listing_id IS NOT NULL)),
    CHECK (isfinite(starts_on) AND isfinite(ends_before) AND starts_on < ends_before),
    CHECK (retired_revision IS NULL OR introduced_revision < retired_revision)
);

CREATE INDEX listing_day_fact_active_security_idx
    ON listing_day_fact (security_id, starts_on, ends_before) WHERE retired_revision IS NULL;
CREATE INDEX listing_day_fact_active_listing_idx
    ON listing_day_fact (listing_id, starts_on, ends_before) WHERE retired_revision IS NULL;
CREATE INDEX listing_day_fact_revision_lookup_idx
    ON listing_day_fact (security_id, introduced_revision, starts_on);
