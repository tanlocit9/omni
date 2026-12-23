from dataclasses import replace
from datetime import date, timedelta
from hashlib import sha256

import pytest

from app.market_structure.classification import (
    StructureBreak,
    StructureReason,
    StructureState,
    SwingRelation,
    _classify,
    classify_structure,
)
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import EodVersion, PriceBasis, Swing, SwingDirection
from app.market_structure.offline_runner import run_offline
from app.market_structure.volatility import Volatility
from tests.ms_fixtures import HNX, at
from tests.test_ms_swing_selection import benchmark_fixture

START = date(2031, 2, 1)
VERSION = EodVersion(
    HNX.exchange, HNX.code, "swing-eod", frozenset(), at(START, 8), "v1", "VND", 1
)
ATR_VERSION = replace(VERSION, data_version="atr-prefix-eod")


def day(index: int) -> date:
    return START + timedelta(days=index)


def swings_and_atr(
    prices: tuple[int, ...],
) -> tuple[tuple[Swing, ...], tuple[Volatility, ...]]:
    swings = []
    metrics = []
    for index, price in enumerate(prices):
        pivot_date = day(index * 3)
        confirmed_date = pivot_date + timedelta(days=2)
        direction = SwingDirection.HIGH if index % 2 == 0 else SwingDirection.LOW
        swings.append(
            Swing(
                direction=direction,
                price=price,
                basis=PriceBasis.ADJUSTED,
                pivot_date=pivot_date,
                confirmed_date=confirmed_date,
                confirmed_at=at(confirmed_date, 16),
                rule_version="confirmed-pivots-v1",
                parameter_version="k=2",
                source_versions=(VERSION,),
            )
        )
        metrics.append(
            Volatility(
                business_date=pivot_date,
                available_at=at(pivot_date, 16),
                source_versions=(ATR_VERSION,),
                segment_observations=14 + index * 3,
                true_range=4,
                atr_14=4,
                atr_pct=None,
                rolling_high_20=None,
                rolling_low_20=None,
                rolling_high_60=None,
                rolling_low_60=None,
                volume_ratio=None,
                return_volatility=None,
            )
        )
    return tuple(swings), tuple(metrics)


@pytest.mark.parametrize(
    "prices, expected, reason, relations",
    [
        (
            (100, 90, 104, 94),
            StructureState.UPTREND,
            StructureReason.HIGHER_HIGHS_AND_LOWS,
            (SwingRelation.HIGHER_HIGH, SwingRelation.HIGHER_LOW),
        ),
        (
            (100, 90, 96, 86),
            StructureState.DOWNTREND,
            StructureReason.LOWER_HIGHS_AND_LOWS,
            (SwingRelation.LOWER_HIGH, SwingRelation.LOWER_LOW),
        ),
        (
            (100, 90, 101, 89, 100, 90),
            StructureState.RANGE,
            StructureReason.EQUAL_HIGHS_AND_LOWS,
            (SwingRelation.EQUAL_HIGH, SwingRelation.EQUAL_LOW),
        ),
        (
            (100, 90, 104, 86),
            StructureState.MIXED,
            StructureReason.DIVERGENT_OR_FLAT_SWINGS,
            (SwingRelation.HIGHER_HIGH, SwingRelation.LOWER_LOW),
        ),
    ],
)
def test_structure_states_with_atr_equality_band(prices, expected, reason, relations):
    swings, metrics = swings_and_atr(prices)
    out = _classify(ResearchCutoff(day(20), at(day(20), 20)), swings, metrics, 0.25)
    assert (out.state, out.reason) == (expected, reason)
    assert out.high_comparison is not None and out.low_comparison is not None
    assert (out.high_comparison.relation, out.low_comparison.relation) == relations
    assert out.high_comparison.tolerance == out.low_comparison.tolerance == 1
    assert out.last_high == swings[-2] and out.last_low == swings[-1]
    assert out.source_versions == (VERSION, ATR_VERSION)


