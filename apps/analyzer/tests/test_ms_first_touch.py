from dataclasses import dataclass, replace
from datetime import date

import pytest

from app.entry_setups.contract import freeze_first_touch_window, issue_setup
from app.entry_setups.evaluator import evaluate_first_touch
from app.entry_setups.models import (
    IssuedSetup,
    ObservationWindow,
    OutcomeStatus,
    SetupLevels,
)
from app.market_structure.contract import FixtureManifest, ResearchCutoff, ResearchInput
from app.market_structure.eod_adapter import adapt_eod
from app.market_structure.models import EodBar, EodVersion, Ohlc, Session, SessionState
from app.market_structure.offline_runner import run_offline
from tests.ms_fixtures import HNX, at
from tests.test_ms_swing_selection import benchmark_fixture

NO_TOUCH = Ohlc(100, 103, 97, 100)
TARGET = Ohlc(104, 108, 99, 104)
INVALIDATE = Ohlc(96, 101, 92, 95)
BOTH = Ohlc(100, 108, 92, 101)


@dataclass(frozen=True)
class Case:
    setup: IssuedSetup
    window: ObservationWindow
    manifest: FixtureManifest
    version: EodVersion

    def research(
        self,
        cutoff: ResearchCutoff,
        prices: dict[date, Ohlc],
        *,
        late: dict[date, date] | None = None,
        no_trade: date | None = None,
        version: EodVersion | None = None,
    ) -> ResearchInput:
        version = version or self.version
        sessions = tuple(
            Session(
                day,
                SessionState.CONFIRMED_NO_TRADE
                if day == no_trade
                else SessionState.EXPECTED,
                HNX,
                expected_eod_at=at(day, 16),
                evidence_known_at=at(day, 8),
            )
            for day in self.window.sessions
        )
        bars = tuple(
            EodBar(HNX, day, version, at((late or {}).get(day, day), 16), adjusted)
            for day, adjusted in prices.items()
        )
        return adapt_eod(
            self.manifest, self.setup.instrument_id, cutoff, sessions, (version,), bars
        )


@pytest.fixture
def case() -> Case:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    run = run_offline(fixture, manifest, cutoffs[17])
    setup = issue_setup(
        run,
        cutoffs[15].as_of_date,
        "support-rebound-v1",
        SetupLevels(95, 97, 108, 92),
        (),
    )
    dates = tuple(cutoffs[index].as_of_date for index in (18, 19, 21, 22, 23))
    window = freeze_first_touch_window(setup, manifest.calendar_revision, dates)
    version = replace(fixture.versions[0], data_version="corrected-observation-v2")
    return Case(setup, window, manifest, version)


@pytest.mark.parametrize(
    ("prices", "status", "elapsed"),
    [
        ((NO_TOUCH, TARGET, INVALIDATE), OutcomeStatus.TARGET_HIT, 2),
        ((INVALIDATE, TARGET, NO_TOUCH), OutcomeStatus.INVALIDATED, 1),
        ((NO_TOUCH, BOTH, NO_TOUCH), OutcomeStatus.AMBIGUOUS, 2),
    ],
)
def test_resolves_first_adjusted_touch(
    case: Case, prices: tuple[Ohlc, ...], status: OutcomeStatus, elapsed: int
) -> None:
    days = case.window.sessions
    research = case.research(
        ResearchCutoff(days[-1], at(days[-1], 17)),
        dict(zip(days[: len(prices)], prices, strict=True)),
    )
    result = evaluate_first_touch(case.setup, case.window, research)
    assert result.status == status
    assert result.resolution_date == days[elapsed - 1]
    assert result.elapsed_sessions == elapsed
    assert result.window == case.window
    assert result.observed_at == research.cutoff
    assert result.input_versions == (case.version,)
    assert result.mfe_ratio is None and result.mae_ratio is None


