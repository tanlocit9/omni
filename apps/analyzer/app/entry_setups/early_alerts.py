"""Replay approaching support and resistance on pinned offline EOD inputs."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum
from hashlib import sha256
from itertools import pairwise

from app.entry_setups.alert_context import AlertContext, IndicatorSample, context_at
from app.entry_setups.alert_timing import ZoneTiming, estimate_sessions_to_zone
from app.entry_setups.models import SetupStatus
from app.entry_setups.support_rebound import evaluate_support_rebound_input
from app.market_structure.contract import (
    EXCHANGE_ZONE,
    FixtureManifest,
    ResearchCutoff,
    window_available_at,
)
from app.market_structure.models import EodBar, EodVersion, Ohlc, SessionState
from app.market_structure.offline_runner import (
    OfflineFixture,
    ResearchRun,
    _canonical_json,
    run_at_day_end,
    run_offline,
)
from app.market_structure.snapshot import (
    StructureSnapshot,
    _basis,
    build_structure_snapshot,
)
from app.market_structure.zones import PriceZone, ZoneKind, ZoneStatus, pivot_shape

RULE_VERSION = "ZONE_APPROACH_V1"
PROXIMITY_ATR = 0.5


class AlertStatus(StrEnum):
    EVALUATED = "EVALUATED"
    EOD_UNAVAILABLE = "EOD_UNAVAILABLE"
    ATR_UNAVAILABLE = "ATR_UNAVAILABLE"
    PREVIOUS_CLOSE_UNAVAILABLE = "PREVIOUS_CLOSE_UNAVAILABLE"


class ZoneObservation(StrEnum):
    APPROACHING = "APPROACHING"
    TOUCHED_THIS_SESSION = "TOUCHED_THIS_SESSION"
    NEAR_ZONE = "NEAR_ZONE"


@dataclass(frozen=True)
class ZoneAlert:
    zone_id: str
    episode_id: str
    episode_start: date
    zone: PriceZone
    distance_atr: float
    timing: ZoneTiming
    context: AlertContext
    source_versions: tuple[EodVersion, ...]
    rule_version: str = RULE_VERSION
    toward_zone: bool = False
    touched_this_session: bool = False

    @property
    def observation(self) -> ZoneObservation:
        if self.touched_this_session:
            return ZoneObservation.TOUCHED_THIS_SESSION
        if self.toward_zone:
            return ZoneObservation.APPROACHING
        return ZoneObservation.NEAR_ZONE


@dataclass(frozen=True)
class ZoneDeparture:
    zone: PriceZone
    touched: bool


@dataclass(frozen=True)
class AlertFrame:
    cutoff: ResearchCutoff
    status: AlertStatus
    setup_status: SetupStatus
    bars: tuple[EodBar, ...]
    alerts: tuple[ZoneAlert, ...] = ()
    breaks: tuple[PriceZone, ...] = ()
    previous_bar_date: date | None = None
    departures: tuple[ZoneDeparture, ...] = ()
    session_state: SessionState | None = None
    confirmed_support_zone: PriceZone | None = None


def evaluate_early_alerts(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    cutoff: ResearchCutoff,
    indicator_samples: tuple[IndicatorSample, ...] = (),
) -> AlertFrame:
    """Evaluate directional approach and proximity candidates at one EOD cutoff."""
    run = run_offline(fixture, manifest, cutoff)
    return evaluate_early_alert_input(
        run, lambda day: run_at_day_end(fixture, manifest, day), indicator_samples
    )


def evaluate_early_alert_input(
    run: ResearchRun,
    load_prior: Callable[[date], ResearchRun],
    indicator_samples: tuple[IndicatorSample, ...] = (),
    *,
    rolling_versions: bool = False,
) -> AlertFrame:
    """Evaluate an admitted input with a separate resolver for earlier evidence."""
    snapshot = build_structure_snapshot(run)
    setup = evaluate_support_rebound_input(
        run, load_prior, rolling_versions=rolling_versions
    )
    return replace(
        evaluate_zone_alert_input(
            run,
            snapshot,
            load_prior,
            indicator_samples,
            rolling_versions=rolling_versions,
        ),
        setup_status=setup.decision.status,
        confirmed_support_zone=setup.evidence.support
        if setup.decision.issued is not None and setup.evidence is not None
        else None,
    )


def evaluate_zone_alert_input(
    run: ResearchRun,
    snapshot: StructureSnapshot,
    load_prior: Callable[[date], ResearchRun],
    indicator_samples: tuple[IndicatorSample, ...] = (),
    *,
    rolling_versions: bool = False,
) -> AlertFrame:
    """Evaluate price-zone observations without running entry setup detection."""
    research = run.research_input
    cutoff = research.cutoff
    frame = AlertFrame(
        cutoff,
        AlertStatus.EVALUATED,
        SetupStatus.NO_SETUP,
        research.visible_bars,
        session_state=snapshot.cutoff_session_state,
    )
    bar = snapshot.cutoff_bar
    if bar is None:
        return replace(frame, status=AlertStatus.EOD_UNAVAILABLE)
    volatility = snapshot.cutoff_volatility
    if volatility is None or volatility.atr_14 is None or volatility.atr_14 <= 0:
        return replace(frame, status=AlertStatus.ATR_UNAVAILABLE)
    segment = research.bar_segments()[-1]
    if len(segment) < 2 or not cutoff.includes(
        bar.business_date, window_available_at(segment[-2:])
    ):
        return replace(frame, status=AlertStatus.PREVIOUS_CLOSE_UNAVAILABLE)

    prior = build_structure_snapshot(load_prior(bar.business_date - timedelta(days=1)))
    active_seeds = {
        pivot_shape(zone.pivots[0]) if rolling_versions else zone.pivots[0]
        for zone in snapshot.zones
        if zone.status == ZoneStatus.ACTIVE
    }
    previous = segment[-2].bar
    history = segment[-11:]
    closes = tuple(row.bar.adjusted.close for row in history)
    context = context_at(research, snapshot, indicator_samples)
    alerts = []
    breaks = []
    departures = []
    for zone in prior.zones:
        if zone.status != ZoneStatus.ACTIVE or _basis(zone.reference_version) != _basis(
            bar.version
        ):
            continue
        current_gap, previous_gap, past_zone = _gaps(
            zone, bar.adjusted.close, previous.adjusted.close
        )
        if previous_gap < -(zone.zone_high - zone.zone_low):
            continue
        if past_zone:
            breaks.append(zone)
            continue
        threshold = PROXIMITY_ATR * volatility.atr_14
        touched_now = _touches(zone, bar.adjusted)
        if current_gap > 0:
            left_after_touch = (
                previous_gap <= 0
                and zone.available_at.astimezone(EXCHANGE_ZONE).date()
                < previous.business_date
            )
            turned_before_touch = 0 < previous_gap <= threshold and not _touches(
                zone, previous.adjusted
            )
            if touched_now or (
                current_gap > previous_gap and (left_after_touch or turned_before_touch)
            ):
                departures.append(ZoneDeparture(zone, touched_now or left_after_touch))
        seed = zone.pivots[0]
        seed_key = pivot_shape(seed) if rolling_versions else seed
        if seed_key not in active_seeds or current_gap > threshold:
            continue
        distance = max(0.0, current_gap)
        timing = estimate_sessions_to_zone(
            zone.kind, 0.0 if touched_now else distance, closes
        )
        identity = (
            {"pivot_shape": pivot_shape(seed), "basis": _basis(zone.reference_version)}
            if rolling_versions
            else {
                "pivot": seed.pivot_date,
                "available": zone.available_at,
                "version": zone.reference_version.data_version,
            }
        )
        zone_id = _identity(
            {
                "instrument": research.instrument_id,
                "side": zone.kind,
                **identity,
                "low": zone.zone_low,
                "high": zone.zone_high,
            }
        )
        versions = tuple(
            dict.fromkeys(
                (
                    *zone.source_versions,
                    *volatility.source_versions,
                    *(row.bar.version for row in history),
                    *context.source_versions,
                )
            )
        )
        alerts.append(
            ZoneAlert(
                zone_id,
                _episode_id(zone_id, bar.business_date),
                bar.business_date,
                zone,
                distance / volatility.atr_14,
                timing,
                context,
                versions,
                toward_zone=previous_gap > 0 and current_gap < previous_gap,
                touched_this_session=touched_now,
            )
        )
    return replace(
        frame,
        alerts=tuple(alerts),
        breaks=tuple(breaks),
        previous_bar_date=previous.business_date,
        departures=tuple(departures),
    )


def replay_early_alerts(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    cutoffs: tuple[ResearchCutoff, ...],
    indicator_samples: tuple[IndicatorSample, ...] = (),
) -> tuple[AlertFrame, ...]:
    """Group consecutive eligible EOD observations by zone into approach episodes."""
    if any(left.as_of_date >= right.as_of_date for left, right in pairwise(cutoffs)):
        raise ValueError("Supply one alert cutoff per strictly increasing date")
    return group_alert_frames(
        evaluate_early_alerts(fixture, manifest, cutoff, indicator_samples)
        for cutoff in cutoffs
    )


def group_alert_frames(observations: Iterable[AlertFrame]) -> tuple[AlertFrame, ...]:
    """Group ordered alert frames without changing their cutoff-bound evidence."""
    frames = []
    previous_frame = None
    for frame in observations:
        if frames and frames[-1].cutoff.as_of_date >= frame.cutoff.as_of_date:
            raise ValueError("Supply one alert cutoff per strictly increasing date")
        prior = (
            {alert.zone_id: alert for alert in previous_frame.alerts}
            if previous_frame is not None
            and previous_frame.cutoff.as_of_date == frame.previous_bar_date
            else {}
        )
        frame = replace(
            frame,
            alerts=tuple(
                replace(
                    alert,
                    episode_id=prior[alert.zone_id].episode_id,
                    episode_start=prior[alert.zone_id].episode_start,
                )
                if alert.zone_id in prior
                else alert
                for alert in frame.alerts
                if alert.toward_zone or alert.zone_id in prior
            ),
        )
        frames.append(frame)
        if frame.session_state not in (
            SessionState.CLOSED,
            SessionState.CONFIRMED_NO_TRADE,
        ):
            previous_frame = frame
    return tuple(frames)


def _gaps(zone: PriceZone, close: float, previous: float) -> tuple[float, float, bool]:
    if zone.kind == ZoneKind.SUPPORT:
        return close - zone.zone_high, previous - zone.zone_high, close < zone.zone_low
    return zone.zone_low - close, zone.zone_low - previous, close > zone.zone_high


def _touches(zone: PriceZone, prices: Ohlc) -> bool:
    return prices.low <= zone.zone_high and prices.high >= zone.zone_low


def _episode_id(zone_id: str, start: date) -> str:
    return _identity({"zone": zone_id, "start": start, "rule": RULE_VERSION})


def _identity(value: dict[str, object]) -> str:
    return sha256(_canonical_json(value)).hexdigest()
