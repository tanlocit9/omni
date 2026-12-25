from dataclasses import replace

import pytest

from app.market_structure.calendar import resolve_sessions
from app.market_structure.contract import ResearchCutoff, ResearchInput
from app.market_structure.eod_adapter import adapt_eod
from app.market_structure.models import (
    EodBar,
    Ohlc,
    PriceBasis,
    Session,
    SessionState,
    SwingDirection,
)
from app.market_structure.trailing_extrema import TrailingExtrema
from tests.ms_fixtures import (
    D23,
    D25,
    D26,
    D27,
    INSTRUMENT,
    at,
    price_fixture,
    transfer_fixture,
)


def _research(
    bars: tuple[EodBar, ...], cutoff: ResearchCutoff | None = None
) -> ResearchInput:
    fixture = transfer_fixture()
    version = replace(bars[0].version, known_at=at(D23, 16))
    normalized = tuple(replace(bar, version=version) for bar in bars)
    return adapt_eod(
        fixture.manifest,
        INSTRUMENT,
        cutoff or fixture.cutoff,
        tuple(
            Session(
                bar.business_date,
                SessionState.EXPECTED,
                bar.listing,
                at(bar.business_date, 16),
            )
            for bar in normalized
        ),
        (version,),
        normalized,
    )


def test_monotonic_breakouts_repeat_highs_and_keep_adjusted_lineage() -> None:
    research = _research(price_fixture("monotonic"))
    swings = TrailingExtrema().detect(research)

    assert [(s.direction, s.price, s.pivot_date) for s in swings] == [
        (SwingDirection.HIGH, 12, D25),
        (SwingDirection.HIGH, 13, D26),
        (SwingDirection.HIGH, 14, D27),
    ]
    assert all(s.pivot_date == s.confirmed_date for s in swings)
    assert all(s.basis == PriceBasis.ADJUSTED for s in swings)
    assert all(s.rule_version == "trailing-extrema-v1" for s in swings)
    assert all(s.parameter_version == "window=3" for s in swings)
    assert all(s.source_versions == research.eod_versions for s in swings)


def test_plateau_ties_suppress_candidates_and_range_remains_inside() -> None:
    plateau = TrailingExtrema().detect(_research(price_fixture("plateau")))
    assert [(s.direction, s.price, s.pivot_date) for s in plateau] == [
        (SwingDirection.LOW, 8, D27)
    ]
    assert TrailingExtrema().detect(_research(price_fixture("range"))) == ()


def test_outside_bar_emits_high_then_low_on_adjusted_prices() -> None:
    bars = price_fixture("range")[:2]
    outside = replace(
        price_fixture("range")[2],
        adjusted=Ohlc(10, 20, 5, 11),
        raw=Ohlc(100, 200, 50, 110),
    )
    swings = TrailingExtrema().detect(_research((*bars, outside)))
    assert [(s.direction, s.price) for s in swings] == [
        (SwingDirection.HIGH, 20),
        (SwingDirection.LOW, 5),
    ]


def test_confirmed_halt_preserves_window_but_missing_expected_eod_breaks_it() -> None:
    for variant, expected in (("original", 1), ("missing", 0)):
        fixture = transfer_fixture(variant)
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
        swings = TrailingExtrema().detect(research)
        assert len(swings) == expected
        if expected:
            assert swings[0].pivot_date == D27
            assert swings[0].source_versions == fixture.versions


def test_window_availability_covers_late_input_and_prefix_is_stable() -> None:
    bars = price_fixture("monotonic")
    late = replace(bars[0], known_at=at(D26, 18))
    modified = (late, *bars[1:])
    before = _research(modified, ResearchCutoff(D25, at(D25, 19)))
    after = _research(modified, ResearchCutoff(D26, at(D26, 19)))
    full = _research(modified)

    assert TrailingExtrema().detect(before) == ()
    prefix = TrailingExtrema().detect(after)
    assert [s.confirmed_at for s in prefix] == [at(D26, 18), at(D26, 16)]
    assert TrailingExtrema().detect(full)[: len(prefix)] == prefix


def test_window_smaller_than_two_is_rejected() -> None:
    with pytest.raises(ValueError, match="at least two bars"):
        TrailingExtrema(window=1)
