from dataclasses import replace
from datetime import UTC, timedelta

import pytest

from app.entry_setups.contract import freeze_first_touch_window, issue_setup
from app.entry_setups.models import (
    FirstTouchOutcome,
    OutcomeStatus,
    SetupDecision,
    SetupLevels,
    SetupStatus,
)
from app.entry_setups.report import PriceFreshness, ReportEvent, build_report
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import PriceBasis, SessionState
from app.market_structure.offline_runner import run_offline
from app.market_structure.snapshot import build_structure_snapshot
from tests.ms_fixtures import at
from tests.test_ms_swing_selection import benchmark_fixture


@pytest.fixture
def case():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    run = run_offline(fixture, manifest, cutoffs[17])
    levels = SetupLevels(95, 97, 108, 92)
    setup = issue_setup(
        run, cutoffs[15].as_of_date, "support-rebound-v1", levels, ("RECOVERED",)
    )
    snapshot = build_structure_snapshot(run_offline(fixture, manifest, cutoffs[19]))
    decision = SetupDecision(SetupStatus.CONFIRMED, setup.reason_codes, setup)
    window = freeze_first_touch_window(
        setup, setup.calendar_version, tuple(c.as_of_date for c in cutoffs[18:23])
    )
    outcome = FirstTouchOutcome(
        window,
        snapshot.cutoff,
        OutcomeStatus.AMBIGUOUS,
        fixture.versions,
        cutoffs[18].as_of_date,
        1,
        mfe_ratio=0.0,
    )
    return decision, snapshot, outcome


def render(case, outcome=None, *, strategy_version="support-rebound-v1"):
    decision, snapshot, _ = case
    return build_report(
        decision,
        snapshot,
        snapshot.cutoff.as_of_at,
        strategy_version=strategy_version,
        outcome=outcome,
    )


def test_golden_offline_report_preserves_cutoffs_units_and_ambiguous_evidence(case):
    decision, snapshot, outcome = case
    report = render(case, outcome)
    assert (
        report.report_version,
        report.event_type,
        report.setup_status,
        report.strategy_version,
        report.currency,
        report.units_per_price,
        report.price_basis,
        report.current_price,
        report.freshness,
        report.reason_codes,
        report.evidence.status,
        report.evidence.mfe_ratio,
        report.evidence.mae_ratio,
    ) == (
        "entry-research-report-v1",
        ReportEvent.FIRST_TOUCH_OUTCOME,
        SetupStatus.CONFIRMED,
        "support-rebound-v1",
        "VND",
        1,
        PriceBasis.ADJUSTED,
        100,
        PriceFreshness.CURRENT,
        ("RECOVERED",),
        OutcomeStatus.AMBIGUOUS,
        0.0,
        None,
    )
    assert report.levels == SetupLevels(95, 97, 108, 92)
    assert (
        report.as_of == snapshot.cutoff and report.issuance == decision.issued.issuance
    )
    assert report.setup_id == decision.issued.setup_id
    assert report.pattern_date == decision.issued.pattern_date
    assert report.snapshot_run_id == snapshot.run_id
    assert report.setup_run_id == decision.issued.run_id
    assert report.setup_input_versions == decision.issued.input_versions
    assert report.snapshot_input_versions == snapshot.source_versions
    assert report.evidence == outcome


def test_generation_clock_does_not_change_identity_and_new_evidence_does(case):
    decision, snapshot, outcome = case
    report = render(case, outcome)
    assert (
        report.event_id
        == build_report(
            decision,
            snapshot,
            report.generated_at + timedelta(minutes=4),
            strategy_version=report.strategy_version,
            outcome=outcome,
        ).event_id
    )
    without_evidence = render(case)
    assert without_evidence.evidence is None
    assert without_evidence.event_type == ReportEvent.SETUP_CONFIRMED
    assert without_evidence.event_id != report.event_id
    utc_cutoff = replace(
        snapshot.cutoff, as_of_at=snapshot.cutoff.as_of_at.astimezone(UTC)
    )
    assert (
        render(
            (decision, replace(snapshot, cutoff=utc_cutoff), outcome),
            replace(outcome, observed_at=utc_cutoff),
        ).event_id
        == report.event_id
    )
    assert (
        render(case, replace(outcome, status=OutcomeStatus.INVALIDATED)).event_id
        != report.event_id
    )


def test_decisions_and_current_price_freshness_do_not_invent_values(case):
    decision, snapshot, _ = case
    waiting = SetupDecision(SetupStatus.WATCHING, ("CLOSE_BELOW_RECOVERY",))
    awaiting_snapshot = replace(
        snapshot, cutoff_bar=None, cutoff_session_state=SessionState.AWAITING_EOD
    )
    report = render((waiting, awaiting_snapshot, None))
    assert report.event_type == ReportEvent.SETUP_DECISION
    assert report.setup_status == SetupStatus.WATCHING
    assert report.evidence is None and report.levels is None
    assert report.setup_id is None and report.current_price is None
    assert report.currency is None and report.units_per_price is None
    assert report.freshness == PriceFreshness.AWAITING_EOD

    missing = replace(awaiting_snapshot, cutoff_session_state=SessionState.MISSING_EOD)
    report = render((decision, missing, None))
    assert report.freshness == PriceFreshness.UNAVAILABLE
    assert report.current_price is None and report.currency == "VND"
    incompatible = replace(
        snapshot,
        cutoff_bar=replace(
            snapshot.cutoff_bar,
            version=replace(snapshot.cutoff_bar.version, adjustment_vintage="new"),
        ),
    )
    report = render((decision, incompatible, None))
    assert (
        report.current_price is None
        and report.freshness == PriceFreshness.INCOMPATIBLE_BASIS
    )


def test_rejects_mismatched_report_context(case):
    decision, snapshot, outcome = case
    with pytest.raises(ValueError, match="generation time"):
        build_report(
            decision,
            snapshot,
            snapshot.cutoff.as_of_at - timedelta(minutes=1),
            strategy_version="support-rebound-v1",
        )
    with pytest.raises(ValueError, match="strategy version"):
        render(case, strategy_version="")
    with pytest.raises(ValueError, match="confirmed decision"):
        render((replace(decision, status=SetupStatus.WATCHING), snapshot, outcome))
    with pytest.raises(ValueError, match="report context"):
        render((decision, replace(snapshot, instrument_id="other"), outcome))
    with pytest.raises(ValueError, match="requires an issued setup"):
        render((SetupDecision(SetupStatus.NO_SETUP, ()), snapshot, outcome), outcome)
    with pytest.raises(ValueError, match="setup or cutoff"):
        render(case, replace(outcome, window=replace(outcome.window, setup_id="other")))
    day = snapshot.cutoff.as_of_date + timedelta(days=1)
    with pytest.raises(ValueError, match="setup or cutoff"):
        render(case, replace(outcome, observed_at=ResearchCutoff(day, at(day, 16))))
