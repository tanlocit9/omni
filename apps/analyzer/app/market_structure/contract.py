"""The versioned input and cutoff contract for synthetic research."""

from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
from zoneinfo import ZoneInfo

from app.market_structure.models import EodBar, EodVersion, Observation, SessionState

RESEARCH_INPUT_VERSION = "research-input-v1"
EXCHANGE_ZONE = ZoneInfo("Asia/Ho_Chi_Minh")


def require_aware(value: datetime) -> None:
    if value.utcoffset() is None:
        raise ValueError("Availability and cutoff timestamps must include a time zone")


@dataclass(frozen=True)
class ResearchCutoff:
    as_of_date: date
    as_of_at: datetime

    def __post_init__(self) -> None:
        require_aware(self.as_of_at)
        if self.as_of_at.astimezone(EXCHANGE_ZONE).date() != self.as_of_date:
            raise ValueError("Cutoff timestamp must fall on the local as-of date")

    def includes(self, business_date: date, known_at: datetime) -> bool:
        require_aware(known_at)
        return business_date <= self.as_of_date and known_at <= self.as_of_at


@dataclass(frozen=True)
class FixtureManifest:
    cohort_id: str
    fixture_revision: str
    calendar_revision: str
    listing_revision: str
    content_sha256: str

    def verify_content(self, payload: bytes) -> None:
        if sha256(payload).hexdigest() != self.content_sha256:
            raise ValueError("Fixture content does not match the pinned digest")


@dataclass(frozen=True)
class AvailableBar:
    bar: EodBar
    available_at: datetime
    preceding_evidence_known_at: datetime | None = None


def window_available_at(window: tuple[AvailableBar, ...]) -> datetime:
    """Include evidence for skipped sessions only when the window spans them."""
    available_at = max(item.available_at for item in window)
    for item in window[1:]:
        if item.preceding_evidence_known_at is not None:
            available_at = max(available_at, item.preceding_evidence_known_at)
    return available_at


@dataclass(frozen=True)
class ResearchInput:
    manifest: FixtureManifest
    instrument_id: str
    cutoff: ResearchCutoff
    eod_versions: tuple[EodVersion, ...]
    observations: tuple[Observation, ...]

    @property
    def contract_version(self) -> str:
        return RESEARCH_INPUT_VERSION

    @property
    def visible_bars(self) -> tuple[EodBar, ...]:
        return tuple(row.bar for row in self.observations if row.bar is not None)

    def bar_segments(self) -> tuple[tuple[AvailableBar, ...], ...]:
        """Keep known non-trading days out of windows and break on uncertain inputs."""
        segments: list[tuple[AvailableBar, ...]] = []
        current: list[AvailableBar] = []
        skipped_known_at: datetime | None = None
        for observation in self.observations:
            evidence_known_at = observation.session.evidence_known_at
            if observation.state in (
                SessionState.CLOSED,
                SessionState.CONFIRMED_NO_TRADE,
            ):
                if current and evidence_known_at is not None:
                    skipped_known_at = max(
                        skipped_known_at or evidence_known_at, evidence_known_at
                    )
                continue

            bar = observation.bar
            due = observation.session.expected_eod_at
            if (
                observation.state != SessionState.VALID_BAR
                or bar is None
                or due is None
            ):
                if current:
                    segments.append(tuple(current))
                    current = []
                skipped_known_at = None
                continue

            if current and _price_basis(current[-1].bar) != _price_basis(bar):
                segments.append(tuple(current))
                current = []
                skipped_known_at = None
            available_at = max(
                bar.known_at,
                bar.version.known_at,
                due,
                evidence_known_at or due,
            )
            current.append(AvailableBar(bar, available_at, skipped_known_at))
            skipped_known_at = None

        if current:
            segments.append(tuple(current))
        return tuple(segments)

    def require_cutoff_bar(self) -> EodBar:
        for row in self.observations:
            if row.session.business_date == self.cutoff.as_of_date:
                if row.bar is not None:
                    return row.bar
                reason = row.state
                break
        else:
            reason = SessionState.MISSING_EOD
        raise ValueError(f"INPUT_DATE_NOT_COVERED: {self.cutoff.as_of_date}; {reason}")


def _price_basis(bar: EodBar) -> tuple[str, str, int, str]:
    version = bar.version
    return (
        bar.listing.instrument_id,
        version.currency,
        version.units_per_price,
        version.adjustment_vintage,
    )
