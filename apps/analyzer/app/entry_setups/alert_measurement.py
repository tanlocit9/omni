"""Measure synthetic early-alert episodes against observable adjusted EOD bars."""

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from itertools import pairwise
from statistics import fmean

from app.entry_setups.alert_timing import ZoneTiming
from app.entry_setups.early_alerts import AlertFrame, ZoneAlert
from app.entry_setups.models import SetupStatus
from app.market_structure.models import SessionState, Swing
from app.market_structure.snapshot import _basis
from app.market_structure.zones import PriceZone, ZoneKind, pivot_shape

_ZoneKey = tuple[ZoneKind, Swing | tuple[object, ...], float, float, float]


class ArrivalStatus(StrEnum):
    TOUCHED = "TOUCHED"
    UNTOUCHED = "UNTOUCHED"
    UNRESOLVED = "UNRESOLVED"


class ZoneOutcome(StrEnum):
    REBOUND = "REBOUND"
    BREAK = "BREAK"
    REJECTION = "REJECTION"
    BREAKOUT = "BREAKOUT"


@dataclass(frozen=True)
class EpisodeMeasurement:
    episode_id: str
    zone_id: str
    side: ZoneKind
    start_date: date
    status: ArrivalStatus
    arrival_date: date | None
    elapsed_sessions: int | None
    timing: ZoneTiming
    absolute_error_sessions: int | None
    within_range: bool | None
    outcome: ZoneOutcome | None
    touched_at_issue: bool | None = None


@dataclass(frozen=True)
class SetupLead:
    episode_id: str
    confirmation_date: date
    elapsed_sessions: int


@dataclass(frozen=True)
class SideMeasurements:
    episode_count: int
    touched_count: int
    untouched_count: int
    unresolved_count: int
    estimate_pair_count: int
    mean_absolute_error_sessions: float | None
    mean_signed_error_sessions: float | None
    range_pair_count: int
    within_range_count: int
    rebound_count: int
    break_count: int
    rejection_count: int
    breakout_count: int
    touched_at_issue_count: int
    early_approach_count: int
    unknown_at_issue_count: int
    later_touch_count: int


@dataclass(frozen=True)
class AlertMeasurementReport:
    episodes: tuple[EpisodeMeasurement, ...]
    support: SideMeasurements
    resistance: SideMeasurements
    setup_leads: tuple[SetupLead, ...]


@dataclass
class _Episode:
    alert: ZoneAlert
    elapsed: int = 0
    arrival_date: date | None = None
    arrival_elapsed: int | None = None
    arrival_unknown: bool = False
    gap_unknown: bool = False
    outcome: ZoneOutcome | None = None
    retired: bool = False
    touched_at_issue: bool | None = None

    def snapshot(self) -> EpisodeMeasurement:
        if self.arrival_date is not None:
            status = ArrivalStatus.TOUCHED
        else:
            status = (
                ArrivalStatus.UNRESOLVED
                if self.arrival_unknown
                else ArrivalStatus.UNTOUCHED
            )
        timing = self.alert.timing
        arrived = self.arrival_elapsed
        forecast_arrival = (
            arrived
            if self.touched_at_issue is False and arrived is not None and arrived > 0
            else None
        )
        central = timing.central_sessions
        earliest, latest = timing.earliest_sessions, timing.latest_sessions
        return EpisodeMeasurement(
            self.alert.episode_id,
            self.alert.zone_id,
            self.alert.zone.kind,
            self.alert.episode_start,
            status,
            self.arrival_date,
            arrived,
            timing,
            abs(central - forecast_arrival)
            if central is not None and forecast_arrival is not None
            else None,
            earliest <= forecast_arrival <= latest
            if earliest is not None
            and forecast_arrival is not None
            and latest is not None
            else None,
            self.outcome,
            self.touched_at_issue,
        )


@dataclass
class _Replay:
    rolling_versions: bool = False
    episodes: dict[str, _Episode] = field(default_factory=dict)
    current: dict[_ZoneKey, _Episode] = field(default_factory=dict)
    setup_leads: list[SetupLead] = field(default_factory=list)

    def _zone_key(self, zone: PriceZone) -> _ZoneKey:
        pivot = zone.pivots[0]
        seed = (
            (pivot_shape(pivot), _basis(zone.reference_version))
            if self.rolling_versions
            else pivot
        )
        return zone.kind, seed, zone.zone_low, zone.zone_high, zone.zone_center

    def add(self, frame: AlertFrame, missing_dates: bool) -> None:
        day = frame.cutoff.as_of_date
        for episode in self.current.values():
            if missing_dates and not episode.retired:
                _mark_gap(episode)
        support = frame.confirmed_support_zone
        lead = (
            self.current.get(self._zone_key(support))
            if frame.setup_status == SetupStatus.CONFIRMED
            and support is not None
            and support.kind == ZoneKind.SUPPORT
            else None
        )
        for alert in frame.alerts:
            if alert.episode_id not in self.episodes:
                episode = _Episode(alert)
                if alert.episode_start != day:
                    _mark_gap(episode)
                self.episodes[alert.episode_id] = episode
                self.current[self._zone_key(alert.zone)] = episode

        current = tuple(self.current.values())
        if lead is not None and all(episode is not lead for episode in current):
            current = (*current, lead)
        for episode in current:
            if not episode.retired:
                _observe(frame, episode)
        if (
            lead is not None
            and not lead.retired
            and not lead.gap_unknown
            and lead.touched_at_issue is False
            and lead.elapsed > 0
        ):
            self.setup_leads.append(SetupLead(lead.alert.episode_id, day, lead.elapsed))

        for zone in frame.breaks:
            episode = self.current.get(self._zone_key(zone))
            if episode is not None and not episode.retired:
                if episode.outcome is None:
                    episode.outcome = (
                        ZoneOutcome.BREAK
                        if zone.kind == ZoneKind.SUPPORT
                        else ZoneOutcome.BREAKOUT
                    )
                episode.retired = True
        for departure in frame.departures:
            episode = self.current.get(self._zone_key(departure.zone))
            if episode is None or episode.retired:
                continue
            if departure.touched:
                if episode.outcome is None:
                    episode.outcome = (
                        ZoneOutcome.REBOUND
                        if departure.zone.kind == ZoneKind.SUPPORT
                        else ZoneOutcome.REJECTION
                    )
            else:
                episode.retired = True


