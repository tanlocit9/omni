"""Value types for the synthetic, offline Market Structure input."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from app.market_structure.contract import ResearchInput


class SessionState(StrEnum):
    CLOSED = "CLOSED"
    CONFIRMED_NO_TRADE = "CONFIRMED_NO_TRADE"
    UNKNOWN_CALENDAR = "UNKNOWN_CALENDAR"
    UNKNOWN_LISTING = "UNKNOWN_LISTING"
    EXPECTED = "EXPECTED"
    AWAITING_EOD = "AWAITING_EOD"
    MISSING_EOD = "MISSING_EOD"
    INVALID_BAR = "INVALID_BAR"
    VALID_BAR = "VALID_BAR"


class PriceBasis(StrEnum):
    ADJUSTED = "ADJUSTED"
    RAW = "RAW"


class SwingDirection(StrEnum):
    HIGH = "HIGH"
    LOW = "LOW"


@dataclass(frozen=True)
class Listing:
    instrument_id: str
    listing_id: str
    exchange: str
    code: str


@dataclass(frozen=True)
class EodVersion:
    """Pinned synthetic EOD bytes and adjustment data available by known_at."""

    exchange: str
    code: str
    data_version: str
    covered_dates: frozenset[date]
    known_at: datetime
    adjustment_vintage: str
    currency: str
    units_per_price: int


@dataclass(frozen=True)
class Ohlc:
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True)
class EodBar:
    listing: Listing
    business_date: date
    version: EodVersion
    known_at: datetime
    adjusted: Ohlc
    raw: Ohlc | None = None
    volume_shares: int | None = None


@dataclass(frozen=True)
class Session:
    business_date: date
    state: SessionState
    listing: Listing | None = None
    expected_eod_at: datetime | None = None
    evidence_known_at: datetime | None = None


@dataclass(frozen=True)
class Observation:
    session: Session
    state: SessionState
    bar: EodBar | None = None


@dataclass(frozen=True)
class Swing:
    direction: SwingDirection
    price: float
    basis: PriceBasis
    pivot_date: date
    confirmed_date: date | None
    confirmed_at: datetime | None
    rule_version: str
    parameter_version: str
    source_versions: tuple[EodVersion, ...]


class SwingCandidate(Protocol):
    """Detect swings using the visible observations and their session boundaries."""

    # The protocol declares a signature. Its candidates provide the behavior.
    def detect(  # pragma: no branch
        self,
        research: ResearchInput,
        atr_by_date: Sequence[tuple[date, float]] = (),
    ) -> Sequence[Swing]: ...