def test_exact_equal_swings_without_tolerance() -> None:
    swings, metrics = swings_and_atr((100, 90, 100, 90))
    out = _classify(ResearchCutoff(day(11), at(day(11), 20)), swings, metrics, 0)
    assert out.state == StructureState.RANGE


@pytest.mark.parametrize(
    "prices, index, prior, break_code, next_state",
    [
        (
            (100, 90, 104, 94, 108, 98, 112, 92, 101),
            7,
            StructureState.UPTREND,
            StructureBreak.BELOW_PROTECTED_LOW,
            StructureState.DOWNTREND,
        ),
        (
            (105, 92, 101, 88, 110, 96),
            4,
            StructureState.DOWNTREND,
            StructureBreak.ABOVE_PROTECTED_HIGH,
            StructureState.UPTREND,
        ),
    ],
)
def test_break_requires_confirmation_and_further_swing_to_confirm_reversal(
    prices, index, prior, break_code, next_state
) -> None:
    swings, metrics = swings_and_atr(prices)
    confirmation_day = day(index * 3 + 2)
    before = ResearchCutoff(confirmation_day, at(confirmation_day, 15))
    prior_result = _classify(before, swings, metrics, 0.25)
    assert (prior_result.state, prior_result.structure_break) == (prior, None)
    if prior == StructureState.UPTREND:
        assert (prior_result.higher_high_count, prior_result.higher_low_count) == (3, 2)
    cutoff = ResearchCutoff(confirmation_day, at(confirmation_day, 16))
    broken = _classify(cutoff, swings, metrics, 0.25)
    assert (broken.state, broken.structure_break) == (StructureState.MIXED, break_code)
    assert broken == _classify(cutoff, swings[: index + 1], metrics[: index + 1], 0.25)
    later = ResearchCutoff(day(index * 3 + 5), at(day(index * 3 + 5), 16))
    out = _classify(later, swings, metrics, 0.25)
    assert (out.state, out.structure_break) == (next_state, None)


def test_missing_or_late_reference_atr_keeps_structure_unknown() -> None:
    swings, metrics = swings_and_atr((100, 90, 104, 94))
    cutoff = ResearchCutoff(day(15), at(day(15), 20))
    short = _classify(cutoff, (replace(swings[0], confirmed_at=None),), metrics, 0.25)
    assert short.last_high is None and short.last_low is None
    assert short.reason == StructureReason.INSUFFICIENT_CONFIRMED_SWINGS
    for unavailable in (
        metrics[1:],
        (replace(metrics[0], atr_14=None), *metrics[1:]),
        (replace(metrics[0], available_at=at(day(10), 16)), *metrics[1:]),
    ):
        result = _classify(cutoff, swings, unavailable, 0.25)
        assert (result.state, result.reason) == (
            StructureState.UNKNOWN,
            StructureReason.REFERENCE_ATR_UNAVAILABLE,
        )
        assert result.high_comparison is None


def test_public_classifier_replays_pinned_prefix_and_isolates_eod_gap() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    prefix = cutoffs[24]
    trimmed = replace(
        fixture,
        bars=tuple(
            bar
            for bar in fixture.bars
            if prefix.includes(bar.business_date, bar.known_at)
        ),
    )
    trimmed_manifest = replace(
        manifest, content_sha256=sha256(trimmed.canonical_bytes()).hexdigest()
    )
    regular = classify_structure(run_offline(fixture, manifest, prefix).research_input)
    assert regular == classify_structure(
        run_offline(trimmed, trimmed_manifest, prefix).research_input
    )
    assert regular.last_high is not None and regular.last_low is not None
    assert regular.last_high.parameter_version == "k=2"
    assert regular.last_low.parameter_version == "k=2"

    fixture, manifest, cutoffs = benchmark_fixture("gap")
    after_gap = run_offline(fixture, manifest, cutoffs[18]).research_input
    assert (
        classify_structure(after_gap).reason
        == StructureReason.INSUFFICIENT_CONFIRMED_SWINGS
    )
    empty = replace(after_gap, observations=())
    assert classify_structure(empty).last_high is None
    with pytest.raises(ValueError, match="Structure tolerance"):
        classify_structure(empty, -0.25)