def test_late_data_blocks_later_touch_and_replay_preserves_order(case: Case) -> None:
    first, second, third, _, last = case.window.sessions
    early = ResearchCutoff(second, at(second, 17))
    before_eod = ResearchCutoff(first, at(first, 15))
    after = ResearchCutoff(third, at(third, 17))
    final = ResearchCutoff(last, at(last, 17))
    prices = {first: INVALIDATE, second: TARGET, third: TARGET}
    missing_later = {first: third}

    before = evaluate_first_touch(
        case.setup, case.window, case.research(before_eod, prices, late=missing_later)
    )
    assert before.status == OutcomeStatus.PENDING
    prefix = case.research(early, prices, late=missing_later)
    pending = evaluate_first_touch(case.setup, case.window, prefix)
    assert pending.status == OutcomeStatus.WAITING_FOR_EOD
    assert pending.resolution_date is None and pending.elapsed_sessions is None
    assert pending.input_versions == ()

    resolved = evaluate_first_touch(
        case.setup, case.window, case.research(after, prices, late=missing_later)
    )
    latest = evaluate_first_touch(
        case.setup, case.window, case.research(final, prices, late=missing_later)
    )
    assert resolved.status == OutcomeStatus.INVALIDATED
    assert resolved.resolution_date == first
    assert resolved.elapsed_sessions == 1
    assert replace(latest, observed_at=after) == resolved
    assert evaluate_first_touch(case.setup, case.window, prefix) == pending


def test_expiry_requires_all_frozen_sessions(case: Case) -> None:
    first, second, third, fourth, last = case.window.sessions
    prices = {first: NO_TOUCH, third: NO_TOUCH, fourth: NO_TOUCH}
    early = ResearchCutoff(fourth, at(fourth, 17))
    final = ResearchCutoff(last, at(last, 17))
    partial = evaluate_first_touch(
        case.setup, case.window, case.research(early, prices, no_trade=second)
    )
    assert partial.status == OutcomeStatus.PENDING
    missing = evaluate_first_touch(
        case.setup, case.window, case.research(final, prices, no_trade=second)
    )
    assert missing.status == OutcomeStatus.WAITING_FOR_EOD
    complete = evaluate_first_touch(
        case.setup,
        case.window,
        case.research(final, {**prices, last: NO_TOUCH}, no_trade=second),
    )
    assert complete.status == OutcomeStatus.EXPIRED
    assert complete.elapsed_sessions == len(case.window.sessions)
    assert complete.resolution_date == last
    assert complete.input_versions == (case.version,)


@pytest.mark.parametrize(
    ("prices", "vintage"),
    [(Ohlc(100, 95, 92, 100), "fixture-adjustment-v1"), (TARGET, "changed-basis")],
)
def test_invalid_bar_or_incompatible_basis_blocks_later_eod(
    case: Case, prices: Ohlc, vintage: str
) -> None:
    first, second, *_ = case.window.sessions
    input_version = replace(case.version, adjustment_vintage=vintage)
    research = case.research(
        ResearchCutoff(second, at(second, 17)),
        {first: prices, second: TARGET},
        version=input_version,
    )
    blocked = evaluate_first_touch(case.setup, case.window, research)
    assert blocked.status == OutcomeStatus.WAITING_FOR_EOD
    assert blocked.input_versions == ()


def test_rejects_mismatched_scope_and_preissuance_cutoff(case: Case) -> None:
    day = case.window.sessions[0]
    research = case.research(ResearchCutoff(day, at(day, 17)), {day: TARGET})
    earlier = case.setup.issuance.as_of_date
    for window, evidence in (
        (replace(case.window, setup_id="different-setup"), research),
        (replace(case.window, calendar_version="different-calendar"), research),
        (case.window, replace(research, instrument_id="different-stock")),
        (
            case.window,
            replace(
                research, manifest=replace(case.manifest, calendar_revision="changed")
            ),
        ),
        (
            case.window,
            replace(research, cutoff=ResearchCutoff(earlier, at(earlier, 10))),
        ),
    ):
        with pytest.raises(ValueError):
            evaluate_first_touch(case.setup, window, evidence)
