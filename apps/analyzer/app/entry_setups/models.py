"""Internal, version-pinned types for offline entry research."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import EodBar, EodVersion, PriceBasis

CONTRACT_VERSION = "entry-research-v1"
FIRST_TOUCH_HORIZON = 5


class SetupStatus(StrEnum):
    WATCHING = "WATCHING"
    CONFIRMED = "CONFIRMED"
    INVALIDATED = "INVALIDATED"
    EXPIRED = "EXPIRED"
    NO_SETUP = "NO_SETUP"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class OutcomeStatus(StrEnum):
    PENDING = "PENDING"
    WAITING_FOR_EOD = "WAITING_FOR_EOD"
    TARGET_HIT = "TARGET_HIT"
    INVALIDATED = "INVALIDATED"
    AMBIGUOUS = "AMBIGUOUS"
    EXPIRED = "EXPIRED"


class ExecutionStatus(StrEnum):
    PENDING = "PENDING"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    NO_FILL = "NO_FILL"
    FILLED = "FILLED"
    EXITED = "EXITED"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass(frozen=True)
class SetupLevels:
    entry_low: float
    entry_high: float
    target: float
    invalidation: float


@dataclass(frozen=True)
class IssuedSetup:
    setup_id: str
    instrument_id: str
    pattern_date: date
    issuance: ResearchCutoff
    rule_version: str
    levels: SetupLevels
    reason_codes: tuple[str, ...]
    run_id: str
    calendar_version: str
    input_versions: tuple[EodVersion, ...]
    price_basis: PriceBasis = PriceBasis.ADJUSTED
    version: str = CONTRACT_VERSION


@dataclass(frozen=True)
class SetupDecision:
    status: SetupStatus
    reason_codes: tuple[str, ...]
    issued: IssuedSetup | None = None


@dataclass(frozen=True)
class ObservationWindow:
    """The exact post-issuance exchange trading sessions frozen by the caller."""

    setup_id: str
    calendar_version: str
    sessions: tuple[date, ...]


@dataclass(frozen=True)
class FirstTouchOutcome:
    window: ObservationWindow
    observed_at: ResearchCutoff
    status: OutcomeStatus
    input_versions: tuple[EodVersion, ...]
    resolution_date: date | None = None
    elapsed_sessions: int | None = None
    mfe_ratio: float | None = None
    mae_ratio: float | None = None


@dataclass(frozen=True)
class ExecutionPolicy:
    """References to approved rules scoped to the simulated venue and dates."""

    exchange: str
    fee_version: str
    tax_version: str
    slippage_version: str
    settlement_version: str
    market_rules_version: str


@dataclass(frozen=True)
class RawExecutionEvidence:
    """A frozen raw bar and versioned mapping of setup levels into its units."""

    bar: EodBar
    setup_id: str
    conversion_version: str
    raw_per_adjusted: float
    known_at: datetime


@dataclass(frozen=True)
class ExecutionResult:
    window: ObservationWindow
    observed_at: ResearchCutoff
    status: ExecutionStatus
    policy: ExecutionPolicy
    input_versions: tuple[EodVersion, ...]
    reason_codes: tuple[str, ...]
    fill_date: date | None = None
    fill_raw_price: float | None = None
    exit_date: date | None = None
    exit_raw_price: float | None = None
    net_return_ratio: float | None = None
    price_basis: PriceBasis = PriceBasis.RAW
