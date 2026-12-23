from dataclasses import replace
from datetime import date, timedelta
from math import sqrt

import pytest

from app.market_structure.calendar import resolve_sessions
from app.market_structure.contract import FixtureManifest, ResearchCutoff, ResearchInput
from app.market_structure.eod_adapter import adapt_eod
from app.market_structure.models import EodBar, EodVersion, Ohlc, Session, SessionState
from app.market_structure.volatility import calculate_volatility
from tests.ms_fixtures import HNX, INSTRUMENT, at, transfer_fixture

BASE = Ohlc(100, 101, 99, 100)
START = date(2030, 1, 1)


def _research(
    series: list[Ohlc | SessionState],
    volumes: list[int | None] | None = None,
) -> ResearchInput:
    dates = [START + timedelta(days=index) for index in range(len(series))]
    cutoff = ResearchCutoff(dates[-1], at(dates[-1], 18))
    version = EodVersion(
        HNX.exchange,
        HNX.code,
        "fixture-volatility-v1",
        frozenset(
            day
            for day, value in zip(dates, series, strict=True)
            if isinstance(value, Ohlc)
        ),
        at(dates[0], 16),
        "fixture-adjustment",
        "VND",
        1,
    )
    sessions = []
    bars = []
    for idx, (day, value) in enumerate(zip(dates, series, strict=True)):
        if isinstance(value, Ohlc):
            volume = 10 if volumes is None else volumes[idx]
            sessions.append(Session(day, SessionState.EXPECTED, HNX, at(day, 16)))
            bars.append(
                EodBar(
                    HNX,
                    day,
                    version,
                    at(day, 16),
                    value,
                    raw=Ohlc(10, 11, 9, 10),
                    volume_shares=volume,
                )
            )
        else:
            sessions.append(Session(day, value))
    return adapt_eod(
        FixtureManifest("fixture", "v1", "calendar", "listing", "0" * 64),
        INSTRUMENT,
        cutoff,
        sessions,
        (version,),
        bars,
    )


def test_warmup_uses_14_true_ranges_and_exact_20_and_60_bar_windows() -> None:
    research = _research([BASE] * 61)
    rows = calculate_volatility(research)
    assert len(rows) == 61
    assert rows[0].source_versions == research.eod_versions
    assert rows[0].available_at == at(START, 16)
    assert rows[0].true_range == 2
    assert rows[12].atr_14 is None
    assert rows[13].atr_14 == 2
    assert rows[13].atr_pct == 0.02
    assert rows[18].rolling_high_20 is None
    assert rows[19].rolling_high_20 == 101
    assert rows[19].rolling_low_20 == 99
    assert rows[19].volume_ratio is None
    assert rows[19].return_volatility is None
    assert rows[20].volume_ratio == 1
    assert rows[20].return_volatility == 0
    assert rows[58].rolling_high_60 is None
    assert rows[59].rolling_high_60 == 101
    assert rows[59].rolling_low_60 == 99
    assert rows[-1].segment_observations == 61


def test_wilder_atr_carries_its_seed_into_the_next_bar() -> None:
    rows = calculate_volatility(_research([Ohlc(100, 105, 95, 100), *([BASE] * 60)]))
    assert rows[0].true_range == 10
    assert rows[13].atr_14 == pytest.approx(18 / 7)
    assert rows[14].atr_14 == pytest.approx(124 / 49)
    assert rows[19].rolling_high_20 == 105
    assert rows[20].rolling_high_20 == 101
    assert rows[59].rolling_low_60 == 95
    assert rows[60].rolling_low_60 == 99


def test_confirmed_halt_preserves_windows_but_missing_eod_breaks_them() -> None:
    gap_up = Ohlc(110, 112, 109, 110)
    before = [BASE] * 60
    volumes = [10] * 62 + [20]
    suspended = calculate_volatility(
        _research(
            [*before, SessionState.CLOSED, SessionState.CONFIRMED_NO_TRADE, gap_up],
            volumes,
        )
    )
    assert len(suspended) == 61
    current = suspended[-1]
    assert current.true_range == 12
    assert current.atr_14 == pytest.approx(19 / 7)
    assert current.atr_pct == pytest.approx(19 / 770)
    assert current.rolling_high_20 == current.rolling_high_60 == 112
    assert current.rolling_low_20 == current.rolling_low_60 == 99
    assert current.volume_ratio == 2
    assert current.return_volatility == pytest.approx(0.1 / sqrt(20))

    missing = calculate_volatility(
        _research([*before, SessionState.MISSING_EOD, SessionState.CLOSED, gap_up])
    )
    assert len(missing) == 61
    current = missing[-1]
    assert current.segment_observations == 1
    assert current.true_range == 3
    assert current.atr_14 is None
    assert current.rolling_high_20 is None
    assert current.volume_ratio is None
    assert current.return_volatility is None


def test_volume_zero_and_null_are_distinct_in_prior_only_window() -> None:
    rows = calculate_volatility(
        _research([BASE] * 43, [10] * 20 + [0, None] + [10] * 21)
    )
    assert [rows[i].volume_ratio for i in (20, 21, 22, 41, 42)] == [
        0,
        None,
        None,
        None,
        1,
    ]
    assert rows[22].atr_14 == 2
    zero_in_prior = calculate_volatility(_research([BASE] * 22, [10] * 20 + [0, 10]))
    assert zero_in_prior[-1].volume_ratio == pytest.approx(20 / 19)
    zero_mean = calculate_volatility(_research([BASE] * 21, [0] * 20 + [10]))
    assert zero_mean[-1].volume_ratio is None


def test_future_bars_do_not_change_any_value_or_lineage_in_the_prefix() -> None:
    full = _research([BASE] * 25 + [Ohlc(120, 122, 119, 120)])
    prefix = replace(
        full,
        observations=full.observations[:-1],
        cutoff=ResearchCutoff(
            full.observations[-2].session.business_date,
            at(full.observations[-2].session.business_date, 18),
        ),
    )
    assert calculate_volatility(full)[:-1] == calculate_volatility(prefix)


def test_compatible_dated_listings_keep_price_lineage_in_the_segment() -> None:
    fixture = transfer_fixture()
    sessions = resolve_sessions(
        INSTRUMENT,
        fixture.cutoff,
        fixture.manifest,
        fixture.requests,
        fixture.calendar,
        fixture.facts,
    )
    research = adapt_eod(
        fixture.manifest,
        INSTRUMENT,
        fixture.cutoff,
        sessions,
        fixture.versions,
        fixture.bars,
    )
    rows = calculate_volatility(research)
    assert [row.segment_observations for row in rows] == [1, 2, 3, 4]
    assert rows[1].source_versions == fixture.versions[:1]
    assert rows[2].source_versions == fixture.versions
