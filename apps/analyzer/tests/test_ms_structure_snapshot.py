from dataclasses import replace
from datetime import timedelta
from hashlib import sha256

import pytest

from app.market_structure.classification import classify_structure
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import Ohlc, SessionState
from app.market_structure.offline_runner import run_offline
from app.market_structure.snapshot import _nearest_zone, build_structure_snapshot
from app.market_structure.zones import (
    PriceZone,
    ZoneKind,
    ZoneStatus,
    build_price_zones,
)
from tests.ms_fixtures import at
from tests.test_ms_swing_selection import benchmark_fixture


@pytest.mark.parametrize("scenario", ["turns", "plateau", "gap", "late"])
def test_snapshot_replays_all_pinned_cutoffs_without_future_rewriting(
    scenario: str,
) -> None:
    fixture, manifest, cutoffs = benchmark_fixture(scenario)
    for cutoff in cutoffs:
        run = run_offline(fixture, manifest, cutoff)
        snapshot = build_structure_snapshot(run)
        assert snapshot == build_structure_snapshot(run)
        assert (snapshot.run_id, snapshot.version) == (
            run.run_id,
            "market-structure-snapshot-v1",
        )
        assert snapshot.cutoff == snapshot.classification.cutoff == cutoff
        assert snapshot.classification == classify_structure(run.research_input)
        assert snapshot.zones == build_price_zones(run.research_input)
        assert set(snapshot.source_versions) <= set(run.research_input.eod_versions)
        assert all(swing.confirmed_at <= cutoff.as_of_at for swing in snapshot.swings)
        assert all(zone.available_at <= cutoff.as_of_at for zone in snapshot.zones)

        prefix = replace(
            fixture,
            bars=tuple(
                bar
                for bar in fixture.bars
                if cutoff.includes(bar.business_date, bar.known_at)
            ),
        )
        prefix_manifest = replace(
            manifest, content_sha256=sha256(prefix.canonical_bytes()).hexdigest()
        )
        replay = build_structure_snapshot(run_offline(prefix, prefix_manifest, cutoff))
        assert snapshot == replace(replay, run_id=snapshot.run_id)


def test_exact_cutoff_has_no_fallback_on_awaiting_missing_or_nontrading_session() -> (
    None
):
    fixture, manifest, cutoffs = benchmark_fixture("gap")
    day = cutoffs[-1].as_of_date
    absent = cutoffs[0].as_of_date - timedelta(days=1)
    scenarios = (
        (ResearchCutoff(day, at(day, 15)), SessionState.AWAITING_EOD),
        (cutoffs[17], SessionState.MISSING_EOD),
        (cutoffs[15], SessionState.CONFIRMED_NO_TRADE),
        (ResearchCutoff(absent, at(absent, 20)), SessionState.MISSING_EOD),
    )
    for cutoff, expected in scenarios:
        snapshot = build_structure_snapshot(run_offline(fixture, manifest, cutoff))
        assert snapshot.cutoff_session_state == expected
        assert snapshot.cutoff_bar is None and snapshot.cutoff_volatility is None
        assert snapshot.nearest_support is None and snapshot.nearest_resistance is None


def test_public_snapshot_uses_exact_close_atr_and_version() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    early = build_structure_snapshot(run_offline(fixture, manifest, cutoffs[12]))
    assert early.cutoff_bar is not None and early.cutoff_volatility is not None
    assert early.cutoff_volatility.atr_14 is None
    assert early.nearest_support is None and early.nearest_resistance is None

    snapshot = build_structure_snapshot(run_offline(fixture, manifest, cutoffs[-1]))
    assert snapshot.cutoff_session_state == SessionState.VALID_BAR
    assert snapshot.cutoff_bar is not None and snapshot.cutoff_volatility is not None
    assert snapshot.cutoff_bar.business_date == snapshot.cutoff.as_of_date
    assert snapshot.cutoff_volatility.business_date == snapshot.cutoff.as_of_date
    assert snapshot.cutoff_bar.version in snapshot.source_versions
    assert snapshot.nearest_support is not None and snapshot.cutoff_volatility.atr_14
    assert snapshot.nearest_support.distance_atr == pytest.approx(
        (snapshot.cutoff_bar.adjusted.close - snapshot.nearest_support.zone.zone_high)
        / snapshot.cutoff_volatility.atr_14
    )


def test_distance_filters_broken_expired_wrong_side_and_incompatible_basis() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    snapshot = build_structure_snapshot(run_offline(fixture, manifest, cutoffs[-1]))
    assert snapshot.cutoff_bar is not None
    bar = replace(snapshot.cutoff_bar, adjusted=Ohlc(100, 100, 100, 100))
    template = snapshot.zones[0]

    def zone(low: float, high: float, kind: ZoneKind = ZoneKind.SUPPORT) -> PriceZone:
        return replace(
            template,
            zone_low=low,
            zone_high=high,
            zone_center=(low + high) / 2,
            kind=kind,
            reference_version=bar.version,
            status=ZoneStatus.ACTIVE,
        )

    support = zone(94, 98)
    resistance = zone(104, 106, ZoneKind.RESISTANCE)
    invalid_basis = replace(bar.version, adjustment_vintage="different-adjustment")
    zones = (
        zone(90, 93),
        zone(101, 103),
        zone(93, 97, ZoneKind.RESISTANCE),
        replace(zone(99, 101), reference_version=invalid_basis),
        replace(zone(98, 101), status=ZoneStatus.BROKEN),
        replace(zone(99, 101, ZoneKind.RESISTANCE), status=ZoneStatus.EXPIRED),
        support,
        resistance,
    )
    nearest_support = _nearest_zone(zones, bar, 4, ZoneKind.SUPPORT)
    nearest_resistance = _nearest_zone(zones, bar, 4, ZoneKind.RESISTANCE)
    assert nearest_support and (nearest_support.zone, nearest_support.distance_atr) == (
        support,
        0.5,
    )
    assert nearest_resistance and (
        nearest_resistance.zone,
        nearest_resistance.distance_atr,
    ) == (
        resistance,
        1,
    )
    assert _nearest_zone(zones, bar, 0, ZoneKind.SUPPORT) is None

    overlapping = zone(99, 102)
    contained = _nearest_zone((*zones, overlapping), bar, 4, ZoneKind.SUPPORT)
    assert contained and (contained.zone, contained.distance_atr) == (overlapping, 0)
    contained = _nearest_zone(
        (replace(overlapping, kind=ZoneKind.RESISTANCE),), bar, 4, ZoneKind.RESISTANCE
    )
    assert contained and contained.distance_atr == 0

    older = replace(
        overlapping, available_at=overlapping.available_at - timedelta(days=1)
    )
    assert _nearest_zone(
        (older, overlapping), bar, 4, ZoneKind.SUPPORT
    ) == _nearest_zone((overlapping, older), bar, 4, ZoneKind.SUPPORT)
    nearest = _nearest_zone((overlapping, older), bar, 4, ZoneKind.SUPPORT)
    assert nearest and nearest.zone == older
