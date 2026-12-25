"""Compose an immutable Market Structure snapshot from a pinned offline run."""

from dataclasses import dataclass

from app.market_structure.classification import (
    StructureClassification,
    classify_structure,
)
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import EodBar, EodVersion, SessionState, Swing
from app.market_structure.offline_runner import ResearchRun
from app.market_structure.pivots import ConfirmedPivots
from app.market_structure.volatility import Volatility, calculate_volatility
from app.market_structure.zones import (
    PriceZone,
    ZoneKind,
    ZoneStatus,
    build_price_zones,
)

SNAPSHOT_VERSION = "market-structure-snapshot-v1"


@dataclass(frozen=True)
class ZoneDistance:
    zone: PriceZone
    distance_atr: float


@dataclass(frozen=True)
class StructureSnapshot:
    run_id: str
    instrument_id: str
    cutoff: ResearchCutoff
    cutoff_session_state: SessionState
    cutoff_bar: EodBar | None
    cutoff_volatility: Volatility | None
    swings: tuple[Swing, ...]
    classification: StructureClassification
    zones: tuple[PriceZone, ...]
    nearest_support: ZoneDistance | None
    nearest_resistance: ZoneDistance | None
    source_versions: tuple[EodVersion, ...]
    version: str = SNAPSHOT_VERSION


def build_structure_snapshot(run: ResearchRun) -> StructureSnapshot:
    """Evaluate each component against the cutoff already pinned by the runner."""
    research = run.research_input
    cutoff = research.cutoff
    observation = next(
        (
            row
            for row in research.observations
            if row.session.business_date == cutoff.as_of_date
        ),
        None,
    )
    bar = observation.bar if observation else None
    volatility = next(
        (
            row
            for row in calculate_volatility(research)
            if row.business_date == cutoff.as_of_date
            and cutoff.includes(row.business_date, row.available_at)
        ),
        None,
    )
    swings = ConfirmedPivots(k=2).detect(research)
    classification = classify_structure(research)
    zones = build_price_zones(research)
    sources = dict.fromkeys(classification.source_versions)
    for item in (*swings, *zones):
        sources.update(dict.fromkeys(item.source_versions))
    if bar is not None:
        sources[bar.version] = None
    if volatility is not None:
        sources.update(dict.fromkeys(volatility.source_versions))

    atr = volatility.atr_14 if volatility is not None else None
    return StructureSnapshot(
        run_id=run.run_id,
        instrument_id=research.instrument_id,
        cutoff=cutoff,
        cutoff_session_state=observation.state
        if observation
        else SessionState.MISSING_EOD,
        cutoff_bar=bar,
        cutoff_volatility=volatility,
        swings=swings,
        classification=classification,
        zones=zones,
        nearest_support=_nearest_zone(zones, bar, atr, ZoneKind.SUPPORT),
        nearest_resistance=_nearest_zone(zones, bar, atr, ZoneKind.RESISTANCE),
        source_versions=tuple(sources),
    )


def _nearest_zone(
    zones: tuple[PriceZone, ...], bar: EodBar | None, atr: float | None, kind: ZoneKind
) -> ZoneDistance | None:
    if bar is None or atr is None or atr <= 0:
        return None

    close = bar.adjusted.close
    candidates = []
    for zone in zones:
        if (
            zone.status != ZoneStatus.ACTIVE
            or zone.kind != kind
            or _basis(zone.reference_version) != _basis(bar.version)
        ):
            continue
        if kind == ZoneKind.SUPPORT:
            if close < zone.zone_low:
                continue
            gap = max(0.0, close - zone.zone_high)
        else:
            if close > zone.zone_high:
                continue
            gap = max(0.0, zone.zone_low - close)
        candidates.append((gap, zone))

    if not candidates:
        return None
    gap, zone = min(
        candidates,
        key=lambda candidate: (
            candidate[0],
            abs(close - candidate[1].zone_center),
            candidate[1].available_at,
            candidate[1].zone_center,
        ),
    )
    return ZoneDistance(zone, gap / atr)


def _basis(version: EodVersion) -> tuple[str, int, str]:
    return version.currency, version.units_per_price, version.adjustment_vintage
