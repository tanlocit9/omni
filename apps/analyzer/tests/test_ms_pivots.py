from datetime import date, datetime, timedelta

import pytest

from app.market_structure.contract import FixtureManifest, ResearchCutoff, ResearchInput
from app.market_structure.models import (
    EodBar,
    EodVersion,
    Listing,
    Observation,
    Ohlc,
    PriceBasis,
    Session,
    SessionState,
    SwingDirection,
)
from app.market_structure.pivots import ConfirmedPivots
from tests.ms_fixtures import at

START = date(2026, 12, 1)
INSTRUMENT = "synthetic-pivots"
HNX = Listing(INSTRUMENT, "pivot-hnx", "HNX", "ZXP")
HOSE = Listing(INSTRUMENT, "pivot-hose", "HOSE", "ZXP")
MANIFEST = FixtureManifest("pivot-tests", "v1", "cal-v1", "listing-v1", "synthetic")


def _day(index: int) -> date:
    return START + timedelta(days=index - 1)


def _research(
    highs: tuple[int, ...],
    *,
    lows: tuple[int, ...] | None = None,
    cutoff_index: int | None = None,
    cutoff_hour: int = 18,
    session_states: dict[int, SessionState] | None = None,
    known_at: dict[int, datetime] | None = None,
    transfer_at: int | None = None,
) -> ResearchInput:
    cutoff_date = _day(cutoff_index or len(highs) or 1)
    cutoff = ResearchCutoff(cutoff_date, at(cutoff_date, cutoff_hour))
    dates = tuple(_day(index) for index in range(1, len(highs) + 1))
    versions = tuple(
        EodVersion(
            listing.exchange,
            listing.code,
            f"fixture-eod-{listing.exchange.lower()}",
            frozenset(dates),
            at(START, 8),
            "fixture-adjusted-v1",
            "VND",
            1,
        )
        for listing in (HNX, HOSE)
    )
    observations = []
    states = session_states or {}
    availability = known_at or {}
    for index, (day, high) in enumerate(zip(dates, highs, strict=True), 1):
        if day > cutoff_date:
            break
        listing, version = (
            (HOSE, versions[1])
            if transfer_at and index >= transfer_at
            else (HNX, versions[0])
        )
        due = at(day, 15)
        instant = availability.get(index, at(day, 16))
        state = states.get(index, SessionState.VALID_BAR)
        if state in {SessionState.CLOSED, SessionState.CONFIRMED_NO_TRADE}:
            observations.append(Observation(Session(day, state), state))
            continue
        session = Session(day, SessionState.EXPECTED, listing, due)
        if state == SessionState.VALID_BAR and instant > cutoff.as_of_at:
            state = SessionState.MISSING_EOD
        if state != SessionState.VALID_BAR:
            observations.append(Observation(session, state))
            continue
        low = lows[index - 1] if lows is not None else 5
        adjusted = Ohlc(8, high, low, 8)
        raw = Ohlc(80, high * 10, low * 10, 80)
        observations.append(
            Observation(
                session, state, EodBar(listing, day, version, instant, adjusted, raw)
            )
        )
    return ResearchInput(MANIFEST, INSTRUMENT, cutoff, versions, tuple(observations))


def test_default_pivot_locks_only_when_right_window_is_known() -> None:
    highs = (10, 11, 15, 12, 11, 30)
    candidate = ConfirmedPivots()
    before = candidate.evaluate(_research(highs, cutoff_index=4, transfer_at=4))
    assert before.confirmed == ()
    assert before.trailing_leg.anchor is None
    assert before.trailing_leg.through == _day(4)

    research = _research(highs, cutoff_index=5, transfer_at=4)
    (pivot,) = candidate.detect(research)
    assert (pivot.direction, pivot.price, pivot.basis) == (
        SwingDirection.HIGH,
        15,
        PriceBasis.ADJUSTED,
    )
    assert pivot.pivot_date == _day(3)
    assert pivot.confirmed_date == _day(5)
    assert pivot.confirmed_at == at(_day(5), 16)
    assert pivot.parameter_version == "k=2"
    assert pivot.source_versions == research.eod_versions
    assert candidate.detect(_research(highs, transfer_at=4)) == (pivot,)
    assert candidate.evaluate(research).trailing_leg.anchor == pivot


def test_plateau_keeps_first_eligible_high_and_suppresses_next_high() -> None:
    highs = (10, 11, 15, 15, 11, 16, 12, 11)
    (pivot,) = ConfirmedPivots().detect(_research(highs))
    assert (pivot.pivot_date, pivot.confirmed_date, pivot.price) == (
        _day(3),
        _day(5),
        15,
    )


@pytest.mark.parametrize(
    "state", [SessionState.CLOSED, SessionState.CONFIRMED_NO_TRADE]
)
def test_confirmed_non_trading_days_do_not_consume_right_window(
    state: SessionState,
) -> None:
    highs = (10, 11, 15, 12, 11, 10)
    (pivot,) = ConfirmedPivots().detect(_research(highs, session_states={4: state}))
    assert (pivot.pivot_date, pivot.confirmed_date) == (_day(3), _day(6))


def test_expected_missing_bar_breaks_window() -> None:
    research = _research(
        (10, 11, 15, 12, 11, 10), session_states={4: SessionState.MISSING_EOD}
    )
    assert ConfirmedPivots().detect(research) == ()


def test_ambiguous_center_needs_prior_direction() -> None:
    candidate = ConfirmedPivots(k=1)
    assert candidate.detect(_research((10, 12, 10), lows=(7, 4, 7))) == ()

    result = candidate.detect(_research((10, 14, 11, 15, 12), lows=(7, 7, 7, 4, 7)))
    assert [(pivot.pivot_date, pivot.direction, pivot.price) for pivot in result] == [
        (_day(2), SwingDirection.HIGH, 14),
        (_day(4), SwingDirection.LOW, 4),
    ]
    assert all(pivot.parameter_version == "k=1" for pivot in result)


def test_window_max_availability_can_be_later_than_rightmost_bar() -> None:
    candidate = ConfirmedPivots()
    highs = (10, 11, 15, 12, 11)
    late = {4: at(_day(5), 17)}
    assert candidate.detect(_research(highs, cutoff_hour=16, known_at=late)) == ()
    (pivot,) = candidate.detect(_research(highs, known_at=late))
    assert pivot.confirmed_date == _day(5)
    assert pivot.confirmed_at == late[4]


def test_late_fill_cannot_back_insert_before_an_already_confirmed_pivot() -> None:
    candidate = ConfirmedPivots(k=1)
    highs = (10, 11, 12, 10, 16, 10)
    lows = (7, 4, 7, 7, 7, 7)
    late = {3: at(_day(6), 17)}
    before = candidate.detect(
        _research(highs, lows=lows, cutoff_hour=16, known_at=late)
    )
    assert [(pivot.pivot_date, pivot.direction) for pivot in before] == [
        (_day(5), SwingDirection.HIGH)
    ]
    assert candidate.detect(_research(highs, lows=lows, known_at=late)) == before


def test_empty_progress_and_invalid_configuration() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        ConfirmedPivots(k=0)
    empty = ConfirmedPivots().evaluate(_research(()))
    assert empty.confirmed == ()
    assert empty.trailing_leg.anchor is None
    assert empty.trailing_leg.through is None
