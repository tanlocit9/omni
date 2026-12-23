from dataclasses import replace
from datetime import date, timedelta
from hashlib import sha256

import pytest

from app.market_structure.contract import FixtureManifest, ResearchCutoff, ResearchInput
from app.market_structure.models import (
    EodBar,
    EodVersion,
    Observation,
    Ohlc,
    PriceBasis,
    Session,
    SessionState,
    Swing,
    SwingDirection,
)
from app.market_structure.offline_runner import run_offline
from app.market_structure.volatility import Volatility, calculate_volatility
from app.market_structure.zones import (
    ZoneKind,
    ZoneParameters,
    ZoneStatus,
    _build_zones,
    build_price_zones,
)
from tests.ms_fixtures import HNX, INSTRUMENT, at
from tests.test_ms_swing_selection import benchmark_fixture

START = date(2031, 3, 1)


def day(index: int) -> date:
    return START + timedelta(days=index)


def research_with_ranges(
    *ranges: tuple[float, float, float] | SessionState,
) -> ResearchInput:
    version = EodVersion(
        HNX.exchange,
        HNX.code,
        "zone-fixture-eod",
        frozenset(day(i) for i in range(len(ranges))),
        at(START, 8),
        "adjusted-v1",
        "VND",
        1,
    )
    rows = []
    for index, item in enumerate(ranges):
        date_seen = day(index)
        close_at = at(date_seen, 16)
        state = item if isinstance(item, SessionState) else SessionState.VALID_BAR
        session = Session(date_seen, state, HNX, close_at, close_at)
        bar = None
        if not isinstance(item, SessionState):
            low, high, close = item
            bar = EodBar(
                HNX, date_seen, version, close_at, Ohlc(close, high, low, close)
            )
        rows.append(Observation(session, state, bar))
    last_day = day(len(rows) - 1)
    return ResearchInput(
        FixtureManifest("zones", "v1", "calendar-v1", "listing-v1", "0" * 64),
        INSTRUMENT,
        ResearchCutoff(last_day, at(last_day, 20)),
        (version,),
        tuple(rows),
    )


def pivot(
    research: ResearchInput,
    index: int,
    price: float,
    direction: SwingDirection = SwingDirection.LOW,
    confirmed: int = 1,
) -> Swing:
    return Swing(
        direction,
        price,
        PriceBasis.ADJUSTED,
        day(index),
        day(confirmed),
        at(day(confirmed), 16),
        "confirmed-pivots-v1",
        "k=2",
        research.eod_versions,
    )


def fixed_atr(research: ResearchInput, atr: float = 4) -> tuple[Volatility, ...]:
    return tuple(replace(row, atr_14=atr) for row in calculate_volatility(research))


def test_public_builder_consumes_confirmed_pivots_and_warmed_atr() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    early = run_offline(fixture, manifest, cutoffs[12]).research_input
    assert build_price_zones(early) == ()

    final = run_offline(fixture, manifest, cutoffs[-1]).research_input
    zones = build_price_zones(final)
    assert {zone.kind for zone in zones} == {ZoneKind.SUPPORT, ZoneKind.RESISTANCE}
    assert all(zone.zone_low < zone.zone_center < zone.zone_high for zone in zones)
    assert all(zone.reference_version in zone.source_versions for zone in zones)
    assert all(
        (swing.rule_version, swing.parameter_version) == ("confirmed-pivots-v1", "k=2")
        for zone in zones
        for swing in zone.pivots
    )
    assert all(
        zone.first_touch_date is None
        or zone.first_touch_date > zone.pivots[0].confirmed_date
        for zone in zones
    )
    cutoff = cutoffs[20]
    trimmed = replace(
        fixture,
        bars=tuple(bar for bar in fixture.bars if bar.known_at <= cutoff.as_of_at),
    )
    trimmed_manifest = replace(
        manifest, content_sha256=sha256(trimmed.canonical_bytes()).hexdigest()
    )
    assert build_price_zones(run_offline(fixture, manifest, cutoff).research_input) == (
        build_price_zones(run_offline(trimmed, trimmed_manifest, cutoff).research_input)
    )


def test_support_counts_touch_episodes_rebound_and_adverse_close() -> None:
    contact = (99, 104, 102)
    research = research_with_ranges(
        contact,
        contact,
        contact,
        SessionState.CONFIRMED_NO_TRADE,
        contact,
        (104, 107, 106),
        contact,
        SessionState.MISSING_EOD,
        contact,
        (96, 100, 97),
        contact,
    )
    (zone,) = _build_zones(
        research, (pivot(research, 0, 100),), fixed_atr(research), ZoneParameters()
    )
    assert (zone.zone_low, zone.zone_center, zone.zone_high) == (98, 100, 102)
    assert (zone.touch_count, zone.first_touch_date, zone.last_touch_date) == (
        3,
        day(2),
        day(8),
    )
    assert zone.mean_rebound_atr == 1
    assert (zone.status, zone.status_date) == (ZoneStatus.BROKEN, day(9))


