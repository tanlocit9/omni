"""Resolve sessions from pinned synthetic calendar and listing evidence."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

from app.market_structure.contract import FixtureManifest, ResearchCutoff, require_aware
from app.market_structure.models import Listing, Session, SessionState


@dataclass(frozen=True)
class SessionRequest:
    business_date: date
    exchange: str


@dataclass(frozen=True)
class CalendarDay:
    request: SessionRequest
    revision: str
    known_at: datetime
    expected_eod_at: datetime | None

    def __post_init__(self) -> None:
        require_aware(self.known_at)
        if self.expected_eod_at is not None:
            require_aware(self.expected_eod_at)


@dataclass(frozen=True)
class ListingFact:
    instrument_id: str
    starts_on: date
    ends_before: date
    revision: str
    known_at: datetime
    evidence_id: str
    listing: Listing | None

    def __post_init__(self) -> None:
        require_aware(self.known_at)
        if self.starts_on >= self.ends_before or not self.evidence_id.strip():
            raise ValueError("Listing fact needs a non-empty interval and evidence")
        if self.listing and self.listing.instrument_id != self.instrument_id:
            raise ValueError("Listing does not belong to the instrument")


def resolve_sessions(
    instrument_id: str,
    cutoff: ResearchCutoff,
    manifest: FixtureManifest,
    requests: Iterable[SessionRequest],
    calendar: Iterable[CalendarDay],
    listing_facts: Iterable[ListingFact],
) -> tuple[Session, ...]:
    calendar_index: dict[SessionRequest, CalendarDay] = {}
    for day in calendar:
        if day.revision != manifest.calendar_revision:
            raise ValueError("Calendar fact has the wrong revision")
        if cutoff.includes(day.request.business_date, day.known_at):
            if day.request in calendar_index:
                raise ValueError("Duplicate calendar session")
            calendar_index[day.request] = day

    visible_facts = []
    for fact in listing_facts:
        if fact.revision != manifest.listing_revision:
            raise ValueError("Listing fact has the wrong revision")
        if fact.instrument_id == instrument_id and fact.known_at <= cutoff.as_of_at:
            visible_facts.append(fact)

    requested = sorted(
        (request for request in requests if request.business_date <= cutoff.as_of_date),
        key=lambda request: request.business_date,
    )
    if len({request.business_date for request in requested}) != len(requested):
        raise ValueError("Request at most one exchange per instrument and date")

    return tuple(
        _resolve_session(request, calendar_index.get(request), visible_facts)
        for request in requested
    )


def _resolve_session(
    request: SessionRequest,
    day: CalendarDay | None,
    listing_facts: list[ListingFact],
) -> Session:
    business_date = request.business_date
    if day is None:
        return Session(business_date, SessionState.UNKNOWN_CALENDAR)
    if day.expected_eod_at is None:
        return Session(
            business_date, SessionState.CLOSED, evidence_known_at=day.known_at
        )

    matching = [
        fact
        for fact in listing_facts
        if fact.starts_on <= business_date < fact.ends_before
    ]
    if len(matching) != 1:
        return Session(business_date, SessionState.UNKNOWN_LISTING)
    fact = matching[0]
    listing = fact.listing
    evidence_known_at = max(day.known_at, fact.known_at)
    if listing is None:
        return Session(
            business_date,
            SessionState.CONFIRMED_NO_TRADE,
            evidence_known_at=evidence_known_at,
        )
    if listing.exchange != request.exchange:
        return Session(business_date, SessionState.UNKNOWN_LISTING)

    return Session(
        business_date,
        SessionState.EXPECTED,
        listing,
        day.expected_eod_at,
        evidence_known_at,
    )
