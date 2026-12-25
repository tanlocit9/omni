from dataclasses import replace
from datetime import date, timedelta
from hashlib import sha256

import pytest

from app.market_structure.calendar import CalendarDay, ListingFact, SessionRequest
from app.market_structure.contract import FixtureManifest, ResearchCutoff
from app.market_structure.models import EodBar, EodVersion, Ohlc, SwingDirection
from app.market_structure.offline_runner import OfflineFixture, run_offline
from app.market_structure.swings import _measure_delays, benchmark_swings
from app.market_structure.trailing_extrema import TrailingExtrema
from app.market_structure.zigzag import AtrZigZag
from tests.ms_fixtures import HNX, INSTRUMENT, at

START = date(2031, 1, 6)
SHAPES = {
    "turns": (104, 110, 104, 98, 94, 100, 108, 103, 96, 92, 101, 109),
    "plateau": (104, 108, 110, 110, 107, 102, 97, 97, 103, 108, 104, 99, 96, 102),
}


def benchmark_fixture(
    case: str,
) -> tuple[OfflineFixture, FixtureManifest, tuple[ResearchCutoff, ...]]:
    prices = (100,) * 14 + SHAPES["turns" if case in {"gap", "late"} else case]
    if case in {"gap", "late"}:
        prices += (100,) * 14 + SHAPES["turns"]
    dates = tuple(START + timedelta(days=n) for n in range(len(prices)))
    requests = tuple(SessionRequest(day, HNX.exchange) for day in dates)
    calendar = tuple(
        CalendarDay(request, "calendar-v1", at(START, 8), at(request.business_date, 16))
        for request in requests
    )
    facts = [
        ListingFact(
            INSTRUMENT,
            dates[0],
            dates[-1] + timedelta(days=1),
            "listing-v1",
            at(START, 8),
            "fixture-active",
            HNX,
        )
    ]
    absent: set[date] = set()
    if case == "gap":
        halt = dates[15]
        absent = {halt, dates[17]}
        facts = [
            replace(facts[0], ends_before=halt),
            replace(
                facts[0],
                starts_on=halt,
                ends_before=halt + timedelta(days=1),
                evidence_id="fixture-halt",
                listing=None,
            ),
            replace(facts[0], starts_on=halt + timedelta(days=1)),
        ]

    version = EodVersion(
        HNX.exchange,
        HNX.code,
        f"benchmark-eod-{case}",
        frozenset(dates) - absent,
        at(START, 8),
        "fixture-adjustment-v1",
        "VND",
        1,
    )
    bars = tuple(
        EodBar(
            HNX,
            day,
            version,
            at(dates[-1], 18) if case == "late" and index == 16 else at(day, 16),
            Ohlc(close, close + 1, close - 1, close),
            volume_shares=100,
        )
        for index, (day, close) in enumerate(zip(dates, prices, strict=True))
        if day not in absent
    )
    fixture = OfflineFixture(
        INSTRUMENT, requests, calendar, tuple(facts), (version,), bars
    )
    manifest = FixtureManifest(
        f"synthetic-benchmark-{case}",
        "v1",
        "calendar-v1",
        "listing-v1",
        sha256(fixture.canonical_bytes()).hexdigest(),
    )
    cutoffs = tuple(ResearchCutoff(day, at(day, 17)) for day in dates)
    return fixture, manifest, (*cutoffs, ResearchCutoff(dates[-1], at(dates[-1], 19)))


@pytest.mark.parametrize("case", ["turns", "plateau", "gap"])
def test_same_pinned_research_inputs_compare_all_candidates(case: str) -> None:
    fixture, manifest, cutoffs = benchmark_fixture(case)
    report = benchmark_swings(fixture, manifest, cutoffs, timing_repeats=2)
    assert report.fixture == manifest
    assert len(set(report.run_ids)) == len(cutoffs)
    trailing, pivots, zigzag = report.candidates
    assert (trailing.parameters, pivots.parameters, zigzag.parameters) == (
        "window=3",
        "k=2",
        "atr_multiplier=2",
    )
    for row in report.candidates:
        assert row.highs > 0 and row.lows > 0
        assert row.reproducible
        assert not row.prefix_mismatches
        assert row.invalid_confirmations == 0
        assert row.median_runtime_ns > 0
    assert set(trailing.delay_bars) == {0}
    assert set(pivots.delay_bars) == {2}
    assert min(zigzag.delay_bars) > 0


def test_measures_late_eod_without_changing_the_frozen_inputs() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("late")
    report = benchmark_swings(fixture, manifest, cutoffs, timing_repeats=2)
    before = run_offline(fixture, manifest, cutoffs[-2])
    after = run_offline(fixture, manifest, cutoffs[-1])
    assert len(before.research_input.visible_bars) + 1 == len(
        after.research_input.visible_bars
    )
    assert (before.run_id, after.run_id) == report.run_ids[-2:]
    assert all(row.reproducible for row in report.candidates)
    assert all(row.invalid_confirmations == 0 for row in report.candidates)
    # A late fill can change the reconstructed segment used by recursive ATR.
    zigzag = report.candidates[-1]
    assert len(zigzag.prefix_mismatches) == 9
    first_divergence = run_offline(
        fixture, manifest, zigzag.prefix_mismatches[0]
    ).research_input
    earlier = AtrZigZag().detect(first_divergence)
    lost_high = earlier[-1]
    assert lost_high.direction == SwingDirection.HIGH
    assert lost_high.pivot_date == date(2031, 2, 16)
    assert lost_high.confirmed_date == date(2031, 2, 18)
    assert lost_high not in AtrZigZag().detect(after.research_input)


def test_rejects_non_increasing_cutoffs_and_unrepeatable_timing() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    with pytest.raises(ValueError, match="strictly increasing"):
        benchmark_swings(fixture, manifest, (cutoffs[-1], cutoffs[0]))
    with pytest.raises(ValueError, match="two timing repeats"):
        benchmark_swings(fixture, manifest, cutoffs, timing_repeats=1)


def test_confirms_measured_delays_exclude_invalid_dates_prices_and_versions() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    research = run_offline(fixture, manifest, cutoffs[-1]).research_input
    swing = TrailingExtrema().detect(research)[0]
    deviations = (
        replace(swing, confirmed_date=None),
        replace(swing, confirmed_at=None),
        replace(swing, confirmed_at=at(swing.confirmed_date, 15)),
        replace(swing, source_versions=()),
        replace(swing, price=swing.price + 1),
    )
    assert _measure_delays((swing, *deviations), research) == ((0,), len(deviations))
