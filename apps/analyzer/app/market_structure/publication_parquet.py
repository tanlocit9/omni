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
    if (
        not current.approved_eod_versions
        or not prior.approved_eod_versions
        or len(set(prior.approved_eod_versions)) != len(prior.approved_eod_versions)
        or any(
            len(version.covered_dates) != 1
            for version in prior.approved_eod_versions[1:]
        )
        or not set(current.approved_eod_versions[1:])
        <= set(prior.approved_eod_versions)
    ):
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
        or set(candidate.input_versions)
        != {*current.approved_eod_versions, *prior.approved_eod_versions}
    ):
        return None

    observations = dumps(
        [
            {
                key: value
                for key, value in asdict(observation).items()
                if value is not None
                or key not in {"toward_zone", "previous_session_date"}
            }
            for observation in candidate.observations
        ],
        default=date.isoformat,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    prior_at = prior.run.research_input.cutoff.as_of_at.astimezone(UTC)
    exchange, code = partition
    result = pd.DataFrame(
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
    if len(current.approved_eod_versions) > 1:
        previous_bar = prior.run.research_input.visible_bars[-1]
        result["eod_history_mode"] = "PREVIOUS_SNAPSHOT"
        result["previous_session_date"] = previous_bar.business_date.isoformat()
    if len(prior.approved_eod_versions) > 1:
        result["correction_eod_data_versions"] = dumps(
            sorted(
                {version.data_version for version in prior.approved_eod_versions[1:]}
            )
        )
    return result
