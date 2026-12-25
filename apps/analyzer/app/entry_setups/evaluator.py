"""Evaluate adjusted-price barriers over a frozen five-session horizon."""

from app.entry_setups.contract import freeze_first_touch_window
from app.entry_setups.models import (
    FirstTouchOutcome,
    IssuedSetup,
    ObservationWindow,
    OutcomeStatus,
)
from app.market_structure.contract import ResearchInput
from app.market_structure.models import EodVersion, PriceBasis, SessionState
from app.market_structure.snapshot import _basis


def evaluate_first_touch(
    setup: IssuedSetup, window: ObservationWindow, research: ResearchInput
) -> FirstTouchOutcome:
    """Return the first observable touch without treating a price touch as a fill."""
    expected_window = freeze_first_touch_window(
        setup, window.calendar_version, window.sessions
    )
    cutoff = research.cutoff
    if (
        window != expected_window
        or research.instrument_id != setup.instrument_id
        or research.manifest.calendar_revision != window.calendar_version
        or cutoff.as_of_at < setup.issuance.as_of_at
        or setup.price_basis != PriceBasis.ADJUSTED
    ):
        raise ValueError("Observation must match the issued setup, calendar and cutoff")

    issuance_bases = {
        _basis(version)
        for version in setup.input_versions
        if setup.issuance.as_of_date in version.covered_dates
        and version.known_at <= setup.issuance.as_of_at
    }
    observations = {row.session.business_date: row for row in research.observations}
    visible_versions = set(research.eod_versions)
    consulted: dict[EodVersion, None] = {}
    for elapsed, day in enumerate(window.sessions, start=1):
        if day > cutoff.as_of_date:
            return FirstTouchOutcome(
                window, cutoff, OutcomeStatus.PENDING, tuple(consulted)
            )

        row = observations.get(day)
        if row is not None:
            if row.state == SessionState.AWAITING_EOD:
                return FirstTouchOutcome(
                    window, cutoff, OutcomeStatus.PENDING, tuple(consulted)
                )
            known_at = row.session.evidence_known_at
            if row.state == SessionState.CONFIRMED_NO_TRADE and (
                known_at is not None and cutoff.includes(day, known_at)
            ):
                continue

        bar = (
            row.bar if row is not None and row.state == SessionState.VALID_BAR else None
        )
        if (
            bar is None
            or bar.business_date != day
            or bar.listing.instrument_id != setup.instrument_id
            or bar.version not in visible_versions
            or day not in bar.version.covered_dates
            or not cutoff.includes(day, max(bar.known_at, bar.version.known_at))
            or issuance_bases != {_basis(bar.version)}
        ):
            return FirstTouchOutcome(
                window, cutoff, OutcomeStatus.WAITING_FOR_EOD, tuple(consulted)
            )

        consulted[bar.version] = None
        target = bar.adjusted.high >= setup.levels.target
        invalidation = bar.adjusted.low <= setup.levels.invalidation
        if target and invalidation:
            status = OutcomeStatus.AMBIGUOUS
        elif target:
            status = OutcomeStatus.TARGET_HIT
        elif invalidation:
            status = OutcomeStatus.INVALIDATED
        else:
            continue
        return FirstTouchOutcome(window, cutoff, status, tuple(consulted), day, elapsed)

    return FirstTouchOutcome(
        window,
        cutoff,
        OutcomeStatus.EXPIRED,
        tuple(consulted),
        window.sessions[-1],
        len(window.sessions),
    )
