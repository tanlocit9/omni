"""Materialize an approved one-session Market Structure row for Parquet."""

from dataclasses import asdict
from datetime import UTC, date
from json import dumps

import pandas as pd

from app.market_structure.publication_worker import (
    ApprovedMarketStructureInput,
    evaluate_publication_candidate,
)

MARKET_STRUCTURE_DATASET = "market-structure"


def build_publication_frame(
    current: ApprovedMarketStructureInput, prior: ApprovedMarketStructureInput
) -> pd.DataFrame | None:
    """Materialize one exact-date row from the two explicitly approved EOD roles."""
    if len(current.approved_eod_versions) != 1 or len(prior.approved_eod_versions) != 1:
        return None

    current_version = current.approved_eod_versions[0]
    prior_version = prior.approved_eod_versions[0]
    partition = current_version.exchange.lower(), current_version.code.lower()
    if partition != (prior_version.exchange.lower(), prior_version.code.lower()):
        return None

    candidate = evaluate_publication_candidate(current, prior)
    if (
        candidate is None
        or (candidate.exchange.lower(), candidate.code.lower()) != partition
        or candidate.eod_data_version != current_version.data_version
        or set(candidate.input_versions) != {current_version, prior_version}
    ):
        return None

    observations = dumps(
        [asdict(observation) for observation in candidate.observations],
        default=date.isoformat,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    prior_at = prior.run.research_input.cutoff.as_of_at.astimezone(UTC)
    exchange, code = partition
    return pd.DataFrame(
        {
            "date": [candidate.date],
            "as_of_at": pd.array([candidate.as_of_at], dtype="datetime64[us, UTC]"),
            "prior_as_of_at": pd.array([prior_at], dtype="datetime64[us, UTC]"),
            "instrument_id": [candidate.instrument_id],
            "listing_id": [candidate.listing_id],
            "exchange": [exchange],
            "code": [code],
            "eod_data_version": [current_version.data_version],
            "prior_eod_data_version": [prior_version.data_version],
            "price_basis": [candidate.price_basis.value],
            "currency": [candidate.currency],
            "units_per_price": [candidate.units_per_price],
            "adjustment_vintage": [candidate.adjustment_vintage],
            "open": [float(candidate.open)],
            "high": [float(candidate.high)],
            "low": [float(candidate.low)],
            "close": [float(candidate.close)],
            "schema_version": [candidate.schema_version],
            "rule_version": [candidate.rule_version],
            "observations_json": [observations],
        }
    )
