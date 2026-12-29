from dataclasses import replace
from json import loads

import pandas as pd
from py_common.storage.parquet import ParquetCodec

from app.market_structure import publication_parquet
from app.market_structure.models import Ohlc
from app.market_structure.publication_parquet import build_publication_frame
from app.market_structure.publication_worker import evaluate_publication_candidate
from tests.test_ms_publication_worker import _bound_pair, _with_research


def test_exact_current_and_prior_version_roles_round_trip_as_one_row():
    current, prior = _bound_pair("turns", 22)
    current_version = current.approved_eod_versions[0]
    prior_version = replace(
        prior.approved_eod_versions[0], data_version="sha256:" + "b" * 64
    )
    observations = prior.run.research_input.observations
    prior = _with_research(
        replace(prior, approved_eod_versions=(prior_version,)),
        eod_versions=(prior_version,),
        observations=tuple(
            replace(item, bar=replace(item.bar, version=prior_version))
            if item.bar is not None
            else item
            for item in observations
        ),
    )

    frame = build_publication_frame(current, prior)
    assert frame is not None and len(frame) == 1
    assert len(frame[["listing_id", "date"]].drop_duplicates()) == 1
    decoded = ParquetCodec.decode(ParquetCodec.encode(frame))
    pd.testing.assert_frame_equal(decoded, frame)
    row = decoded.iloc[0]
    cutoff = current.run.research_input.cutoff
    bar = current.run.research_input.require_cutoff_bar()
    assert (row["listing_id"], row["date"]) == (
        bar.listing.listing_id,
        cutoff.as_of_date,
    )
    assert (row["exchange"], row["code"]) == (
        bar.listing.exchange.lower(),
        bar.listing.code.lower(),
    )
    assert row["eod_data_version"] == current_version.data_version
    assert row["prior_eod_data_version"] == prior_version.data_version
    assert row["as_of_at"] == cutoff.as_of_at
    assert row["prior_as_of_at"] == prior.run.research_input.cutoff.as_of_at
    assert (row["open"], row["high"], row["low"], row["close"]) == (
        bar.adjusted.open,
        bar.adjusted.high,
        bar.adjusted.low,
        bar.adjusted.close,
    )
    assert row["rule_version"] == "ZONE_APPROACH_V1"
    assert row["price_basis"] == "ADJUSTED" and row["units_per_price"] > 0
    assert loads(row["observations_json"])[0]["state"] == "APPROACHING"
    assert ParquetCodec.encode(frame) == ParquetCodec.encode(
        build_publication_frame(current, prior)
    )


def test_valid_empty_is_an_ordinary_parquet_row_and_not_an_empty_write():
    frame = build_publication_frame(*_bound_pair("turns", 14))
    assert frame is not None
    decoded = ParquetCodec.decode(ParquetCodec.encode(frame))
    assert len(decoded) == 1
    row = decoded.iloc[0]
    assert row["observations_json"] == "[]"
    assert row["high"] >= row["close"] > 0


def test_contact_zero_and_break_null_survive_json_inside_parquet():
    current, prior = _bound_pair("turns", 23)
    contact = build_publication_frame(current, prior)
    assert contact is not None
    decoded = ParquetCodec.decode(ParquetCodec.encode(contact))
    observations = loads(decoded.iloc[0]["observations_json"])
    assert any(
        item["state"] == "TOUCHED_THIS_SESSION" and item["distance_atr"] == 0
        for item in observations
    )

    history = current.run.research_input.observations
    last = history[-1]
    assert last.bar is not None
    low = replace(last, bar=replace(last.bar, adjusted=Ohlc(70, 71, 69, 70)))
    broken = build_publication_frame(
        _with_research(current, observations=(*history[:-1], low)), prior
    )
    assert broken is not None
    decoded = ParquetCodec.decode(ParquetCodec.encode(broken))
    observations = loads(decoded.iloc[0]["observations_json"])
    assert any(
        item["state"] == "BREAK"
        and item["distance_atr"] is None
        and item["previous_session_date"]
        == prior.run.research_input.visible_bars[-1].business_date.isoformat()
        for item in observations
    )
    assert list(broken.dtypes) == list(contact.dtypes)


def test_roles_and_materialized_lineage_fail_closed(monkeypatch):
    current, prior = _bound_pair("turns", 22)
    version = prior.approved_eod_versions[0]
    assert (
        build_publication_frame(current, replace(prior, approved_eod_versions=()))
        is None
    )
    assert (
        build_publication_frame(
            current, replace(prior, approved_eod_versions=(version, version))
        )
        is None
    )
    other = replace(version, exchange="another")
    assert (
        build_publication_frame(current, replace(prior, approved_eod_versions=(other,)))
        is None
    )
    assert build_publication_frame(*_bound_pair("gap", 17)) is None

    ready = evaluate_publication_candidate(current, prior)
    assert ready is not None
    extra = replace(version, data_version="sha256:" + "c" * 64)
    for mismatched in (
        replace(ready, exchange="another"),
        replace(ready, eod_data_version=extra.data_version),
        replace(ready, input_versions=(*ready.input_versions, extra)),
    ):
        monkeypatch.setattr(
            publication_parquet,
            "evaluate_publication_candidate",
            lambda *_, row=mismatched: row,
        )
        assert build_publication_frame(current, prior) is None