def measure_alert_replay(
    frames: tuple[AlertFrame, ...], *, rolling_versions: bool = False
) -> AlertMeasurementReport:
    """Use the first alert per episode and exact-day observations visible in replay."""
    if any(a.cutoff.as_of_date >= b.cutoff.as_of_date for a, b in pairwise(frames)):
        raise ValueError("Supply strictly increasing assessment dates")
    replay = _Replay(rolling_versions=rolling_versions)
    previous = None
    for frame in frames:
        day = frame.cutoff.as_of_date
        replay.add(frame, previous is not None and (day - previous).days > 1)
        previous = day
    episodes = tuple(episode.snapshot() for episode in replay.episodes.values())
    return AlertMeasurementReport(
        episodes,
        _summarize(episodes, ZoneKind.SUPPORT),
        _summarize(episodes, ZoneKind.RESISTANCE),
        tuple(replay.setup_leads),
    )


def _observe(frame: AlertFrame, episode: _Episode) -> None:
    day = frame.cutoff.as_of_date
    if frame.session_state in (SessionState.CLOSED, SessionState.CONFIRMED_NO_TRADE):
        return
    bar = next((bar for bar in frame.bars if bar.business_date == day), None)
    zone = episode.alert.zone
    if (
        frame.session_state != SessionState.VALID_BAR
        or bar is None
        or _basis(bar.version) != _basis(zone.reference_version)
        or not frame.cutoff.includes(day, max(bar.known_at, bar.version.known_at))
    ):
        _mark_gap(episode)
        return
    if day > episode.alert.episode_start:
        episode.elapsed += 1
    touched = bar.adjusted.low <= zone.zone_high and bar.adjusted.high >= zone.zone_low
    if day == episode.alert.episode_start:
        episode.touched_at_issue = touched
    if episode.arrival_date is None and not episode.arrival_unknown and touched:
        episode.arrival_date = day
        episode.arrival_elapsed = episode.elapsed


def _mark_gap(episode: _Episode) -> None:
    episode.gap_unknown = True
    if episode.arrival_date is None:
        episode.arrival_unknown = True


def _summarize(
    episodes: tuple[EpisodeMeasurement, ...], side: ZoneKind
) -> SideMeasurements:
    rows = [row for row in episodes if row.side == side]
    later_touches = [
        row
        for row in rows
        if row.touched_at_issue is False
        and row.elapsed_sessions is not None
        and row.elapsed_sessions > 0
    ]
    signed_errors = [
        row.timing.central_sessions - row.elapsed_sessions
        for row in later_touches
        if row.timing.central_sessions is not None and row.elapsed_sessions is not None
    ]
    return SideMeasurements(
        episode_count=len(rows),
        touched_count=sum(row.status == ArrivalStatus.TOUCHED for row in rows),
        untouched_count=sum(row.status == ArrivalStatus.UNTOUCHED for row in rows),
        unresolved_count=sum(row.status == ArrivalStatus.UNRESOLVED for row in rows),
        estimate_pair_count=len(signed_errors),
        mean_absolute_error_sessions=fmean(map(abs, signed_errors))
        if signed_errors
        else None,
        mean_signed_error_sessions=fmean(signed_errors) if signed_errors else None,
        range_pair_count=sum(row.within_range is not None for row in rows),
        within_range_count=sum(row.within_range is True for row in rows),
        rebound_count=sum(row.outcome == ZoneOutcome.REBOUND for row in rows),
        break_count=sum(row.outcome == ZoneOutcome.BREAK for row in rows),
        rejection_count=sum(row.outcome == ZoneOutcome.REJECTION for row in rows),
        breakout_count=sum(row.outcome == ZoneOutcome.BREAKOUT for row in rows),
        touched_at_issue_count=sum(row.touched_at_issue is True for row in rows),
        early_approach_count=sum(row.touched_at_issue is False for row in rows),
        unknown_at_issue_count=sum(row.touched_at_issue is None for row in rows),
        later_touch_count=len(later_touches),
    )
