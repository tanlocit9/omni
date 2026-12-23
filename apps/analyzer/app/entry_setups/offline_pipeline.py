"""Compose the offline Market Structure and Entry Setup research stages."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.entry_setups.benchmark import _known_horizon
from app.entry_setups.contract import freeze_first_touch_window
from app.entry_setups.evaluator import evaluate_first_touch
from app.entry_setups.models import (
    FIRST_TOUCH_HORIZON,
    FirstTouchOutcome,
    SetupDecision,
)
from app.entry_setups.report import EntryReport, build_report
from app.entry_setups.report_renderer import ReportPreview, render_report
from app.entry_setups.support_rebound import RULE_VERSION, evaluate_support_rebound
from app.market_structure.contract import FixtureManifest, ResearchCutoff
from app.market_structure.models import EodBar, Swing
from app.market_structure.offline_runner import OfflineFixture, run_offline
from app.market_structure.snapshot import StructureSnapshot, build_structure_snapshot
from app.market_structure.trailing_extrema import TrailingExtrema
from app.market_structure.zigzag import AtrZigZag

PIPELINE_VERSION = "entry-research-offline-v1"


class ObservationStatus(StrEnum):
    NO_SETUP = "NO_SETUP"
    UNKNOWN_HORIZON = "UNKNOWN_HORIZON"
    EVALUATED = "EVALUATED"


@dataclass(frozen=True)
class OfflineResult:
    fixture: FixtureManifest
    issuance_cutoff: ResearchCutoff
    structure: StructureSnapshot
    decision: SetupDecision
    observation_status: ObservationStatus
    horizon_sessions: tuple[date, ...]
    outcome: FirstTouchOutcome | None
    report: EntryReport
    preview: ReportPreview
    bars: tuple[EodBar, ...]
    trailing_swings: tuple[Swing, ...]
    zigzag_swings: tuple[Swing, ...]
    version: str = PIPELINE_VERSION


def run_offline_integration(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    issuance_cutoff: ResearchCutoff,
    observation_cutoff: ResearchCutoff,
) -> OfflineResult:
    """Issue at the first cutoff, then report later evidence at the second cutoff."""
    if observation_cutoff.as_of_at < issuance_cutoff.as_of_at:
        raise ValueError("Observation cutoff must be on or after issuance cutoff")

    decision = evaluate_support_rebound(fixture, manifest, issuance_cutoff).decision
    observed_run = run_offline(fixture, manifest, observation_cutoff)
    research = observed_run.research_input
    structure = build_structure_snapshot(observed_run)
    outcome = None
    sessions = ()
    observation_status = ObservationStatus.NO_SETUP
    if decision.issued is not None:
        sessions = _known_horizon(fixture, issuance_cutoff, manifest.calendar_revision)
        observation_status = ObservationStatus.UNKNOWN_HORIZON
        if len(sessions) == FIRST_TOUCH_HORIZON:
            window = freeze_first_touch_window(
                decision.issued, manifest.calendar_revision, sessions
            )
            outcome = evaluate_first_touch(decision.issued, window, research)
            observation_status = ObservationStatus.EVALUATED

    report = build_report(
        decision,
        structure,
        observation_cutoff.as_of_at,
        strategy_version=RULE_VERSION,
        outcome=outcome,
    )
    return OfflineResult(
        fixture=manifest,
        issuance_cutoff=issuance_cutoff,
        structure=structure,
        decision=decision,
        observation_status=observation_status,
        horizon_sessions=sessions,
        outcome=outcome,
        report=report,
        preview=render_report(report),
        bars=research.visible_bars,
        trailing_swings=TrailingExtrema(window=3).detect(research),
        zigzag_swings=AtrZigZag(atr_multiplier=2).detect(research),
    )
