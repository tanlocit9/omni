"""Compare offline swing candidates at identical, version-pinned cutoffs."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from statistics import median
from time import perf_counter_ns

from app.market_structure.contract import FixtureManifest, ResearchCutoff, ResearchInput
from app.market_structure.models import (
    PriceBasis,
    Swing,
    SwingCandidate,
    SwingDirection,
)
from app.market_structure.offline_runner import OfflineFixture, ResearchRun, run_offline
from app.market_structure.pivots import ConfirmedPivots
from app.market_structure.trailing_extrema import TrailingExtrema
from app.market_structure.zigzag import AtrZigZag


@dataclass(frozen=True)
class SwingComparison:
    candidate: str
    parameters: str
    highs: int
    lows: int
    delay_bars: tuple[int, ...]
    prefix_mismatches: tuple[ResearchCutoff, ...]
    invalid_confirmations: int
    reproducible: bool
    median_runtime_ns: int


@dataclass(frozen=True)
class SwingBenchmark:
    fixture: FixtureManifest
    run_ids: tuple[str, ...]
    candidates: tuple[SwingComparison, ...]


def benchmark_swings(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    cutoffs: Sequence[ResearchCutoff],
    *,
    timing_repeats: int = 5,
) -> SwingBenchmark:
    """Measure current research defaults. Measurements do not select a baseline."""
    if len(cutoffs) < 2 or any(
        right.as_of_at <= left.as_of_at for left, right in pairwise(cutoffs)
    ):
        raise ValueError("Supply at least two strictly increasing cutoffs")
    if timing_repeats < 2:
        raise ValueError("Use at least two timing repeats to check reproducibility")

    runs = tuple(run_offline(fixture, manifest, cutoff) for cutoff in cutoffs)
    candidates = (
        ("trailing-extrema-v1", "window=3", TrailingExtrema(window=3)),
        ("confirmed-pivots-v1", "k=2", ConfirmedPivots(k=2)),
        ("atr-zigzag-v1", "atr_multiplier=2", AtrZigZag(atr_multiplier=2)),
    )
    return SwingBenchmark(
        manifest,
        tuple(run.run_id for run in runs),
        tuple(
            _compare(name, params, candidate, runs, timing_repeats)
            for name, params, candidate in candidates
        ),
    )


def _compare(
    name: str,
    parameters: str,
    candidate: SwingCandidate,
    runs: tuple[ResearchRun, ...],
    timing_repeats: int,
) -> SwingComparison:
    latest = runs[-1].research_input
    timings = []
    repeated = []
    for _ in range(timing_repeats):
        started = perf_counter_ns()
        output = tuple(candidate.detect(latest))
        timings.append(perf_counter_ns() - started)
        repeated.append(output)

    final = repeated[0]
    mismatches = []
    invalid = 0
    for run in runs[:-1]:
        research = run.research_input
        early = tuple(candidate.detect(research))
        invalid += _measure_delays(early, research)[1]
        # Compare full facts including availability and exact version lineage.
        # Counters preserve multiplicity without treating output order as identity.
        expected = Counter(
            swing
            for swing in final
            if swing.confirmed_date is not None
            and swing.confirmed_at is not None
            and research.cutoff.includes(swing.confirmed_date, swing.confirmed_at)
        )
        if Counter(early) != expected:
            mismatches.append(research.cutoff)

    delays, invalid_final = _measure_delays(final, latest)
    directions = Counter(swing.direction for swing in final)
    return SwingComparison(
        name,
        parameters,
        directions[SwingDirection.HIGH],
        directions[SwingDirection.LOW],
        delays,
        tuple(mismatches),
        invalid + invalid_final,
        all(result == final for result in repeated),
        int(median(timings)),
    )


def _measure_delays(
    swings: tuple[Swing, ...], research: ResearchInput
) -> tuple[tuple[int, ...], int]:
    by_date = {
        item.bar.business_date: (segment_index, index, item)
        for segment_index, segment in enumerate(research.bar_segments())
        for index, item in enumerate(segment)
    }
    visible_versions = set(research.eod_versions)
    delays = []
    invalid = 0
    for swing in swings:
        pivot = by_date.get(swing.pivot_date)
        confirmation = by_date.get(swing.confirmed_date)
        at = swing.confirmed_at
        if (
            pivot is None
            or confirmation is None
            or at is None
            or swing.basis != PriceBasis.ADJUSTED
            or pivot[0] != confirmation[0]
            or pivot[1] > confirmation[1]
            or at < max(pivot[2].available_at, confirmation[2].available_at)
            or at > research.cutoff.as_of_at
            or not {pivot[2].bar.version, confirmation[2].bar.version}
            <= set(swing.source_versions)
            <= visible_versions
            or any(version.known_at > at for version in swing.source_versions)
        ):
            invalid += 1
            continue
        prices = pivot[2].bar.adjusted
        expected_price = (
            prices.high if swing.direction == SwingDirection.HIGH else prices.low
        )
        if swing.price != expected_price:
            invalid += 1
            continue
        delays.append(confirmation[1] - pivot[1])
    return tuple(delays), invalid
