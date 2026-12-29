from dataclasses import replace
from threading import Event, Thread

import pytest

from app.entry_setups.backtest import (
    BacktestNotReady,
    BacktestRequest,
    TouchStatus,
    pin_backtest,
    score_backtest,
    score_zone_touch,
)
from app.entry_setups.early_alerts import evaluate_early_alerts
from app.market_structure.models import Ohlc, SessionState
from app.market_structure.offline_runner import run_offline
from tests.ms_fixtures import HNX
from tests.test_ms_swing_selection import benchmark_fixture


def _cohort():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    request = BacktestRequest(HNX, cutoffs[:25], cutoffs[22].as_of_date, 2)
    runs = {
        cutoff: run_offline(fixture, manifest, cutoff) for cutoff in request.cutoffs
    }
    return fixture, manifest, request, runs


def test_backtest_starts_after_its_dependency_is_ready_while_other_backfill_is_held():
    _, _, request, runs = _cohort()
    end_cutoff = request.cutoffs[-1]
    end_run = runs.pop(end_cutoff)
    started, release = Event(), Event()
    backfill = Thread(target=lambda: (started.set(), release.wait()))
    backfill.start()
    try:
        assert started.wait(timeout=2)
        with pytest.raises(BacktestNotReady, match="MISSING_CUTOFF") as error:
            pin_backtest(request, runs.get)
        assert error.value.cutoff == end_cutoff

        runs[end_cutoff] = end_run
        pinned = pin_backtest(request, runs.get)
        first = score_backtest(pinned)
        assert backfill.is_alive()
        assert first.episodes
        assert first.inputs.runs[-1].run_id == end_run.run_id

        # A later source revision cannot modify any input of this run.
        runs[end_cutoff] = replace(end_run, run_id="replacement")
        assert score_backtest(pinned) == first
    finally:
        release.set()
        backfill.join(timeout=2)


@pytest.mark.parametrize("index", [2, 23])
def test_gap_inside_cutoff_prefix_identifies_exact_missing_day(index):
    _, _, request, runs = _cohort()
    cutoff = request.cutoffs[index]
    expected = cutoff.as_of_date
    run = runs[cutoff]
    research = run.research_input
    rows = tuple(
        row for row in research.observations if row.session.business_date != expected
    )
    runs[cutoff] = replace(run, research_input=replace(research, observations=rows))
    with pytest.raises(BacktestNotReady, match="MISSING_SESSION_EVIDENCE") as error:
        pin_backtest(request, runs.get)
    assert error.value.day == expected


def test_rejects_cutoff_substitution_and_insufficient_warmup():
    _, _, request, runs = _cohort()
    with pytest.raises(BacktestNotReady, match="INSUFFICIENT_WARMUP"):
        pin_backtest(replace(request, warmup_sessions=26), runs.get)
    runs[request.cutoffs[1]] = runs[request.cutoffs[2]]
    with pytest.raises(BacktestNotReady, match="WRONG_CUTOFF_OR_INSTRUMENT"):
        pin_backtest(request, runs.get)


def test_requires_contiguous_civil_cutoffs_including_closures():
    _, _, request, _ = _cohort()
    with pytest.raises(ValueError, match="one cutoff per civil day"):
        replace(request, cutoffs=(request.cutoffs[0], *request.cutoffs[2:]))
    with pytest.raises(ValueError, match="positive horizon"):
        replace(request, horizon_sessions=0)


@pytest.mark.parametrize("fault", ["duplicate", "late", "unpinned", "closure"])
def test_readiness_checks_the_evidence_of_each_cutoff(fault):
    _, _, request, runs = _cohort()
    cutoff = request.cutoffs[-1]
    run = runs[cutoff]
    research = run.research_input
    row = research.observations[-1]
    if fault == "duplicate":
        observations = (*research.observations, row)
    elif fault == "late":
        assert row.bar is not None
        late = request.cutoffs[-1].as_of_at.replace(hour=23)
        observations = (
            *research.observations[:-1],
            replace(row, bar=replace(row.bar, known_at=late)),
        )
    elif fault == "unpinned":
        research = replace(research, eod_versions=())
        observations = research.observations
    else:
        session = replace(row.session, state=SessionState.CLOSED, listing=None)
        closed = replace(row, session=session, state=SessionState.CLOSED, bar=None)
        observations = (*research.observations[:-1], closed)
    runs[cutoff] = replace(
        run, research_input=replace(research, observations=observations)
    )
    if fault == "closure":
        assert (
            score_backtest(pin_backtest(request, runs.get)).inputs.runs[-1]
            == runs[cutoff]
        )
    else:
        expected = (
            "DUPLICATE_SESSION" if fault == "duplicate" else "MISSING_SESSION_EVIDENCE"
        )
        with pytest.raises(BacktestNotReady, match=expected):
            pin_backtest(request, runs.get)


def test_classifies_horizon_cutoff_and_incompatible_price_evidence():
    fixture, manifest, request, _ = _cohort()
    frames = tuple(
        evaluate_early_alerts(fixture, manifest, cutoff)
        for cutoff in request.cutoffs[22:25]
    )
    start, *later = frames
    alert = start.alerts[0]

    def prices(frame, price):
        bar = next(
            bar for bar in frame.bars if bar.business_date == frame.cutoff.as_of_date
        )
        return replace(
            frame, bars=(replace(bar, adjusted=Ohlc(price, price, price, price)),)
        )

    away = tuple(prices(frame, alert.zone.zone_high + 100) for frame in frames)
    end_touch = prices(later[-1], alert.zone.zone_high)
    hit = score_zone_touch(alert, (*away[:-1], end_touch), 2)
    assert (hit.status, hit.touch_date, hit.observed_sessions) == (
        TouchStatus.HIT,
        frames[-1].cutoff.as_of_date,
        2,
    )
    assert score_zone_touch(alert, away, 2).status == TouchStatus.MATURE_NO_TOUCH
    assert score_zone_touch(alert, away[:-1], 2).status == TouchStatus.RIGHT_CENSORED
    gap = replace(away[1], session_state=SessionState.MISSING_EOD, bars=())
    assert (
        score_zone_touch(alert, (away[0], gap, end_touch), 2).status
        == TouchStatus.MISSING_EVIDENCE
    )
    closed = replace(gap, session_state=SessionState.CLOSED)
    assert (
        score_zone_touch(alert, (away[0], closed, away[-1]), 2).observed_sessions == 1
    )
