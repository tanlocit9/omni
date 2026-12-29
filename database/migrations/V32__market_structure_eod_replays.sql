-- One durable candidate per corrected EOD attempt and previously admitted target EOD.
CREATE TABLE market_structure_eod_replays (
    correction_attempt_id UUID NOT NULL REFERENCES eod_ready_observations(atomic_attempt_id),
    target_attempt_id UUID NOT NULL REFERENCES market_structure_eod_admissions(atomic_attempt_id),
    target_date DATE NOT NULL,
    admitted_at TIMESTAMPTZ,
    PRIMARY KEY (correction_attempt_id, target_attempt_id),
    CHECK (correction_attempt_id <> target_attempt_id)
);

CREATE INDEX idx_market_structure_eod_replays_pending
    ON market_structure_eod_replays(target_date, correction_attempt_id, target_attempt_id)
    WHERE admitted_at IS NULL;
