"""Confirm a support rebound against evidence already visible at issuance."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from app.entry_setups.contract import issue_setup
from app.entry_setups.models import SetupDecision, SetupLevels, SetupStatus
from app.market_structure.contract import EXCHANGE_ZONE, FixtureManifest, ResearchCutoff
from app.market_structure.models import Swing, SwingDirection
from app.market_structure.offline_runner import (
    OfflineFixture,
    ResearchRun,
    run_at_day_end,
    run_offline,
)
from app.market_structure.snapshot import _basis, build_structure_snapshot
from app.market_structure.zones import PriceZone, ZoneKind, ZoneStatus, pivot_shape

RULE_VERSION = "SUPPORT_REBOUND_V1"
RECOVERY_ATR = 0.25


@dataclass(frozen=True)
class ReboundEvidence:
    pivot: Swing
    prior_high: Swing
    support: PriceZone
    recovery_price: float


@dataclass(frozen=True)
class SupportReboundResult:
    decision: SetupDecision
    evidence: ReboundEvidence | None = None


def evaluate_support_rebound(
    fixture: OfflineFixture, manifest: FixtureManifest, cutoff: ResearchCutoff
) -> SupportReboundResult:
    """Evaluate the newly confirmed low at the requested offline cutoff."""
    run = run_offline(fixture, manifest, cutoff)
    return evaluate_support_rebound_input(
        run, lambda day: run_at_day_end(fixture, manifest, day)
    )


def evaluate_support_rebound_input(
    run: ResearchRun,
    load_prior: Callable[[date], ResearchRun],
    *,
    rolling_versions: bool = False,
) -> SupportReboundResult:
    cutoff = run.research_input.cutoff
    snapshot = build_structure_snapshot(run)
    bar = snapshot.cutoff_bar
    if bar is None:
        return _decision(
            SetupStatus.INSUFFICIENT_DATA, str(snapshot.cutoff_session_state)
        )
    volatility = snapshot.cutoff_volatility
    atr = volatility.atr_14 if volatility is not None else None
    if atr is None or atr <= 0:
        return _decision(SetupStatus.INSUFFICIENT_DATA, "CUTOFF_ATR_UNAVAILABLE")

    pivot = snapshot.classification.last_low
    if (
        pivot is None
        or pivot.confirmed_at is None
        or pivot.confirmed_at.astimezone(EXCHANGE_ZONE).date() != cutoff.as_of_date
        or (rolling_versions and pivot.confirmed_date != cutoff.as_of_date)
    ):
        return _decision(SetupStatus.NO_SETUP, "NO_NEW_CONFIRMED_LOW")

    day_before = pivot.pivot_date - timedelta(days=1)
    prior = build_structure_snapshot(load_prior(day_before))
    active_seeds = {
        pivot_shape(zone.pivots[0]) if rolling_versions else zone.pivots[0]
        for zone in snapshot.zones
        if zone.status == ZoneStatus.ACTIVE
    }
    support = min(
        (
            zone
            for zone in prior.zones
            if zone.kind == ZoneKind.SUPPORT
            and zone.status == ZoneStatus.ACTIVE
            and (pivot_shape(zone.pivots[0]) if rolling_versions else zone.pivots[0])
            in active_seeds
            and _basis(zone.reference_version) == _basis(bar.version)
            and zone.zone_low <= pivot.price <= zone.zone_high
        ),
        key=lambda zone: (abs(zone.zone_center - pivot.price), zone.available_at),
        default=None,
    )
    if support is None:
        return _decision(SetupStatus.NO_SETUP, "NO_PREEXISTING_ACTIVE_SUPPORT")

    segment_dates = {
        row.bar.business_date for row in run.research_input.bar_segments()[-1]
    }
    prior_high = next(
        (
            swing
            for swing in reversed(prior.swings)
            if swing.direction == SwingDirection.HIGH
            and swing.pivot_date in segment_dates
            and swing.confirmed_date in segment_dates
        ),
        None,
    )
    if prior_high is None:
        return _decision(SetupStatus.INSUFFICIENT_DATA, "PRIOR_HIGH_UNAVAILABLE")

    recovery = support.zone_high + RECOVERY_ATR * atr
    evidence = ReboundEvidence(pivot, prior_high, support, recovery)
    close = bar.adjusted.close
    if close < recovery:
        return _decision(SetupStatus.WATCHING, "CLOSE_BELOW_RECOVERY", evidence)

    invalidation = min(pivot.price, support.zone_low)
    if not 0 < invalidation < recovery <= close < prior_high.price:
        return _decision(SetupStatus.NO_SETUP, "INVALID_BARRIER_ORDER", evidence)
    levels = SetupLevels(recovery, close, prior_high.price, invalidation)
    reasons = ("CONFIRMED_LOW_AT_PRIOR_SUPPORT", "CLOSE_RECOVERED")
    setup = issue_setup(run, pivot.pivot_date, RULE_VERSION, levels, reasons)
    return SupportReboundResult(
        SetupDecision(SetupStatus.CONFIRMED, reasons, setup), evidence
    )


def _decision(
    status: SetupStatus, reason: str, evidence: ReboundEvidence | None = None
) -> SupportReboundResult:
    return SupportReboundResult(SetupDecision(status, (reason,)), evidence)
