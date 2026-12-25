from dataclasses import replace
from datetime import datetime

import pytest

from app.market_structure.calendar import SessionRequest, resolve_sessions
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import SessionState
from tests.ms_fixtures import (
    D23,
    D24,
    D25,
    D26,
    D27,
    HNX,
    HOSE,
    INSTRUMENT,
    at,
    transfer_fixture,
)


def test_transfer_keeps_instrument_and_resolves_exact_days() -> None:
    fixture = transfer_fixture()
    result = resolve_sessions(
        INSTRUMENT,
        fixture.cutoff,
        fixture.manifest,
        reversed(fixture.requests),
        fixture.calendar,
        fixture.facts,
    )
    assert [s.business_date for s in result] == [D23, D24, D25, D26, D27]
    assert [s.listing for s in result] == [HNX, HNX, None, HOSE, HOSE]
    assert result[2].state == SessionState.CONFIRMED_NO_TRADE
    assert result[3].expected_eod_at == at(D26, 16)


def test_explicit_holiday_and_missing_calendar_are_distinct() -> None:
    fixture = transfer_fixture()
    result = resolve_sessions(
        INSTRUMENT,
        fixture.cutoff,
        fixture.manifest,
        fixture.requests,
        (replace(fixture.calendar[0], expected_eod_at=None),),
        fixture.facts,
    )
    assert result[0].state == SessionState.CLOSED
    assert result[1].state == SessionState.UNKNOWN_CALENDAR


def test_cutoff_hides_future_dates_and_listing_information() -> None:
    fixture = transfer_fixture()
    facts = (*fixture.facts[:2], replace(fixture.facts[-1], known_at=at(D26, 18)))
    result = resolve_sessions(
        INSTRUMENT,
        ResearchCutoff(D26, at(D26, 17)),
        fixture.manifest,
        fixture.requests,
        fixture.calendar,
        facts,
    )
    assert result[-1].business_date == D26
    assert result[-1].state == SessionState.UNKNOWN_LISTING


def test_mismatched_or_conflicting_venue_is_unknown() -> None:
    fixture = transfer_fixture()
    wrong = SessionRequest(D23, "HOSE")
    days = (*fixture.calendar, replace(fixture.calendar[0], request=wrong))
    for requests, facts in [
        ((wrong,), fixture.facts),
        ((fixture.requests[0],), (*fixture.facts, fixture.facts[0])),
    ]:
        (session,) = resolve_sessions(
            INSTRUMENT,
            fixture.cutoff,
            fixture.manifest,
            requests,
            days,
            facts,
        )
        assert session.state == SessionState.UNKNOWN_LISTING


@pytest.mark.parametrize("target", ["listing", "calendar", "request", "calendar-dup"])
def test_calendar_rejects_ambiguous_or_unpinned_inputs(target: str) -> None:
    fixture = transfer_fixture()
    requests, days, facts = fixture.requests, fixture.calendar, fixture.facts
    if target == "listing":
        facts = (replace(facts[0], revision="wrong"),)
    elif target == "calendar":
        days = (replace(days[0], revision="wrong"),)
    elif target == "request":
        requests = (requests[0], requests[0])
    else:
        days = (days[0], days[0])
    with pytest.raises(ValueError):
        resolve_sessions(
            INSTRUMENT, fixture.cutoff, fixture.manifest, requests, days, facts
        )


def test_rejects_invalid_listing_evidence() -> None:
    fixture = transfer_fixture()
    first = fixture.facts[0]
    with pytest.raises(ValueError, match="interval and evidence"):
        replace(first, ends_before=first.starts_on)
    with pytest.raises(ValueError, match="does not belong"):
        replace(first, listing=replace(HNX, instrument_id="other"))
    with pytest.raises(ValueError, match="time zone"):
        replace(fixture.calendar[0], expected_eod_at=datetime(2026, 11, 23, 16))
