from dataclasses import replace

import pytest

from app.entry_setups import early_alerts
from app.entry_setups.alert_timing import ZoneTimingStatus
from app.entry_setups.early_alerts import (
    AlertStatus,
    ZoneObservation,
    evaluate_early_alerts,
    replay_early_alerts,
)
from app.entry_setups.models import SetupStatus
from app.market_structure.models import Ohlc, SessionState
from app.market_structure.zones import ZoneKind
from tests.test_ms_benchmark import benchmark_cohort, repin
from tests.test_ms_swing_selection import benchmark_fixture


def test_prior_support_episode_replays_to_the_touch_without_a_new_id():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    approaching, reached = replay_early_alerts(fixture, manifest, cutoffs[22:24])
    early, hit = approaching.alerts[0], reached.alerts[0]
    assert early.zone.kind == hit.zone.kind == ZoneKind.SUPPORT
    assert early.zone.available_at < approaching.cutoff.as_of_at
    assert (
        0 < early.distance_atr <= 0.5
        and early.timing.status == ZoneTimingStatus.ESTIMATED
    )
    assert hit.distance_atr == 0 and hit.timing.central_sessions == 0
    assert early.toward_zone and hit.toward_zone
    assert early.observation == ZoneObservation.APPROACHING
    assert hit.observation == ZoneObservation.TOUCHED_THIS_SESSION
    assert hit.episode_id == early.episode_id
    assert reached == replay_early_alerts(fixture, manifest, cutoffs[22:24])[-1]
    assert early.source_versions == fixture.versions
    assert approaching.setup_status == SetupStatus.NO_SETUP


def test_resistance_alert_and_confirmation_are_separate_events():
    fixture, manifest, cutoffs = benchmark_cohort()
    before, *_, confirmation = replay_early_alerts(fixture, manifest, cutoffs[24:27])
    assert before.alerts[0].zone.kind == ZoneKind.SUPPORT
    assert before.setup_status == SetupStatus.NO_SETUP
    assert confirmation.setup_status == SetupStatus.CONFIRMED
    assert before.confirmed_support_zone is None
    assert confirmation.confirmed_support_zone is not None
    assert (
        confirmation.confirmed_support_zone.pivots[0] == before.alerts[0].zone.pivots[0]
    )
    resistance = evaluate_early_alerts(fixture, manifest, cutoffs[21])
    assert resistance.alerts[0].zone.kind == ZoneKind.RESISTANCE
    assert resistance.alerts[0].timing.status == ZoneTimingStatus.REACHED


def repriced_fixture(index, close):
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    bars = list(fixture.bars)
    bars[index] = replace(
        bars[index], adjusted=Ohlc(close, close + 1, close - 1, close)
    )
    changed = replace(fixture, bars=tuple(bars))
    return changed, repin(manifest, changed), cutoffs


@pytest.mark.parametrize(
    ("index", "close", "side"),
    [(23, 70, ZoneKind.SUPPORT), (25, 130, ZoneKind.RESISTANCE)],
)
def test_close_through_far_edge_records_break_not_retreat_or_proximity(
    index, close, side
):
    fixture, manifest, cutoffs = repriced_fixture(index, close)
    frame = evaluate_early_alerts(fixture, manifest, cutoffs[index])
    zone = next(zone for zone in frame.breaks if zone.kind == side)
    bars = list(fixture.bars)
    price = bars[index].adjusted
    # The breaking bar also reaches the prior band exactly intraday.
    price = (
        replace(price, high=zone.zone_low)
        if side == ZoneKind.SUPPORT
        else replace(price, low=zone.zone_high)
    )
    bars[index] = replace(bars[index], adjusted=price)
    changed = replace(fixture, bars=tuple(bars))
    frame = evaluate_early_alerts(changed, repin(manifest, changed), cutoffs[index])
    assert side in {zone.kind for zone in frame.breaks}
    assert all(alert.zone.kind != side for alert in frame.alerts)
    assert all(move.zone.kind != side for move in frame.departures)


@pytest.mark.parametrize(
    ("index", "side", "touched"),
    [(21, ZoneKind.RESISTANCE, False), (24, ZoneKind.SUPPORT, True)],
)
def test_retreat_records_actual_contact_separately_from_break(index, side, touched):
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    frame = evaluate_early_alerts(fixture, manifest, cutoffs[index])
    assert (side, touched) in {
        (move.zone.kind, move.touched) for move in frame.departures
    }
    assert all(zone.kind != side for zone in frame.breaks)


def test_support_retreat_before_contact_and_rejection_after_contact():
    fixture, manifest, cutoffs = repriced_fixture(23, 97)
    near = evaluate_early_alerts(fixture, manifest, cutoffs[23])
    assert (ZoneKind.SUPPORT, False) in {
        (move.zone.kind, move.touched) for move in near.departures
    }

    fixture, manifest, cutoffs = benchmark_cohort()
    hit = evaluate_early_alerts(fixture, manifest, cutoffs[22])
    assert (ZoneKind.RESISTANCE, True) in {
        (move.zone.kind, move.touched) for move in hit.departures
    }


def test_missing_cutoff_and_warmup_remain_unavailable():
    fixture, manifest, cutoffs = benchmark_fixture("gap")
    missing = evaluate_early_alerts(fixture, manifest, cutoffs[17])
    assert missing.status == AlertStatus.EOD_UNAVAILABLE
    assert missing.session_state == SessionState.MISSING_EOD
    warmup = evaluate_early_alerts(fixture, manifest, cutoffs[3])
    assert warmup.status == AlertStatus.ATR_UNAVAILABLE
    assert warmup.session_state == SessionState.VALID_BAR
    with pytest.raises(ValueError, match="strictly increasing"):
        replay_early_alerts(fixture, manifest, cutoffs[17:19][::-1])


