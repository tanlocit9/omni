from dataclasses import replace

import pytest

from app.entry_setups.alert_context import AlertContext, IndicatorSample, context_at
from app.market_structure.offline_runner import run_offline
from app.market_structure.snapshot import build_structure_snapshot
from tests.ms_fixtures import at
from tests.test_ms_swing_selection import benchmark_fixture


@pytest.fixture
def inputs():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    run = run_offline(fixture, manifest, cutoffs[-1])
    research = run.research_input
    snapshot = build_structure_snapshot(run)
    prior, current = research.visible_bars[-2:]
    return (
        research,
        snapshot,
        IndicatorSample(
            research.instrument_id,
            current.business_date,
            current.known_at,
            "indicators-v1",
            current.version,
            ma20=105,
            ma50=108,
            cloud_span_a=109,
            cloud_span_b=106,
            tenkan=105,
            kijun=107,
        ),
        IndicatorSample(
            research.instrument_id,
            prior.business_date,
            prior.known_at,
            "indicators-v1",
            prior.version,
            ma20=103,
        ),
    )


@pytest.mark.parametrize(
    ("prior_ma", "spans", "trend", "cloud"),
    [
        (103, (109, 106), "RISING", "INSIDE"),
        (105, (106, 108), "FLAT", "ABOVE"),
        (106, (110, 112), "FALLING", "BELOW"),
    ],
)
def test_context_uses_exact_price_and_comparable_prior(
    inputs, prior_ma, spans, trend, cloud
):
    research, snapshot, sample, prior = inputs
    current = replace(sample, cloud_span_a=spans[0], cloud_span_b=spans[1])
    result = context_at(research, snapshot, (replace(prior, ma20=prior_ma), current))
    assert result == AlertContext(
        ma20_relation="ABOVE",
        ma50_relation="ABOVE",
        ma20_direction=trend,
        cloud_relation=cloud,
        tenkan_kijun_relation="BELOW",
        volume_ratio=1.0,
        indicator_version="indicators-v1",
        source_versions=(sample.eod_version,),
    )


def test_missing_late_conflicting_and_wrong_basis_samples_do_not_hide_volume(inputs):
    research, snapshot, sample, prior = inputs
    expected = AlertContext(volume_ratio=1, source_versions=(sample.eod_version,))
    for samples in (
        (),
        (prior,),
        (replace(sample, known_at=at(sample.business_date, 20)),),
        (replace(sample, known_at=sample.known_at.replace(tzinfo=None)),),
        (replace(sample, instrument_id="other"),),
        (replace(sample, data_version=""),),
        (
            replace(
                sample,
                eod_version=replace(sample.eod_version, data_version="different"),
            ),
        ),
        (
            replace(
                sample,
                source_versions=(
                    replace(sample.eod_version, data_version="different"),
                ),
            ),
        ),
        (sample, replace(sample, ma20=123)),
    ):
        assert context_at(research, snapshot, samples) == expected


def test_no_slope_from_noncomparable_prior_and_no_fabricated_indicator_values(inputs):
    research, snapshot, sample, prior = inputs
    current = replace(sample, ma20=109, ma50=0, cloud_span_a=None, tenkan=float("nan"))
    result = context_at(
        research, snapshot, (current, replace(prior, data_version="old"))
    )
    assert result.ma20_relation == "EQUAL"
    assert result.ma20_direction is None
    assert result.ma50_relation is None
    assert result.cloud_relation is None
    assert result.tenkan_kijun_relation is None
    assert (
        context_at(research, snapshot, (sample, sample)).indicator_version
        == sample.data_version
    )


def test_snapshot_scope_and_volume_ratio_are_independently_checked(inputs):
    research, snapshot, sample, _ = inputs
    assert (
        context_at(research, replace(snapshot, instrument_id="another"), (sample,))
        == AlertContext()
    )
    assert (
        context_at(research, replace(snapshot, cutoff_bar=None), (sample,))
        == AlertContext()
    )
    assert (
        context_at(replace(research, observations=()), snapshot, (sample,))
        == AlertContext()
    )
    assert snapshot.cutoff_volatility is not None
    missing = replace(snapshot, cutoff_volatility=None)
    assert context_at(research, missing, (sample,)).volume_ratio is None
    zero_volume = replace(snapshot.cutoff_volatility, volume_ratio=0)
    assert (
        context_at(
            research, replace(snapshot, cutoff_volatility=zero_volume)
        ).volume_ratio
        == 0
    )


def test_missing_required_session_prevents_ma_direction_across_the_gap():
    fixture, manifest, cutoffs = benchmark_fixture("gap")
    run = run_offline(fixture, manifest, cutoffs[18])
    research = run.research_input
    snapshot = build_structure_snapshot(run)
    previous, current = research.visible_bars[-2:]
    samples = tuple(
        IndicatorSample(
            research.instrument_id,
            bar.business_date,
            bar.known_at,
            "indicators-v1",
            bar.version,
            ma20=99 + index,
        )
        for index, bar in enumerate((previous, current))
    )
    context = context_at(research, snapshot, samples)
    assert context.ma20_relation is not None and context.ma20_direction is None
