"""Estimate trading sessions to a price zone from observed closing-price pace."""

from dataclasses import dataclass
from enum import StrEnum
from math import ceil, isfinite

from app.market_structure.zones import ZoneKind

METHOD_VERSION = "zone-distance-signed-close-pace-v1"
PACE_WINDOWS = (3, 5, 10)


class ZoneTimingStatus(StrEnum):
    REACHED = "REACHED"
    UNAVAILABLE = "UNAVAILABLE"
    ESTIMATED = "ESTIMATED"


@dataclass(frozen=True)
class PaceEvidence:
    intervals: int
    price_units_per_session: float | None


@dataclass(frozen=True)
class ZoneTiming:
    status: ZoneTimingStatus
    paces: tuple[PaceEvidence, ...]
    central_sessions: int | None = None
    earliest_sessions: int | None = None
    latest_sessions: int | None = None
    method_version: str = METHOD_VERSION


def estimate_sessions_to_zone(
    side: ZoneKind, distance: float, closes: tuple[float, ...]
) -> ZoneTiming:
    """Use signed net price movement over available close-to-close intervals.

    The caller supplies observed closes in chronological order from one
    contiguous price-basis segment ending at the alert cutoff.
    """
    if not isfinite(distance) or distance < 0:
        raise ValueError("Distance to a zone must be finite and nonnegative")

    direction = -1 if side == ZoneKind.SUPPORT else 1
    paces = tuple(
        PaceEvidence(
            intervals,
            direction * (closes[-1] - closes[-intervals - 1]) / intervals
            if len(closes) > intervals
            else None,
        )
        for intervals in PACE_WINDOWS
    )
    if distance == 0:
        return ZoneTiming(ZoneTimingStatus.REACHED, paces, 0, 0, 0)

    _, central, _ = paces
    central_pace = central.price_units_per_session
    if central_pace is None or central_pace <= 0:
        return ZoneTiming(ZoneTimingStatus.UNAVAILABLE, paces)

    positive_paces = [
        pace.price_units_per_session
        for pace in paces
        if pace.price_units_per_session is not None and pace.price_units_per_session > 0
    ]
    return ZoneTiming(
        ZoneTimingStatus.ESTIMATED,
        paces,
        central_sessions=ceil(distance / central_pace),
        earliest_sessions=ceil(distance / max(positive_paces)),
        latest_sessions=ceil(distance / min(positive_paces))
        if len(positive_paces) == len(paces)
        else None,
    )
