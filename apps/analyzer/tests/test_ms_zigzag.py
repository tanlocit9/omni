from datetime import date, timedelta

import pytest

from app.market_structure.contract import FixtureManifest, ResearchCutoff, ResearchInput
from app.market_structure.eod_adapter import adapt_eod
from app.market_structure.models import EodBar, EodVersion, Ohlc, Session, SessionState
from app.market_structure.volatility import calculate_volatility
from app.market_structure.zigzag import AtrZigZag
from tests.ms_fixtures import HNX, HOSE, INSTRUMENT, at

START = date(2030, 1, 1)
BASE = Ohlc(100, 101, 99, 100)
RISE = Ohlc(105, 106, 104, 105)
TIE = Ohlc(105, 106, 103, 104)
FALL = Ohlc(104, 105, 100, 101)
LOW = Ohlc(100, 101, 97, 98)
RISE_AGAIN = Ohlc(102, 104, 98, 103)


def _day(number: int) -> date:
    return START + timedelta(days=number - 1)


def _research(
    series: list[Ohlc | SessionState],
    *,
    cutoff_bar: int | None = None,
    transfer_bar: int | None = None,
) -> ResearchInput:
    dates = frozenset(_day(n) for n in range(1, len(series) + 1))
    listings = (HNX, HOSE) if transfer_bar is not None else (HNX,)
    versions = tuple(
        EodVersion(
            listing.exchange,
            listing.code,
            f"zigzag-{listing.exchange}",
            dates,
            at(START, 8),
            "synthetic-adjusted-v1",
            "VND",
            1,
        )
        for listing in listings
    )
    sessions = []
    bars = []
    for number, row in enumerate(series, 1):
        day = _day(number)
        if isinstance(row, SessionState):
            sessions.append(Session(day, row))
            continue
        partition = int(transfer_bar is not None and number >= transfer_bar)
        listing = listings[partition]
        sessions.append(Session(day, SessionState.EXPECTED, listing, at(day, 16)))
        bars.append(EodBar(listing, day, versions[partition], at(day, 16), row))

    as_of = _day(cutoff_bar if cutoff_bar is not None else len(series))
    return adapt_eod(
        FixtureManifest("zigzag", "v1", "calendar", "listing", "0" * 64),
        INSTRUMENT,
        ResearchCutoff(as_of, at(as_of, 18)),
        sessions,
        versions,
        bars,
    )


def test_warmup_and_zero_atr_do_not_create_candidates() -> None:
    zigzag = AtrZigZag()
    warmup = zigzag.evaluate(_research([BASE] * 13))
    zero = zigzag.evaluate(_research([Ohlc(100, 100, 100, 100)] * 16))
    assert warmup.confirmed == warmup.provisional == ()
    assert zero == warmup


def test_reversal_confirms_after_frozen_atr_threshold_and_keeps_first_tie() -> None:
    series = [BASE] * 14 + [RISE, TIE, FALL, LOW, RISE_AGAIN]
    zigzag = AtrZigZag()
    pending = zigzag.evaluate(_research(series, cutoff_bar=16))
    assert [s.direction.value for s in pending.confirmed] == ["LOW"]
    (candidate,) = pending.provisional
    assert (candidate.pivot_date, candidate.price, candidate.confirmed_at) == (
        _day(15),
        106,
        None,
    )

    result = zigzag.evaluate(_research(series))
    assert [
        (s.direction.value, s.pivot_date, s.confirmed_date, s.price)
        for s in result.confirmed
    ] == [
        ("LOW", _day(14), _day(15), 99),
        ("HIGH", _day(15), _day(17), 106),
        ("LOW", _day(18), _day(19), 97),
    ]
    assert result.confirmed[:1] == pending.confirmed
    assert result.confirmed[1].confirmed_at == at(_day(17), 16)
    assert result.confirmed[1].basis.value == "ADJUSTED"
    assert result.confirmed[1].parameter_version == "atr_multiplier=2"
    assert AtrZigZag(3).detect(_research(series)) != result.confirmed


def test_same_bar_new_extreme_and_reversal_cannot_confirm_that_bar() -> None:
    outside = Ohlc(105, 110, 96, 98)
    series = [BASE] * 14 + [RISE, outside, FALL]
    zigzag = AtrZigZag()
    pending = zigzag.evaluate(_research(series, cutoff_bar=16))
    assert len(pending.confirmed) == 1
    assert pending.provisional[0].price == 110
    high = zigzag.detect(_research(series))[-1]
    assert (high.pivot_date, high.confirmed_date) == (_day(16), _day(17))


def test_no_trade_keeps_window_and_missing_session_restarts_atr() -> None:
    zigzag = AtrZigZag()
    initial = [BASE] * 14 + [RISE]
    halt = _research(initial + [SessionState.CONFIRMED_NO_TRADE, FALL])
    missing = _research(initial + [SessionState.MISSING_EOD, FALL])
    halted = zigzag.evaluate(halt)
    interrupted = zigzag.evaluate(missing)
    assert halted.confirmed[-1].direction.value == "HIGH"
    assert interrupted.confirmed == halted.confirmed[:1]
    assert interrupted.provisional == ()


def test_ambiguous_seed_leaves_both_directions_provisional() -> None:
    series = [BASE] * 13 + [Ohlc(100, 110, 90, 100), BASE]
    result = AtrZigZag().evaluate(_research(series))
    assert result.confirmed == ()
    assert {s.direction.value: s.price for s in result.provisional} == {
        "HIGH": 110,
        "LOW": 90,
    }


def test_confirmation_carries_atr_lineage_across_compatible_listings() -> None:
    research = _research([BASE] * 14 + [RISE, FALL], transfer_bar=16)
    atr = tuple(
        (row.business_date, row.atr_14)
        for row in calculate_volatility(research)
        if row.atr_14 is not None
    )
    high = AtrZigZag().detect(research, atr)[-1]
    assert high.direction.value == "HIGH"
    assert high.source_versions == research.eod_versions


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 0, -1])
def test_rejects_invalid_multiplier(value: float) -> None:
    with pytest.raises(ValueError, match="finite and positive"):
        AtrZigZag(value)


@pytest.mark.parametrize(
    "atr",
    [
        ((_day(14), 999),),
        ((_day(14), 2), (_day(14), 2)),
        ((_day(30), 2),),
    ],
)
def test_rejects_unpinned_or_duplicate_atr(atr: tuple[tuple[date, float], ...]) -> None:
    with pytest.raises(ValueError, match="does not match"):
        AtrZigZag().detect(_research([BASE] * 14), atr)
