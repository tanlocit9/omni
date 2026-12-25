"""Classify confirmed swing structure for a single offline research cutoff."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from math import isfinite

from app.market_structure.contract import ResearchCutoff, ResearchInput
from app.market_structure.models import EodVersion, Swing, SwingDirection
from app.market_structure.pivots import ConfirmedPivots
from app.market_structure.volatility import Volatility, calculate_volatility

RULE_VERSION = "swing-structure-v1"
DEFAULT_TOLERANCE_ATR = 0.25


class StructureState(StrEnum):
    UPTREND = "UPTREND"
    DOWNTREND = "DOWNTREND"
    RANGE = "RANGE"
    MIXED = "MIXED"
    UNKNOWN = "UNKNOWN"


class StructureReason(StrEnum):
    HIGHER_HIGHS_AND_LOWS = "HIGHER_HIGHS_AND_LOWS"
    LOWER_HIGHS_AND_LOWS = "LOWER_HIGHS_AND_LOWS"
    EQUAL_HIGHS_AND_LOWS = "EQUAL_HIGHS_AND_LOWS"
    DIVERGENT_OR_FLAT_SWINGS = "DIVERGENT_OR_FLAT_SWINGS"
    INSUFFICIENT_CONFIRMED_SWINGS = "INSUFFICIENT_CONFIRMED_SWINGS"
    REFERENCE_ATR_UNAVAILABLE = "REFERENCE_ATR_UNAVAILABLE"


class SwingRelation(StrEnum):
    HIGHER_HIGH = "HH"
    LOWER_HIGH = "LH"
    EQUAL_HIGH = "EH"
    HIGHER_LOW = "HL"
    LOWER_LOW = "LL"
    EQUAL_LOW = "EL"


class StructureBreak(StrEnum):
    BELOW_PROTECTED_LOW = "BELOW_PROTECTED_LOW"
    ABOVE_PROTECTED_HIGH = "ABOVE_PROTECTED_HIGH"


@dataclass(frozen=True)
class SwingComparison:
    reference: Swing
    observed: Swing
    tolerance: float
    relation: SwingRelation


@dataclass(frozen=True)
class StructureClassification:
    cutoff: ResearchCutoff
    state: StructureState
    reason: StructureReason
    last_high: Swing | None
    last_low: Swing | None
    high_comparison: SwingComparison | None
    low_comparison: SwingComparison | None
    higher_high_count: int
    higher_low_count: int
    structure_break: StructureBreak | None
    tolerance_atr: float
    source_versions: tuple[EodVersion, ...]
    rule_version: str = RULE_VERSION


def classify_structure(
    research: ResearchInput, tolerance_atr: float = DEFAULT_TOLERANCE_ATR
) -> StructureClassification:
    """Use confirmed pivots and the latest contiguous adjusted-price segment."""
    if not isfinite(tolerance_atr) or tolerance_atr < 0:
        raise ValueError(
            "Structure tolerance must be a finite nonnegative ATR fraction"
        )

    segments = research.bar_segments()
    active_dates = (
        {row.bar.business_date for row in segments[-1]} if segments else set()
    )
    swings = tuple(
        swing
        for swing in ConfirmedPivots(k=2).detect(research)
        if swing.pivot_date in active_dates and swing.confirmed_date in active_dates
    )
    return _classify(
        research.cutoff, swings, calculate_volatility(research), tolerance_atr
    )


def _classify(
    cutoff: ResearchCutoff,
    swings: tuple[Swing, ...],
    volatility: tuple[Volatility, ...],
    tolerance_atr: float,
) -> StructureClassification:
    metrics = {row.business_date: row for row in volatility}
    highs: list[Swing] = []
    lows: list[Swing] = []
    state = StructureState.UNKNOWN
    reason = StructureReason.INSUFFICIENT_CONFIRMED_SWINGS
    high = low = None
    higher_highs = higher_lows = 0
    structure_break = None
    versions: dict[EodVersion, None] = {}
    for swing in swings:
        confirmed_at = swing.confirmed_at
        if (
            confirmed_at is None
            or swing.confirmed_date is None
            or not cutoff.includes(swing.confirmed_date, confirmed_at)
        ):
            continue
        versions.update(dict.fromkeys(swing.source_versions))
        history = highs if swing.direction == SwingDirection.HIGH else lows
        history.append(swing)
        comparison, metric = _compare(history, metrics, confirmed_at, tolerance_atr)
        if metric is not None:
            versions.update(dict.fromkeys(metric.source_versions))

        structure_break = None
        relation = comparison.relation if comparison is not None else None
        if swing.direction == SwingDirection.HIGH:
            high = comparison
            higher_highs = (
                higher_highs + 1 if relation == SwingRelation.HIGHER_HIGH else 0
            )
            if (
                state == StructureState.DOWNTREND
                and relation == SwingRelation.HIGHER_HIGH
            ):
                structure_break = StructureBreak.ABOVE_PROTECTED_HIGH
        else:
            low = comparison
            higher_lows = higher_lows + 1 if relation == SwingRelation.HIGHER_LOW else 0
            if state == StructureState.UPTREND and relation == SwingRelation.LOWER_LOW:
                structure_break = StructureBreak.BELOW_PROTECTED_LOW
        state, reason = _state(high, low, min(len(highs), len(lows)))

    return StructureClassification(
        cutoff=cutoff,
        state=state,
        reason=reason,
        last_high=highs[-1] if highs else None,
        last_low=lows[-1] if lows else None,
        high_comparison=high,
        low_comparison=low,
        higher_high_count=higher_highs,
        higher_low_count=higher_lows,
        structure_break=structure_break,
        tolerance_atr=tolerance_atr,
        source_versions=tuple(versions),
    )


def _compare(
    swings: list[Swing],
    metrics: dict[date, Volatility],
    confirmed_at: datetime,
    tolerance_atr: float,
) -> tuple[SwingComparison | None, Volatility | None]:
    if len(swings) < 2:
        return None, None
    reference, observed = swings[-2:]
    metric = metrics.get(reference.pivot_date)
    if metric is None or metric.atr_14 is None or metric.available_at > confirmed_at:
        return None, None

    tolerance = metric.atr_14 * tolerance_atr
    delta = observed.price - reference.price
    if delta > tolerance:
        relation = (
            SwingRelation.HIGHER_HIGH
            if observed.direction == SwingDirection.HIGH
            else SwingRelation.HIGHER_LOW
        )
    elif delta < -tolerance:
        relation = (
            SwingRelation.LOWER_HIGH
            if observed.direction == SwingDirection.HIGH
            else SwingRelation.LOWER_LOW
        )
    else:
        relation = (
            SwingRelation.EQUAL_HIGH
            if observed.direction == SwingDirection.HIGH
            else SwingRelation.EQUAL_LOW
        )
    return SwingComparison(reference, observed, tolerance, relation), metric


def _state(
    high: SwingComparison | None, low: SwingComparison | None, pair_count: int
) -> tuple[StructureState, StructureReason]:
    if pair_count < 2:
        return StructureState.UNKNOWN, StructureReason.INSUFFICIENT_CONFIRMED_SWINGS
    if high is None or low is None:
        return StructureState.UNKNOWN, StructureReason.REFERENCE_ATR_UNAVAILABLE
    match high.relation, low.relation:
        case SwingRelation.HIGHER_HIGH, SwingRelation.HIGHER_LOW:
            return StructureState.UPTREND, StructureReason.HIGHER_HIGHS_AND_LOWS
        case SwingRelation.LOWER_HIGH, SwingRelation.LOWER_LOW:
            return StructureState.DOWNTREND, StructureReason.LOWER_HIGHS_AND_LOWS
        case SwingRelation.EQUAL_HIGH, SwingRelation.EQUAL_LOW:
            return StructureState.RANGE, StructureReason.EQUAL_HIGHS_AND_LOWS
        case _:
            return StructureState.MIXED, StructureReason.DIVERGENT_OR_FLAT_SWINGS