def test_resistance_expiry_counts_observed_bars_only() -> None:
    contact = (96, 102, 98)
    away = (93, 97, 94)
    research = research_with_ranges(
        contact, contact, contact, away, SessionState.CLOSED, away, contact
    )
    (zone,) = _build_zones(
        research,
        (pivot(research, 0, 100, SwingDirection.HIGH),),
        fixed_atr(research),
        ZoneParameters(expire_after_bars=2),
    )
    assert zone.kind == ZoneKind.RESISTANCE
    assert (zone.touch_count, zone.bars_since_touch, zone.mean_rebound_atr) == (1, 2, 1)
    assert (zone.status, zone.status_date) == (ZoneStatus.EXPIRED, day(5))


def test_overlapping_zones_keep_bounds_and_choose_first_on_tie() -> None:
    research = research_with_ranges(*((99, 107, 105),) * 4)
    first = pivot(research, 0, 100, confirmed=3)
    second = pivot(research, 1, 104, confirmed=3)
    tied = pivot(research, 2, 102, confirmed=3)
    resistance = pivot(research, 2, 102, SwingDirection.HIGH, confirmed=3)
    swings = (first, second, tied, resistance)
    metrics = fixed_atr(research, 6)
    zones = _build_zones(research, swings, metrics, ZoneParameters())
    assert zones == _build_zones(research, swings[::-1], metrics, ZoneParameters())
    support, other, opposite = zones
    assert (support.zone_low, support.zone_high, support.pivots) == (
        97,
        103,
        (first, tied),
    )
    assert (other.zone_low, other.zone_high, other.pivots) == (101, 107, (second,))
    assert (opposite.kind, opposite.pivots) == (ZoneKind.RESISTANCE, (resistance,))


def test_delayed_seed_ignores_previous_contacts_and_rejects_unavailable_atr() -> None:
    research = research_with_ranges(*((99, 104, 100),) * 5)
    seed = pivot(research, 0, 100)
    metrics = fixed_atr(research)
    delayed = replace(metrics[0], available_at=at(day(3), 16))
    (zone,) = _build_zones(research, (seed,), (delayed, *metrics[1:]), ZoneParameters())
    assert zone.available_at == at(day(3), 16)
    assert (zone.touch_count, zone.first_touch_date) == (1, day(4))
    for unavailable in (
        replace(delayed, atr_14=0),
        replace(delayed, atr_14=None),
        replace(delayed, available_at=at(day(4), 21)),
    ):
        assert (
            _build_zones(
                research, (seed,), (unavailable, *metrics[1:]), ZoneParameters()
            )
            == ()
        )
    assert (
        _build_zones(
            research, (replace(seed, confirmed_at=None),), metrics, ZoneParameters()
        )
        == ()
    )


def test_adjustment_basis_change_cannot_invalidate_or_join_earlier_zone() -> None:
    research = research_with_ranges(*((99, 104, 100),) * 3, (49, 52, 50), (49, 52, 50))
    new_version = replace(
        research.eod_versions[0],
        data_version="rebased",
        adjustment_vintage="adjusted-v2",
    )
    research = replace(
        research,
        observations=(
            *research.observations[:3],
            *(
                replace(row, bar=replace(row.bar, version=new_version))
                for row in research.observations[3:]
            ),
        ),
    )
    old_seed = pivot(research, 0, 100)
    new_seed = replace(
        pivot(research, 3, 100, confirmed=4), source_versions=(new_version,)
    )
    old_zone, new_zone = _build_zones(
        research, (old_seed, new_seed), fixed_atr(research), ZoneParameters()
    )
    assert (old_zone.status, old_zone.last_touch_date) == (ZoneStatus.ACTIVE, day(2))
    assert old_zone.source_versions == research.eod_versions
    assert new_zone.reference_version == new_version


def test_late_touch_cannot_rewrite_the_last_observed_episode() -> None:
    contact = (99, 104, 100)
    research = research_with_ranges(contact, contact, contact, (105, 107, 106), contact)
    delayed = research.observations[2]
    assert delayed.bar is not None
    research = replace(
        research,
        observations=(
            *research.observations[:2],
            replace(delayed, bar=replace(delayed.bar, known_at=at(day(4), 18))),
            *research.observations[3:],
        ),
    )
    (zone,) = _build_zones(
        research, (pivot(research, 0, 100),), fixed_atr(research), ZoneParameters()
    )
    assert (zone.touch_count, zone.first_touch_date, zone.mean_rebound_atr) == (
        1,
        day(4),
        None,
    )


@pytest.mark.parametrize("width, expiry", [(0, 20), (float("nan"), 20), (0.5, 0)])
def test_parameter_bounds(width: float, expiry: int) -> None:
    with pytest.raises(ValueError):
        ZoneParameters(width, expiry)