@pytest.mark.parametrize(("gap", "present"), [(0.99, True), (1, True), (1.01, False)])
def test_approach_proximity_includes_exactly_half_atr(monkeypatch, gap, present):
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    cutoff = cutoffs[22]
    frame = evaluate_early_alerts(fixture, manifest, cutoff)
    edge = next(
        alert.zone.zone_high
        for alert in frame.alerts
        if alert.zone.kind == ZoneKind.SUPPORT
    )
    fixture, manifest, _ = repriced_fixture(22, edge + gap)
    original_snapshot = early_alerts.build_structure_snapshot

    def fixed_atr(run):
        snapshot = original_snapshot(run)
        if snapshot.cutoff != cutoff:
            return snapshot
        assert snapshot.cutoff_volatility is not None
        return replace(
            snapshot, cutoff_volatility=replace(snapshot.cutoff_volatility, atr_14=2)
        )

    monkeypatch.setattr(early_alerts, "build_structure_snapshot", fixed_atr)
    replay = replay_early_alerts(fixture, manifest, (cutoff,))
    support = [
        alert for alert in replay[0].alerts if alert.zone.kind == ZoneKind.SUPPORT
    ]
    assert bool(support) == present
    if present:
        assert support[0].toward_zone
        assert support[0].distance_atr == pytest.approx(gap / 2)
        assert support[0].observation == ZoneObservation.TOUCHED_THIS_SESSION
        assert support[0].timing.central_sessions == 0


@pytest.mark.parametrize(("index", "close"), [(23, 96), (23, 96.25), (24, 92)])
def test_flat_retreating_or_already_inside_price_cannot_open_episode(index, close):
    fixture, manifest, cutoffs = repriced_fixture(index, close)
    candidate = evaluate_early_alerts(fixture, manifest, cutoffs[index])
    support = next(
        alert for alert in candidate.alerts if alert.zone.kind == ZoneKind.SUPPORT
    )
    assert not support.toward_zone
    (replayed,) = replay_early_alerts(fixture, manifest, (cutoffs[index],))
    assert all(alert.zone.kind != ZoneKind.SUPPORT for alert in replayed.alerts)


def test_existing_episode_remains_displayed_while_retreat_stays_near():
    fixture, manifest, cutoffs = repriced_fixture(23, 96.25)
    approach, retreat = replay_early_alerts(fixture, manifest, cutoffs[22:24])
    previous = next(
        alert for alert in approach.alerts if alert.zone.kind == ZoneKind.SUPPORT
    )
    current = next(
        alert for alert in retreat.alerts if alert.zone.kind == ZoneKind.SUPPORT
    )
    assert previous.toward_zone and not current.toward_zone
    assert not current.touched_this_session
    assert current.observation == ZoneObservation.NEAR_ZONE
    assert current.episode_id == previous.episode_id
    assert current.episode_start == previous.episode_start
    assert current.distance_atr > previous.distance_atr
    assert any(move.zone.kind == ZoneKind.SUPPORT for move in retreat.departures)


def test_known_closed_date_preserves_prior_observed_episode():
    fixture, manifest, cutoffs = repriced_fixture(24, 96.25)
    closed = cutoffs[23].as_of_date
    fixture = replace(
        fixture,
        bars=tuple(bar for bar in fixture.bars if bar.business_date != closed),
        calendar=tuple(
            replace(row, expected_eod_at=None)
            if row.request.business_date == closed
            else row
            for row in fixture.calendar
        ),
    )
    approach, skipped, retreat = replay_early_alerts(
        fixture, repin(manifest, fixture), cutoffs[22:25]
    )
    assert skipped.session_state == SessionState.CLOSED and not skipped.alerts
    previous = next(
        alert for alert in approach.alerts if alert.zone.kind == ZoneKind.SUPPORT
    )
    current = next(
        alert for alert in retreat.alerts if alert.zone.kind == ZoneKind.SUPPORT
    )
    assert not current.toward_zone and current.episode_id == previous.episode_id


@pytest.mark.parametrize("side", [ZoneKind.SUPPORT, ZoneKind.RESISTANCE])
def test_wick_at_facing_edge_reports_reached_with_positive_close_distance(side):
    if side == ZoneKind.SUPPORT:
        fixture, manifest, cutoffs = benchmark_cohort()
        index = 24
    else:
        fixture, manifest, cutoffs = benchmark_fixture("turns")
        index = 25
    cutoff = cutoffs[index]
    initial = evaluate_early_alerts(fixture, manifest, cutoff)
    zone = next(
        alert.zone
        for alert in initial.alerts
        if alert.zone.kind == side and alert.distance_atr > 0
    )
    bars = list(fixture.bars)
    price = bars[index].adjusted
    price = (
        replace(price, low=zone.zone_high)
        if side == ZoneKind.SUPPORT
        else replace(price, high=zone.zone_low)
    )
    bars[index] = replace(bars[index], adjusted=price)
    changed = replace(fixture, bars=tuple(bars))

    (frame,) = replay_early_alerts(changed, repin(manifest, changed), (cutoff,))
    hit = next(
        alert for alert in frame.alerts if alert.zone.pivots[0] == zone.pivots[0]
    )
    assert hit.toward_zone and hit.touched_this_session
    assert hit.observation == ZoneObservation.TOUCHED_THIS_SESSION
    assert 0 < hit.distance_atr <= 0.5
    assert hit.timing.status == ZoneTimingStatus.REACHED
    assert (
        hit.timing.earliest_sessions,
        hit.timing.central_sessions,
        hit.timing.latest_sessions,
    ) == (0, 0, 0)
    assert all(broken.pivots[0] != zone.pivots[0] for broken in frame.breaks)
