"""Construct setup evidence and validate the first-touch and execution boundary."""

from datetime import UTC, date
from hashlib import sha256
from math import isfinite

from app.entry_setups.models import (
    CONTRACT_VERSION,
    FIRST_TOUCH_HORIZON,
    ExecutionStatus,
    IssuedSetup,
    ObservationWindow,
    RawExecutionEvidence,
    SetupLevels,
)
from app.market_structure.contract import ResearchCutoff, require_aware
from app.market_structure.eod_adapter import _valid_bar
from app.market_structure.offline_runner import ResearchRun, _canonical_json


def issue_setup(
    run: ResearchRun,
    pattern_date: date,
    rule_version: str,
    levels: SetupLevels,
    reason_codes: tuple[str, ...],
) -> IssuedSetup:
    """Freeze a long setup already confirmed by its rule at the run cutoff."""
    research = run.research_input
    bar = research.require_cutoff_bar()
    cutoff = research.cutoff
    if pattern_date > cutoff.as_of_date:
        raise ValueError("Pattern date must be on or before issuance")
    if not rule_version.strip():
        raise ValueError("Setup rule version is required")

    prices = tuple(
        float(price)
        for price in (
            levels.invalidation,
            levels.entry_low,
            levels.entry_high,
            levels.target,
        )
    )
    invalidation, entry_low, entry_high, target = prices
    if (
        not all(map(isfinite, prices))
        or not 0 < invalidation < entry_low <= entry_high < target
    ):
        raise ValueError("Expected positive invalidation < entry range < target")

    versions = research.eod_versions
    if bar.version not in versions or not cutoff.includes(
        bar.business_date, bar.known_at
    ):
        raise ValueError("Issuance requires visible EOD in the pinned input")
    identity = {
        "contract": CONTRACT_VERSION,
        "instrument": research.instrument_id,
        "pattern_date": pattern_date,
        "issued_at": cutoff.as_of_at.astimezone(UTC),
        "rule": rule_version,
        "levels": prices,
        "run": run.run_id,
        "calendar": research.manifest.calendar_revision,
        "versions": sorted(
            (
                version.exchange,
                version.code,
                version.data_version,
                version.adjustment_vintage,
            )
            for version in versions
        ),
    }
    return IssuedSetup(
        setup_id=sha256(_canonical_json(identity)).hexdigest(),
        instrument_id=research.instrument_id,
        pattern_date=pattern_date,
        issuance=cutoff,
        rule_version=rule_version,
        levels=levels,
        reason_codes=reason_codes,
        run_id=run.run_id,
        calendar_version=research.manifest.calendar_revision,
        input_versions=versions,
    )


def freeze_first_touch_window(
    setup: IssuedSetup, calendar_version: str, sessions: tuple[date, ...]
) -> ObservationWindow:
    """Accept exact dates from the pinned exchange calendar for T+1 through T+5."""
    if calendar_version != setup.calendar_version:
        raise ValueError("Observation calendar must match the issuance calendar")
    if (
        len(sessions) != FIRST_TOUCH_HORIZON
        or tuple(sorted(set(sessions))) != sessions
        or sessions[0] <= setup.issuance.as_of_date
    ):
        raise ValueError(
            "Expected five distinct increasing trading dates after issuance"
        )
    return ObservationWindow(setup.setup_id, calendar_version, sessions)


def execution_input_status(
    setup: IssuedSetup,
    window: ObservationWindow,
    session: date,
    cutoff: ResearchCutoff,
    evidence: RawExecutionEvidence | None,
) -> ExecutionStatus | None:
    """Return a blocking state, or allow the simulator to evaluate the raw input."""
    if window.setup_id != setup.setup_id or session not in window.sessions:
        raise ValueError("Execution session must belong to the issued setup window")
    if cutoff.as_of_at <= setup.issuance.as_of_at or session > cutoff.as_of_date:
        return ExecutionStatus.PENDING
    if evidence is None or evidence.bar.raw is None:
        return ExecutionStatus.INSUFFICIENT_EVIDENCE

    bar = evidence.bar
    require_aware(evidence.known_at)
    if (
        evidence.setup_id != setup.setup_id
        or bar.listing.instrument_id != setup.instrument_id
        or bar.business_date != session
        or session not in bar.version.covered_dates
        or not cutoff.includes(
            session, max(bar.known_at, bar.version.known_at, evidence.known_at)
        )
        or not _valid_bar(bar)
        or not evidence.conversion_version.strip()
        or not isfinite(evidence.raw_per_adjusted)
        or evidence.raw_per_adjusted <= 0
    ):
        return ExecutionStatus.INSUFFICIENT_EVIDENCE
    return None
