from dataclasses import replace
from html import escape

import pytest

from app.entry_setups.benchmark import benchmark_first_touch
from app.entry_setups.models import OutcomeStatus, SetupStatus
from app.entry_setups.offline_pipeline import ObservationStatus, run_offline_integration
from app.entry_setups.report import PriceFreshness, ReportEvent
from app.market_structure.models import Ohlc
from tests.ms_fixtures import at
from tests.test_ms_benchmark import benchmark_cohort, repin


def test_replays_expired_setup_with_benchmark_lineage_and_rendered_report() -> None:
    fixture, manifest, cutoffs = benchmark_cohort()
    issued, observed = cutoffs[26], cutoffs[-1]
    result = run_offline_integration(fixture, manifest, issued, observed)
    assert result == run_offline_integration(fixture, manifest, issued, observed)

    setup = result.decision.issued
    assert result.decision.status == SetupStatus.CONFIRMED
    assert setup is not None and setup.issuance == issued
    assert result.structure.cutoff == observed
    assert result.structure.run_id != setup.run_id
    assert result.bars and result.bars[-1].business_date == observed.as_of_date
    assert result.trailing_swings and result.zigzag_swings
    assert all(
        swing.confirmed_date is not None
        and swing.confirmed_at is not None
        and observed.includes(swing.confirmed_date, swing.confirmed_at)
        for swing in (*result.trailing_swings, *result.zigzag_swings)
    )

    assert result.observation_status == ObservationStatus.EVALUATED
    outcome = result.outcome
    assert outcome is not None and outcome.status == OutcomeStatus.EXPIRED
    assert outcome.window.setup_id == setup.setup_id
    assert outcome.window.calendar_version == setup.calendar_version
    assert outcome.window.sessions == tuple(
        cutoff.as_of_date for cutoff in cutoffs[27:32]
    )
    assert result.horizon_sessions == outcome.window.sessions
    assert outcome.input_versions == setup.input_versions == fixture.versions
    assert outcome.observed_at == observed

    benchmark = benchmark_first_touch(
        fixture, manifest, cutoffs, cutoffs[22].as_of_date, observed
    )
    assert outcome == benchmark.anchors[26].native_support_outcome
    assert benchmark.conclusion == "INCONCLUSIVE_SYNTHETIC_ONLY"

    report = result.report
    assert report.event_type == ReportEvent.FIRST_TOUCH_OUTCOME
    assert report.as_of == observed
    assert report.generated_at >= observed.as_of_at
    assert report.setup_id == setup.setup_id and report.levels == setup.levels
    assert report.setup_run_id == setup.run_id
    assert report.setup_input_versions == setup.input_versions
    assert report.snapshot_run_id == result.structure.run_id
    assert report.snapshot_input_versions == result.structure.source_versions
    assert report.evidence == outcome
    for preview in (result.preview.plain_text, result.preview.telegram_html):
        assert "EXPIRED" in preview
        assert report.event_id in preview
    heading = result.preview.plain_text.splitlines()[0]
    assert result.preview.telegram_html.startswith(
        f"<b>{escape(heading, quote=False)}</b>"
    )


def test_unreached_window_keeps_issued_setup_pending_at_issuance() -> None:
    fixture, manifest, cutoffs = benchmark_cohort()
    cutoff = cutoffs[26]
    result = run_offline_integration(fixture, manifest, cutoff, cutoff)
    assert result.decision.status == SetupStatus.CONFIRMED
    assert result.outcome is not None and result.outcome.status == OutcomeStatus.PENDING
    assert result.observation_status == ObservationStatus.EVALUATED
    assert result.horizon_sessions == result.outcome.window.sessions
    assert len(result.horizon_sessions) == 5
    assert result.outcome.resolution_date is None
    assert result.outcome.elapsed_sessions is None
    assert result.outcome.input_versions == ()
    assert result.bars[-1].business_date == cutoff.as_of_date
    assert result.report.evidence == result.outcome
    assert "PENDING" in result.preview.plain_text


@pytest.mark.parametrize(
    ("first_bar", "status", "freshness"),
    [
        (None, OutcomeStatus.WAITING_FOR_EOD, PriceFreshness.UNAVAILABLE),
        (Ohlc(100, 111, 90, 101), OutcomeStatus.AMBIGUOUS, PriceFreshness.CURRENT),
    ],
)
def test_forward_eod_drives_real_outcome_and_preview(
    first_bar: Ohlc | None, status: OutcomeStatus, freshness: PriceFreshness
) -> None:
    fixture, manifest, cutoffs = benchmark_cohort()
    issued, observed = cutoffs[26:28]
    changed = replace(
        fixture,
        bars=tuple(
            bar
            if bar.business_date != observed.as_of_date
            else replace(bar, adjusted=first_bar)
            for bar in fixture.bars
            if bar.business_date != observed.as_of_date or first_bar is not None
        ),
    )
    result = run_offline_integration(
        changed, repin(manifest, changed), issued, observed
    )
    assert result.decision.issued is not None
    assert result.outcome is not None and result.outcome.status == status
    assert result.outcome.observed_at == observed
    assert result.outcome.resolution_date == (
        observed.as_of_date if first_bar is not None else None
    )
    assert result.report.freshness == freshness
    assert result.report.evidence == result.outcome
    assert str(status) in result.preview.plain_text
    assert str(status) in result.preview.telegram_html


def test_unknown_horizon_preserves_issued_setup_without_inventing_outcome() -> None:
    fixture, manifest, cutoffs = benchmark_cohort()
    issued, first_session = cutoffs[26:28]
    changed = replace(
        fixture,
        calendar=tuple(
            replace(row, known_at=at(first_session.as_of_date, 8))
            if row.request.business_date == first_session.as_of_date
            else row
            for row in fixture.calendar
        ),
    )
    result = run_offline_integration(
        changed, repin(manifest, changed), issued, cutoffs[-1]
    )
    assert result.decision.status == SetupStatus.CONFIRMED
    assert result.decision.issued is not None
    assert result.observation_status == ObservationStatus.UNKNOWN_HORIZON
    assert result.horizon_sessions == ()
    assert result.outcome is None
    assert result.report.event_type == ReportEvent.SETUP_CONFIRMED
    assert result.report.setup_id == result.decision.issued.setup_id
    assert result.report.evidence is None


def test_no_setup_is_reported_without_outcome_and_earlier_observation_is_rejected() -> (
    None
):
    fixture, manifest, cutoffs = benchmark_cohort()
    result = run_offline_integration(fixture, manifest, cutoffs[25], cutoffs[-1])
    assert result.decision.status == SetupStatus.NO_SETUP
    assert result.decision.issued is None and result.outcome is None
    assert result.observation_status == ObservationStatus.NO_SETUP
    assert result.horizon_sessions == ()
    assert result.report.event_type == ReportEvent.SETUP_DECISION
    assert result.report.evidence is None and result.report.setup_id is None
    assert "NO_SETUP" in result.preview.plain_text

    with pytest.raises(ValueError):
        run_offline_integration(fixture, manifest, cutoffs[26], cutoffs[25])
