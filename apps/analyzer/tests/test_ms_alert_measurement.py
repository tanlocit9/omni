from dataclasses import replace

import pytest

from app.entry_setups.alert_measurement import (
    ArrivalStatus,
    SetupLead,
    ZoneOutcome,
    measure_alert_replay,
)
from app.entry_setups.early_alerts import ZoneDeparture, replay_early_alerts
from app.entry_setups.models import SetupStatus
from app.market_structure.models import SessionState
from app.market_structure.zones import ZoneKind
from tests.test_ms_benchmark import benchmark_cohort
from tests.test_ms_swing_selection import benchmark_fixture


def test_measures_initial_contacts_on_both_sides_without_forecast_pairs_or_lead():
    fixture, manifest, cutoffs = benchmark_cohort()
    frames = replay_early_alerts(fixture, manifest, cutoffs[21:27])
    result = measure_alert_replay(frames)
    assert result == measure_alert_replay(frames)
    support, resistance = result.support, result.resistance
    for side in (support, resistance):
        assert (
            side.episode_count == side.touched_count == side.touched_at_issue_count == 1
        )
        assert (
            side.early_approach_count
            == side.unknown_at_issue_count
            == side.later_touch_count
            == 0
        )
        assert (
            side.estimate_pair_count
            == side.range_pair_count
            == side.within_range_count
            == 0
        )
        assert side.mean_absolute_error_sessions is None
        assert side.mean_signed_error_sessions is None
    assert (support.rebound_count, support.break_count) == (1, 0)
    assert (resistance.rejection_count, resistance.breakout_count) == (1, 0)
    assert frames[-1].confirmed_support_zone is not None
    assert not result.setup_leads


def test_positive_later_touch_measures_forecast_and_exact_zone_setup_lead():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    start, hit, after = replay_early_alerts(fixture, manifest, cutoffs[22:25])
    zone = start.alerts[0].zone
    after = replace(
        after, setup_status=SetupStatus.CONFIRMED, confirmed_support_zone=zone
    )
    result = measure_alert_replay((start, hit, after))
    support = result.support
    assert (
        support.early_approach_count
        == support.later_touch_count
        == support.estimate_pair_count
        == 1
    )
    assert support.touched_at_issue_count == support.unknown_at_issue_count == 0
    assert (
        support.mean_absolute_error_sessions == support.mean_signed_error_sessions == 3
    )
    assert (support.range_pair_count, support.within_range_count) == (1, 0)
    assert result.episodes[0].touched_at_issue is False
    assert result.episodes[0].elapsed_sessions == 1
    assert result.episodes[0].absolute_error_sessions == 3
    assert result.setup_leads == (
        SetupLead(start.alerts[0].episode_id, after.cutoff.as_of_date, 2),
    )

    wrong = replace(
        zone,
        zone_center=zone.zone_center + 1,
    )
    assert not measure_alert_replay(
        (start, hit, replace(after, confirmed_support_zone=wrong))
    ).setup_leads


def test_missing_elapsed_session_censors_arrival_but_known_closed_skips_it():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    start, hit, after = replay_early_alerts(fixture, manifest, cutoffs[22:25])
    assert measure_alert_replay((start,)).episodes[0].status == ArrivalStatus.UNTOUCHED
    missing = replace(hit, session_state=SessionState.MISSING_EOD, alerts=())
    waiting = measure_alert_replay((start, missing, after))
    assert waiting.support.unresolved_count == 1
    assert waiting.support.untouched_count == waiting.support.estimate_pair_count == 0
    assert waiting.support.mean_absolute_error_sessions is None

    quiet = replace(start, cutoff=cutoffs[21], alerts=(), departures=())
    first = replace(
        start,
        cutoff=cutoffs[21],
        alerts=(replace(start.alerts[0], episode_start=cutoffs[21].as_of_date),),
        bars=quiet.bars[:-1],
    )
    closed = replace(start, session_state=SessionState.CLOSED, alerts=(), departures=())
    reached = measure_alert_replay((first, closed, hit))
    assert reached.episodes[0].elapsed_sessions == 1
    assert reached.episodes[0].arrival_date == hit.cutoff.as_of_date
    assert (
        measure_alert_replay((first, hit)).episodes[0].status
        == ArrivalStatus.UNRESOLVED
    )


def test_incomplete_estimate_has_no_range_denominator_and_break_stops_episode():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    start, hit, after = replay_early_alerts(fixture, manifest, cutoffs[22:25])
    first = start.alerts[0]
    start = replace(
        start,
        alerts=(replace(first, timing=replace(first.timing, latest_sessions=None)),),
    )
    hit = replace(
        hit, breaks=(first.zone,), departures=(ZoneDeparture(first.zone, True),)
    )
    result = measure_alert_replay((start, hit, after))
    arrival = result.episodes[0]
    assert arrival.status == ArrivalStatus.TOUCHED
    assert arrival.elapsed_sessions == 1 and arrival.outcome == ZoneOutcome.BREAK
    assert arrival.within_range is None and result.support.range_pair_count == 0
    assert result.support.rebound_count == 0 and result.support.break_count == 1


def test_single_bar_arrival_zero_and_retreat_without_touch():
    fixture, manifest, cutoffs = benchmark_cohort()
    first, second = replay_early_alerts(fixture, manifest, cutoffs[21:23])
    first = replace(
        first,
        alerts=tuple(
            replace(alert, touched_this_session=False) for alert in first.alerts
        ),
    )
    frames = first, second
    report = measure_alert_replay(frames)
    arrival = next(row for row in report.episodes if row.side == ZoneKind.RESISTANCE)
    assert arrival.touched_at_issue is True and arrival.elapsed_sessions == 0
    assert arrival.absolute_error_sessions is None and arrival.within_range is None

    missing_issue = replace(first, session_state=SessionState.MISSING_EOD)
    missing = measure_alert_replay((missing_issue, second))
    assert (
        missing.resistance.unknown_at_issue_count
        == missing.resistance.unresolved_count
        == 1
    )
    assert missing.episodes[0].touched_at_issue is None

    fixture, manifest, cutoffs = benchmark_fixture("turns")
    start, next_frame = replay_early_alerts(fixture, manifest, cutoffs[22:24])
    zone = start.alerts[0].zone
    noncontact = replace(
        next_frame,
        session_state=SessionState.CONFIRMED_NO_TRADE,
        alerts=(),
        departures=(ZoneDeparture(zone, False),),
    )
    assert (
        measure_alert_replay((start, noncontact)).episodes[0].status
        == ArrivalStatus.UNTOUCHED
    )
    with pytest.raises(ValueError, match="strictly increasing"):
        measure_alert_replay((next_frame, start))
