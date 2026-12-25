"""Compare synthetic first-touch arms on frozen chronological fixture windows."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from itertools import pairwise

from app.entry_setups.contract import freeze_first_touch_window, issue_setup
from app.entry_setups.evaluator import evaluate_first_touch
from app.entry_setups.models import (
    FIRST_TOUCH_HORIZON,
    FirstTouchOutcome,
    OutcomeStatus,
    SetupLevels,
)
from app.entry_setups.support_rebound import evaluate_support_rebound
from app.market_structure.contract import EXCHANGE_ZONE, FixtureManifest, ResearchCutoff
from app.market_structure.models import SwingDirection
from app.market_structure.offline_runner import OfflineFixture, run_offline
from app.market_structure.snapshot import build_structure_snapshot
from app.market_structure.trailing_extrema import TrailingExtrema

BENCHMARK_VERSION = "first-touch-fixture-benchmark-v1"


class BenchmarkArm(StrEnum):
    SUPPORT_REBOUND = "SUPPORT_REBOUND"
    TRAILING_LOW = "TRAILING_LOW"
    UNCONDITIONAL = "UNCONDITIONAL"


class BenchmarkSplit(StrEnum):
    DEVELOPMENT = "DEVELOPMENT"
    HOLDOUT = "HOLDOUT"


class AnchorStatus(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    MISSING_INPUT = "MISSING_INPUT"
    UNKNOWN_HORIZON = "UNKNOWN_HORIZON"
    PURGED = "PURGED"


@dataclass(frozen=True)
class BenchmarkAnchor:
    cutoff: ResearchCutoff
    split: BenchmarkSplit
    status: AnchorStatus
    run_id: str
    sessions: tuple[date, ...]
    outcomes: tuple[tuple[BenchmarkArm, FirstTouchOutcome], ...] = ()
    native_support_outcome: FirstTouchOutcome | None = None


@dataclass(frozen=True)
class ArmSummary:
    split: BenchmarkSplit
    arm: BenchmarkArm
    eligible: int
    counts: tuple[tuple[OutcomeStatus, int], ...]

    @property
    def issued(self) -> int:
        return sum(count for _, count in self.counts)


@dataclass(frozen=True)
class BenchmarkReport:
    fixture: FixtureManifest
    holdout_start: date
    observation_cutoff: ResearchCutoff
    anchors: tuple[BenchmarkAnchor, ...]
    summaries: tuple[ArmSummary, ...]
    conclusion: str = "INCONCLUSIVE_SYNTHETIC_ONLY"
    version: str = BENCHMARK_VERSION


def benchmark_first_touch(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    issuance_cutoffs: tuple[ResearchCutoff, ...],
    holdout_start: date,
    observation_cutoff: ResearchCutoff,
) -> BenchmarkReport:
    """Compare fixture arms using fixed +2/-1 ATR barriers and the same horizon."""
    if (
        not issuance_cutoffs
        or any(
            right.as_of_date <= left.as_of_date
            for left, right in pairwise(issuance_cutoffs)
        )
        or issuance_cutoffs[-1].as_of_at > observation_cutoff.as_of_at
    ):
        raise ValueError(
            "Supply one issuance cutoff per increasing date through observation"
        )
    if (
        not issuance_cutoffs[0].as_of_date
        < holdout_start
        <= issuance_cutoffs[-1].as_of_date
    ):
        raise ValueError("Supply development and holdout issuance dates")

    last_development_day = holdout_start - timedelta(days=1)
    development_cutoff = ResearchCutoff(
        last_development_day,
        datetime.combine(last_development_day, time.max, EXCHANGE_ZONE),
    )
    evidence = {
        BenchmarkSplit.DEVELOPMENT: run_offline(
            fixture, manifest, development_cutoff
        ).research_input,
        BenchmarkSplit.HOLDOUT: run_offline(
            fixture, manifest, observation_cutoff
        ).research_input,
    }
    anchors = []
    for cutoff in issuance_cutoffs:
        split = (
            BenchmarkSplit.DEVELOPMENT
            if cutoff.as_of_date < holdout_start
            else BenchmarkSplit.HOLDOUT
        )
        run = run_offline(fixture, manifest, cutoff)
        sessions = _known_horizon(fixture, cutoff, manifest.calendar_revision)
        if len(sessions) != FIRST_TOUCH_HORIZON:
            anchors.append(
                BenchmarkAnchor(
                    cutoff, split, AnchorStatus.UNKNOWN_HORIZON, run.run_id, sessions
                )
            )
            continue
        if split == BenchmarkSplit.DEVELOPMENT and sessions[-1] >= holdout_start:
            anchors.append(
                BenchmarkAnchor(
                    cutoff, split, AnchorStatus.PURGED, run.run_id, sessions
                )
            )
            continue

        snapshot = build_structure_snapshot(run)
        bar = snapshot.cutoff_bar
        atr = snapshot.cutoff_volatility.atr_14 if snapshot.cutoff_volatility else None
        if bar is None or atr is None or not 0 < atr < bar.adjusted.close:
            anchors.append(
                BenchmarkAnchor(
                    cutoff, split, AnchorStatus.MISSING_INPUT, run.run_id, sessions
                )
            )
            continue

        native = evaluate_support_rebound(fixture, manifest, cutoff).decision.issued
        trailing_low = any(
            swing.direction == SwingDirection.LOW
            and swing.pivot_date == cutoff.as_of_date
            for swing in TrailingExtrema(window=3).detect(run.research_input)
        )
        close = bar.adjusted.close
        matched_levels = SetupLevels(close, close, close + 2 * atr, close - atr)
        selected = [BenchmarkArm.UNCONDITIONAL]
        if native is not None:
            selected.append(BenchmarkArm.SUPPORT_REBOUND)
        if trailing_low:
            selected.append(BenchmarkArm.TRAILING_LOW)

        observed = evidence[split]
        outcomes = []
        for arm in selected:
            setup = issue_setup(
                run, cutoff.as_of_date, f"{BENCHMARK_VERSION}-{arm}", matched_levels, ()
            )
            window = freeze_first_touch_window(
                setup, manifest.calendar_revision, sessions
            )
            outcomes.append((arm, evaluate_first_touch(setup, window, observed)))
        native_outcome = None
        if native is not None:
            window = freeze_first_touch_window(
                native, manifest.calendar_revision, sessions
            )
            native_outcome = evaluate_first_touch(native, window, observed)
        anchors.append(
            BenchmarkAnchor(
                cutoff,
                split,
                AnchorStatus.ELIGIBLE,
                run.run_id,
                sessions,
                tuple(outcomes),
                native_outcome,
            )
        )

    summaries = []
    for split in BenchmarkSplit:
        eligible = [
            anchor
            for anchor in anchors
            if anchor.split == split and anchor.status == AnchorStatus.ELIGIBLE
        ]
        for arm in BenchmarkArm:
            statuses = [
                outcome.status
                for anchor in eligible
                for kind, outcome in anchor.outcomes
                if kind == arm
            ]
            summaries.append(
                ArmSummary(
                    split,
                    arm,
                    len(eligible),
                    tuple((status, statuses.count(status)) for status in OutcomeStatus),
                )
            )
    return BenchmarkReport(
        manifest, holdout_start, observation_cutoff, tuple(anchors), tuple(summaries)
    )


def _known_horizon(
    fixture: OfflineFixture, cutoff: ResearchCutoff, calendar_version: str
) -> tuple[date, ...]:
    calendar = {
        fact.request: fact
        for fact in fixture.calendar
        if fact.revision == calendar_version and fact.known_at <= cutoff.as_of_at
    }
    sessions = []
    for request in sorted(fixture.requests, key=lambda item: item.business_date):
        if request.business_date <= cutoff.as_of_date:
            continue
        fact = calendar.get(request)
        if fact is None:
            break
        if fact.expected_eod_at is not None:
            sessions.append(request.business_date)
            if len(sessions) == FIRST_TOUCH_HORIZON:
                break
    return tuple(sessions)
