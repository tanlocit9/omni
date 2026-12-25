from dataclasses import replace

import pytest

from app.entry_setups.early_alerts import AlertStatus, evaluate_early_alerts
from app.entry_setups.models import SetupStatus
from app.market_structure.models import Ohlc, PriceBasis, SessionState
from app.market_structure.offline_runner import run_offline
from app.market_structure.publication import build_publication_row
from app.market_structure.snapshot import build_structure_snapshot
from tests.ms_fixtures import at
from tests.test_ms_benchmark import repin
from tests.test_ms_swing_selection import benchmark_fixture


def _data(index, *, reprice=None):
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    version = replace(fixture.versions[0], data_version="sha256:" + "a" * 64)
    bars = tuple(
        replace(
            bar,
            version=version,
            adjusted=Ohlc(reprice, reprice + 1, reprice - 1, reprice)
            if reprice is not None and i == index
            else bar.adjusted,
        )
        for i, bar in enumerate(fixture.bars)
    )
    fixture = replace(fixture, versions=(version,), bars=bars)
    manifest = repin(manifest, fixture)
    cutoff = cutoffs[index]
    return (
        evaluate_early_alerts(fixture, manifest, cutoff),
        build_structure_snapshot(run_offline(fixture, manifest, cutoff)),
        fixture.versions,
    )


@pytest.mark.parametrize(
    ("index", "close", "state", "side"),
    [
        (20, None, "APPROACHING", "RESISTANCE"),
        (22, None, "APPROACHING", "SUPPORT"),
        (23, None, "TOUCHED_THIS_SESSION", "SUPPORT"),
        (23, 70, "BREAK", "SUPPORT"),
        (25, 130, "BREAK", "RESISTANCE"),
    ],
)
def test_serializes_exact_eod_and_zone_evidence(index, close, state, side):
    frame, snapshot, versions = _data(index, reprice=close)
    frame = replace(frame, setup_status=SetupStatus.INSUFFICIENT_DATA)
    row = build_publication_row(frame, snapshot, approved_eod_versions=versions)
    assert row is not None and snapshot.cutoff_bar is not None
    bar = snapshot.cutoff_bar
    assert (row.date, row.instrument_id, row.listing_id) == (
        bar.business_date,
        bar.listing.instrument_id,
        bar.listing.listing_id,
    )
    assert row.as_of_at == snapshot.cutoff.as_of_at
    assert (row.open, row.high, row.low, row.close) == (
        bar.adjusted.open,
        bar.adjusted.high,
        bar.adjusted.low,
        bar.adjusted.close,
    )
    assert (row.eod_data_version, row.input_versions) == (
        bar.version.data_version,
        versions,
    )
    assert (row.price_basis, row.currency, row.units_per_price) == (
        PriceBasis.ADJUSTED,
        bar.version.currency,
        bar.version.units_per_price,
    )
    observation = next(item for item in row.observations if item.state == state)
    assert observation.side == side and observation.reason
    if state == "BREAK":
        assert observation.distance_atr is None and observation.zone_id is None
    elif state == "TOUCHED_THIS_SESSION":
        assert observation.distance_atr == 0
    else:
        assert observation.distance_atr > 0


def test_valid_empty_retains_keyed_ohlc_and_warmup_or_nontrading_do_not_publish():
    frame, snapshot, versions = _data(16)
    row = build_publication_row(frame, snapshot, approved_eod_versions=versions)
    assert row is not None and row.observations == ()
    assert row.close > 0 and row.date == snapshot.cutoff.as_of_date
    for state in (
        SessionState.MISSING_EOD,
        SessionState.CONFIRMED_NO_TRADE,
        SessionState.CLOSED,
    ):
        invalid = replace(frame, session_state=state)
        assert (
            build_publication_row(invalid, snapshot, approved_eod_versions=versions)
            is None
        )
    unavailable, snapshot, versions = _data(5)
    assert unavailable.status == AlertStatus.ATR_UNAVAILABLE
    assert (
        build_publication_row(unavailable, snapshot, approved_eod_versions=versions)
        is None
    )


def test_empty_evaluation_keeps_independent_prior_version_and_requires_approval():
    frame, snapshot, versions = _data(16)
    current = versions[0]
    prior = replace(current, data_version="sha256:" + "b" * 64)
    row = build_publication_row(
        frame,
        snapshot,
        approved_eod_versions=(prior, current),
        prior_eod_versions=(prior,),
    )
    assert row is not None and row.observations == ()
    assert row.eod_data_version == current.data_version
    assert row.input_versions == (current, prior)
    assert (
        build_publication_row(
            frame, snapshot, approved_eod_versions=versions, prior_eod_versions=(prior,)
        )
        is None
    )


def test_preserves_all_zones_and_orders_them_independent_of_iteration():
    frame, snapshot, versions = _data(25)
    assert len(frame.alerts) == 2
    first = replace(frame.alerts[0], touched_this_session=False, toward_zone=False)
    frame = replace(frame, alerts=(first, frame.alerts[1]))
    row = build_publication_row(frame, snapshot, approved_eod_versions=versions)
    shuffled = replace(frame, alerts=(frame.alerts[1], first, first))
    assert row is not None
    assert row == build_publication_row(
        shuffled, snapshot, approved_eod_versions=versions
    )
    assert {item.state for item in row.observations} == {
        "NEAR_ZONE",
        "TOUCHED_THIS_SESSION",
    }
    assert {item.zone_id for item in row.observations} == {
        alert.zone_id for alert in frame.alerts
    }


def test_missing_eod_proof_and_incompatible_or_future_observations_fail_closed():
    frame, snapshot, versions = _data(22)
    alert = frame.alerts[0]
    bar = snapshot.cutoff_bar
    assert bar is not None and snapshot.cutoff_volatility is not None
    for candidate, snapshot_candidate, proofs in (
        (frame, snapshot, ()),
        (frame, replace(snapshot, cutoff_bar=None), versions),
        (frame, replace(snapshot, cutoff_volatility=None), versions),
        (replace(frame, bars=frame.bars[:-1]), snapshot, versions),
        (replace(frame, bars=(*frame.bars, bar)), snapshot, versions),
        (
            replace(frame, alerts=(replace(alert, distance_atr=float("nan")),)),
            snapshot,
            versions,
        ),
        (
            replace(
                frame, alerts=(replace(alert, zone=replace(alert.zone, pivots=())),)
            ),
            snapshot,
            versions,
        ),
        (
            replace(
                frame,
                alerts=(
                    replace(
                        alert,
                        zone=replace(
                            alert.zone, available_at=at(bar.business_date, 19)
                        ),
                    ),
                ),
            ),
            snapshot,
            versions,
        ),
    ):
        assert (
            build_publication_row(
                candidate, snapshot_candidate, approved_eod_versions=proofs
            )
            is None
        )
