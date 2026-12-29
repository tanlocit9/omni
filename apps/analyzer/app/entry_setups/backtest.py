"""Bounded alert-to-touch research using separately pinned cutoff inputs."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum
from itertools import pairwise

from app.entry_setups.early_alerts import (
    RULE_VERSION,
    AlertFrame,
    AlertStatus,
    ZoneAlert,
    evaluate_zone_alert_input,
    group_alert_frames,
)
from app.market_structure.contract import ResearchCutoff
from app.market_structure.eod_adapter import _valid_bar
from app.market_structure.models import Listing, Observation, SessionState
from app.market_structure.offline_runner import ResearchRun
from app.market_structure.snapshot import _basis, build_structure_snapshot

_CLOSED = (SessionState.CLOSED, SessionState.CONFIRMED_NO_TRADE)
BACKTEST_VERSION = "zone-touch-backtest-v1"


@dataclass(frozen=True)
class BacktestRequest:
    listing: Listing
    cutoffs: tuple[ResearchCutoff, ...]
    first_alert_date: date
    horizon_sessions: int
    warmup_sessions: int = 14

    def __post_init__(self) -> None:
        if (
            not self.cutoffs
            or not self.cutoffs[0].as_of_date
            < self.first_alert_date
            <= self.cutoffs[-1].as_of_date
            or self.horizon_sessions < 1
            or self.warmup_sessions < 14
        ):
            raise ValueError(
                "Backtest requires a warmup, alert range and positive horizon"
            )
        if any(
            right.as_of_date != left.as_of_date + timedelta(days=1)
            for left, right in pairwise(self.cutoffs)
        ):
            raise ValueError("Provide one cutoff per civil day, including closures")


class BacktestNotReady(ValueError):
    def __init__(self, cutoff: ResearchCutoff, day: date, reason: str) -> None:
        super().__init__(f"{reason} for {day} at cutoff {cutoff.as_of_at.isoformat()}")
        self.cutoff = cutoff
        self.day = day
        self.reason = reason


@dataclass(frozen=True)
class PinnedBacktest:
    request: BacktestRequest
    runs: tuple[ResearchRun, ...]
    rule_version: str = RULE_VERSION
    scoring_version: str = BACKTEST_VERSION


class TouchStatus(StrEnum):
    HIT = "HIT"
    MATURE_NO_TOUCH = "MATURE_NO_TOUCH"
    RIGHT_CENSORED = "RIGHT_CENSORED"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"


@dataclass(frozen=True)
class BacktestEpisode:
    episode_id: str
    alert_date: date
    status: TouchStatus
    touch_date: date | None
    observed_sessions: int


@dataclass(frozen=True)
class BacktestReport:
    inputs: PinnedBacktest
    episodes: tuple[BacktestEpisode, ...]
    unevaluated_sessions: tuple[date, ...]


def pin_backtest(
    request: BacktestRequest,
    load_cutoff: Callable[[ResearchCutoff], ResearchRun | None],
) -> PinnedBacktest:
    """Only consult resolved, separately authorized inputs within this request."""
    dates = tuple(cutoff.as_of_date for cutoff in request.cutoffs)
    runs = []
    for index, cutoff in enumerate(request.cutoffs):
        run = load_cutoff(cutoff)
        if run is None:
            raise BacktestNotReady(cutoff, cutoff.as_of_date, "MISSING_CUTOFF")
        research = run.research_input
        if (
            research.cutoff != cutoff
            or research.instrument_id != request.listing.instrument_id
        ):
            raise BacktestNotReady(
                cutoff, cutoff.as_of_date, "WRONG_CUTOFF_OR_INSTRUMENT"
            )
        by_date = {}
        for row in research.observations:
            day = row.session.business_date
            if not dates[0] <= day <= cutoff.as_of_date:
                continue
            if day in by_date:
                raise BacktestNotReady(cutoff, day, "DUPLICATE_SESSION")
            by_date[day] = row
        for day in dates[: index + 1]:
            row = by_date.get(day)
            if row is None or not _covered(row, run, request.listing):
                raise BacktestNotReady(cutoff, day, "MISSING_SESSION_EVIDENCE")
        observations = tuple(by_date[day] for day in dates[: index + 1])
        if (
            cutoff.as_of_date == request.first_alert_date
            and sum(row.state == SessionState.VALID_BAR for row in observations[:-1])
            < request.warmup_sessions
        ):
            raise BacktestNotReady(cutoff, cutoff.as_of_date, "INSUFFICIENT_WARMUP")
        runs.append(
            replace(run, research_input=replace(research, observations=observations))
        )
    return PinnedBacktest(request, tuple(runs))


def _covered(row: Observation, run: ResearchRun, listing: Listing) -> bool:
    research = run.research_input
    session = row.session
    day = session.business_date
    if session.evidence_known_at is None or not research.cutoff.includes(
        day, session.evidence_known_at
    ):
        return False
    if row.state in _CLOSED:
        return (
            session.state == row.state
            and row.bar is None
            and session.listing in (None, listing)
        )
    bar = row.bar
    return (
        row.state == SessionState.VALID_BAR
        and session.state == SessionState.EXPECTED
        and session.listing == listing
        and bar is not None
        and bar.listing == listing
        and bar.business_date == day
        and (bar.version.exchange, bar.version.code) == (listing.exchange, listing.code)
        and bar.version in research.eod_versions
        and bar.version.data_version.strip() != ""
        and day in bar.version.covered_dates
        and session.expected_eod_at is not None
        and all(
            research.cutoff.includes(day, at)
            for at in (session.expected_eod_at, bar.known_at, bar.version.known_at)
        )
        and _valid_bar(bar)
    )


def score_backtest(pinned: PinnedBacktest) -> BacktestReport:
    """Evaluate selected cutoffs and measure first contact with a frozen band."""
    by_date = {run.research_input.cutoff.as_of_date: run for run in pinned.runs}
    frames = group_alert_frames(
        evaluate_zone_alert_input(
            run,
            build_structure_snapshot(run),
            by_date.__getitem__,
            rolling_versions=True,
        )
        for day, run in by_date.items()
        if day >= pinned.request.first_alert_date
    )
    episodes = tuple(
        score_zone_touch(alert, frames[index:], pinned.request.horizon_sessions)
        for index, frame in enumerate(frames)
        for alert in frame.alerts
        if alert.episode_start == frame.cutoff.as_of_date
    )
    unevaluated = tuple(
        frame.cutoff.as_of_date
        for frame in frames
        if frame.session_state == SessionState.VALID_BAR
        and frame.status != AlertStatus.EVALUATED
    )
    return BacktestReport(pinned, episodes, unevaluated)


def score_zone_touch(
    alert: ZoneAlert, frames: tuple[AlertFrame, ...], horizon: int
) -> BacktestEpisode:
    """Score first contact with the band frozen at the alert's issuance."""
    observed = 0
    for index, frame in enumerate(frames):
        if frame.session_state in _CLOSED:
            continue
        day = frame.cutoff.as_of_date
        bar = next((value for value in frame.bars if value.business_date == day), None)
        if bar is None or _basis(bar.version) != _basis(alert.zone.reference_version):
            return BacktestEpisode(
                alert.episode_id,
                alert.episode_start,
                TouchStatus.MISSING_EVIDENCE,
                None,
                observed,
            )
        if index:
            observed += 1
        if (
            bar.adjusted.low <= alert.zone.zone_high
            and bar.adjusted.high >= alert.zone.zone_low
        ):
            return BacktestEpisode(
                alert.episode_id, alert.episode_start, TouchStatus.HIT, day, observed
            )
        if observed == horizon:
            return BacktestEpisode(
                alert.episode_id,
                alert.episode_start,
                TouchStatus.MATURE_NO_TOUCH,
                None,
                observed,
            )
    return BacktestEpisode(
        alert.episode_id,
        alert.episode_start,
        TouchStatus.RIGHT_CENSORED,
        None,
        observed,
    )
