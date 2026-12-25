from dataclasses import replace
from datetime import timedelta
from hashlib import sha256

import pytest

from app.entry_setups.benchmark import (
    AnchorStatus,
    BenchmarkArm,
    BenchmarkSplit,
    benchmark_first_touch,
)
from app.entry_setups.models import OutcomeStatus
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import Ohlc
from tests.ms_fixtures import at
from tests.test_ms_support_rebound import rebound_fixture


def benchmark_cohort():
    fixture, manifest, cutoffs = rebound_fixture()
    extra_days = tuple(cutoffs[-1].as_of_date + timedelta(days=i) for i in range(1, 7))
    requests = tuple(
        replace(fixture.requests[-1], business_date=day) for day in extra_days
    )
    version = replace(
        fixture.versions[0],
        covered_dates=fixture.versions[0].covered_dates.union(extra_days),
    )
    extra_bars = tuple(
        replace(
            fixture.bars[-1],
            version=version,
            business_date=day,
            known_at=at(day, 16),
            adjusted=Ohlc(103, 104, 102, 103),
        )
        for day in extra_days
    )
    extended = replace(
        fixture,
        requests=(*fixture.requests, *requests),
        calendar=(
            *fixture.calendar,
            *(
                replace(
                    fixture.calendar[-1],
                    request=request,
                    expected_eod_at=at(request.business_date, 16),
                )
                for request in requests
            ),
        ),
        versions=(version,),
        bars=(*(replace(bar, version=version) for bar in fixture.bars), *extra_bars),
        listing_facts=(
            replace(
                fixture.listing_facts[0], ends_before=extra_days[-1] + timedelta(days=1)
            ),
        ),
    )
    anchors = (*cutoffs[:-1], *(ResearchCutoff(day, at(day, 17)) for day in extra_days))
    return extended, repin(manifest, extended), anchors


def repin(manifest, fixture):
    return replace(
        manifest, content_sha256=sha256(fixture.canonical_bytes()).hexdigest()
    )


def test_synthetic_horizon_has_complete_support_outcome_and_matched_arms():
    fixture, manifest, cutoffs = benchmark_cohort()
    split = cutoffs[22].as_of_date
    report = benchmark_first_touch(fixture, manifest, cutoffs, split, cutoffs[-1])
    assert report == benchmark_first_touch(
        fixture, manifest, cutoffs, split, cutoffs[-1]
    )
    assert report.conclusion == "INCONCLUSIVE_SYNTHETIC_ONLY"
    assert any(anchor.status == AnchorStatus.MISSING_INPUT for anchor in report.anchors)
    assert any(
        anchor.status == AnchorStatus.UNKNOWN_HORIZON for anchor in report.anchors
    )
    assert {
        anchor.cutoff
        for anchor in report.anchors
        if anchor.status == AnchorStatus.PURGED
    } == set(cutoffs[17:22])

    issued = report.anchors[26]
    assert issued.split == BenchmarkSplit.HOLDOUT
    matched = dict(issued.outcomes)
    assert (
        matched[BenchmarkArm.SUPPORT_REBOUND].status
        == matched[BenchmarkArm.UNCONDITIONAL].status
    )
    assert matched[BenchmarkArm.SUPPORT_REBOUND].status == OutcomeStatus.EXPIRED
    assert matched[BenchmarkArm.SUPPORT_REBOUND].elapsed_sessions == 5
    assert issued.native_support_outcome is not None
    assert issued.native_support_outcome.status == OutcomeStatus.EXPIRED

    for split_name in BenchmarkSplit:
        arms = {row.arm: row for row in report.summaries if row.split == split_name}
        assert {row.eligible for row in arms.values()} == {
            arms[BenchmarkArm.UNCONDITIONAL].issued
        }
        assert all(row.issued <= row.eligible for row in arms.values())
    assert any(
        row.issued > 0
        for row in report.summaries
        if row.arm == BenchmarkArm.TRAILING_LOW
    )


def test_development_eod_arriving_in_holdout_cannot_resolve_development():
    fixture, manifest, cutoffs = benchmark_cohort()
    day = cutoffs[17].as_of_date
    delayed = replace(fixture.bars[17], known_at=at(cutoffs[22].as_of_date, 16))
    changed = replace(fixture, bars=(*fixture.bars[:17], delayed, *fixture.bars[18:]))
    report = benchmark_first_touch(
        changed,
        repin(manifest, changed),
        (cutoffs[16], cutoffs[26]),
        cutoffs[22].as_of_date,
        cutoffs[-1],
    )
    early = report.anchors[0]
    assert early.sessions[0] == day
    assert early.status == AnchorStatus.ELIGIBLE
    assert early.outcomes[0][1].status == OutcomeStatus.WAITING_FOR_EOD
    assert early.outcomes[0][1].observed_at.as_of_date == cutoffs[21].as_of_date


def test_closed_dates_are_skipped_and_unknown_dates_cannot_be_inferred():
    fixture, manifest, cutoffs = benchmark_cohort()
    calendar = list(fixture.calendar)
    calendar[18] = replace(calendar[18], expected_eod_at=None)
    changed = replace(fixture, calendar=tuple(calendar))
    report = benchmark_first_touch(
        changed,
        repin(manifest, changed),
        (cutoffs[16], cutoffs[26]),
        cutoffs[23].as_of_date,
        cutoffs[-1],
    )
    assert report.anchors[0].sessions == (
        cutoffs[17].as_of_date,
        *(c.as_of_date for c in cutoffs[19:23]),
    )
    calendar[18] = replace(calendar[18], known_at=at(cutoffs[18].as_of_date, 8))
    unknown = replace(fixture, calendar=tuple(calendar))
    report = benchmark_first_touch(
        unknown,
        repin(manifest, unknown),
        (cutoffs[16], cutoffs[26]),
        cutoffs[23].as_of_date,
        cutoffs[-1],
    )
    assert report.anchors[0].status == AnchorStatus.UNKNOWN_HORIZON
    assert report.anchors[0].sessions == (cutoffs[17].as_of_date,)


def test_rejects_unordered_anchors_and_invalid_fold():
    fixture, manifest, cutoffs = benchmark_cohort()
    with pytest.raises(ValueError, match="increasing date"):
        benchmark_first_touch(
            fixture, manifest, cutoffs[::-1], cutoffs[22].as_of_date, cutoffs[-1]
        )
    with pytest.raises(ValueError, match="development and holdout"):
        benchmark_first_touch(
            fixture, manifest, cutoffs, cutoffs[0].as_of_date, cutoffs[-1]
        )
