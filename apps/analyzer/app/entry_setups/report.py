"""Build an immutable offline report from the setup and observed evidence."""

from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime
from enum import StrEnum
from hashlib import sha256
from typing import Any

from app.entry_setups.contract import freeze_first_touch_window
from app.entry_setups.models import (
    FirstTouchOutcome,
    IssuedSetup,
    SetupDecision,
    SetupLevels,
    SetupStatus,
)
from app.market_structure.classification import StructureState
from app.market_structure.contract import ResearchCutoff, require_aware
from app.market_structure.models import EodVersion, PriceBasis, SessionState
from app.market_structure.offline_runner import _canonical_json
from app.market_structure.snapshot import StructureSnapshot, _basis
from app.market_structure.zones import PriceZone

REPORT_VERSION = "entry-research-report-v1"


class ReportEvent(StrEnum):
    SETUP_DECISION = "SETUP_DECISION"
    SETUP_CONFIRMED = "SETUP_CONFIRMED"
    FIRST_TOUCH_OUTCOME = "FIRST_TOUCH_OUTCOME"


class PriceFreshness(StrEnum):
    CURRENT = "CURRENT"
    AWAITING_EOD = "AWAITING_EOD"
    UNAVAILABLE = "UNAVAILABLE"
    INCOMPATIBLE_BASIS = "INCOMPATIBLE_BASIS"


@dataclass(frozen=True)
class EntryReport:
    event_id: str
    event_type: ReportEvent
    instrument_id: str
    as_of: ResearchCutoff
    generated_at: datetime
    strategy_version: str
    setup_status: SetupStatus
    reason_codes: tuple[str, ...]
    setup_id: str | None
    pattern_date: date | None
    issuance: ResearchCutoff | None
    levels: SetupLevels | None
    snapshot_run_id: str
    setup_run_id: str | None
    price_basis: PriceBasis
    currency: str | None
    units_per_price: int | None
    current_price: float | None
    freshness: PriceFreshness
    structure_state: StructureState
    zones: tuple[PriceZone, ...]
    setup_input_versions: tuple[EodVersion, ...]
    snapshot_input_versions: tuple[EodVersion, ...]
    evidence: FirstTouchOutcome | None
    report_version: str = REPORT_VERSION


def build_report(
    decision: SetupDecision,
    snapshot: StructureSnapshot,
    generated_at: datetime,
    *,
    strategy_version: str,
    outcome: FirstTouchOutcome | None = None,
) -> EntryReport:
    """Keep a setup decision distinct from first-touch and report generation time."""
    require_aware(generated_at)
    if generated_at < snapshot.cutoff.as_of_at:
        raise ValueError(
            "Report generation time must be on or after the snapshot cutoff"
        )
    if not strategy_version.strip():
        raise ValueError("Report requires a strategy version")
    setup = decision.issued
    if (decision.status == SetupStatus.CONFIRMED) != (setup is not None):
        raise ValueError("An issued setup must match a confirmed decision")
    if setup is not None and (
        setup.instrument_id != snapshot.instrument_id
        or setup.rule_version != strategy_version
        or setup.issuance.as_of_at > snapshot.cutoff.as_of_at
        or setup.price_basis != PriceBasis.ADJUSTED
        or setup.reason_codes != decision.reason_codes
    ):
        raise ValueError("Issued setup does not match the report context")
    if outcome is not None:
        if setup is None:
            raise ValueError("Outcome requires an issued setup")
        window = freeze_first_touch_window(
            setup, outcome.window.calendar_version, outcome.window.sessions
        )
        if (
            window != outcome.window
            or not setup.issuance.as_of_at
            <= outcome.observed_at.as_of_at
            <= snapshot.cutoff.as_of_at
        ):
            raise ValueError("Outcome does not match the report setup or cutoff")

    price, currency, units, freshness = _price_context(snapshot, setup)
    event = ReportEvent.SETUP_DECISION
    if outcome is not None:
        event = ReportEvent.FIRST_TOUCH_OUTCOME
    elif setup is not None:
        event = ReportEvent.SETUP_CONFIRMED
    report = EntryReport(
        event_id="",
        event_type=event,
        instrument_id=snapshot.instrument_id,
        as_of=snapshot.cutoff,
        generated_at=generated_at,
        strategy_version=strategy_version,
        setup_status=decision.status,
        reason_codes=decision.reason_codes,
        setup_id=setup.setup_id if setup else None,
        pattern_date=setup.pattern_date if setup else None,
        issuance=setup.issuance if setup else None,
        levels=setup.levels if setup else None,
        snapshot_run_id=snapshot.run_id,
        setup_run_id=setup.run_id if setup else None,
        price_basis=PriceBasis.ADJUSTED,
        currency=currency,
        units_per_price=units,
        current_price=price,
        freshness=freshness,
        structure_state=snapshot.classification.state,
        zones=snapshot.zones,
        setup_input_versions=setup.input_versions if setup else (),
        snapshot_input_versions=snapshot.source_versions,
        evidence=outcome,
    )
    identity = asdict(report)
    del identity["generated_at"], identity["event_id"]
    return replace(
        report, event_id=sha256(_canonical_json(_utc_identity(identity))).hexdigest()
    )


def _utc_identity(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.astimezone(UTC)
    if isinstance(value, dict):
        return {key: _utc_identity(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return tuple(_utc_identity(item) for item in value)
    return value


def _price_context(
    snapshot: StructureSnapshot, setup: IssuedSetup | None
) -> tuple[float | None, str | None, int | None, PriceFreshness]:
    setup_bases = (
        {
            _basis(version)
            for version in setup.input_versions
            if setup.issuance.as_of_date in version.covered_dates
            and version.known_at <= setup.issuance.as_of_at
        }
        if setup
        else set()
    )
    basis = next(iter(setup_bases)) if len(setup_bases) == 1 else None
    currency, units = basis[:2] if basis is not None else (None, None)
    bar = snapshot.cutoff_bar
    if bar is None:
        freshness = (
            PriceFreshness.AWAITING_EOD
            if snapshot.cutoff_session_state == SessionState.AWAITING_EOD
            else PriceFreshness.UNAVAILABLE
        )
        return None, currency, units, freshness
    if setup is not None and _basis(bar.version) != basis:
        return None, currency, units, PriceFreshness.INCOMPATIBLE_BASIS
    return (
        bar.adjusted.close,
        bar.version.currency,
        bar.version.units_per_price,
        PriceFreshness.CURRENT,
    )
