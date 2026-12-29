-- First observation of a committed EOD READY attempt.
CREATE TABLE eod_ready_observations (
    atomic_attempt_id UUID PRIMARY KEY REFERENCES atomic_work_attempts(id),
    observed_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_eod_ready_observations_observed_at ON eod_ready_observations(observed_at, atomic_attempt_id);

CREATE TABLE market_structure_eod_admissions (
    atomic_attempt_id UUID PRIMARY KEY REFERENCES eod_ready_observations(atomic_attempt_id),
    admitted_at TIMESTAMPTZ NOT NULL
);
