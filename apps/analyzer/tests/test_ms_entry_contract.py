from dataclasses import replace
from datetime import timedelta

import pytest

from app.entry_setups.contract import (
    execution_input_status,
    freeze_first_touch_window,
    issue_setup,
)
from app.entry_setups.models import (
    ExecutionStatus,
    FirstTouchOutcome,
    OutcomeStatus,
    RawExecutionEvidence,
    SetupLevels,
)
from app.market_structure.contract import ResearchCutoff
from app.market_structure.models import Ohlc, PriceBasis
from app.market_structure.offline_runner import run_offline
from tests.ms_fixtures import at
from tests.test_ms_swing_selection import benchmark_fixture

LEVELS = SetupLevels(95, 97, 108, 92)


def test_issue_freezes_setup_identity_inputs_and_basis() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    run = run_offline(fixture, manifest, cutoffs[17])
    pattern = cutoffs[15].as_of_date
    setup = issue_setup(run, pattern, "support-rebound-v1", LEVELS, ("CONFIRMED",))
    assert setup == issue_setup(
        run, pattern, "support-rebound-v1", LEVELS, ("CONFIRMED",)
    )
    assert len(setup.setup_id) == 64
    assert setup.issuance == cutoffs[17] and setup.pattern_date == pattern
    assert setup.price_basis == PriceBasis.ADJUSTED
    assert setup.input_versions == fixture.versions
    assert setup.calendar_version == manifest.calendar_revision
    variants = (
        issue_setup(run, pattern, "v2", LEVELS, ()),
        issue_setup(
            run, pattern, "support-rebound-v1", replace(LEVELS, target=109), ()
        ),
        issue_setup(
            run_offline(fixture, manifest, cutoffs[18]),
            pattern,
            "support-rebound-v1",
            LEVELS,
            (),
        ),
    )
    assert len({setup.setup_id, *(item.setup_id for item in variants)}) == 4


def test_reject_invalid_issuance_and_levels() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("gap")
    run = run_offline(fixture, manifest, cutoffs[19])
    pattern = cutoffs[18].as_of_date
    for levels in (
        replace(LEVELS, target=97),
        replace(LEVELS, invalidation=95),
        replace(LEVELS, entry_high=94),
        replace(LEVELS, target=float("inf")),
    ):
        with pytest.raises(ValueError, match="entry range"):
            issue_setup(run, pattern, "v1", levels, ())
    with pytest.raises(ValueError, match="Pattern date"):
        issue_setup(run, cutoffs[20].as_of_date, "v1", LEVELS, ())
    with pytest.raises(ValueError, match="rule version"):
        issue_setup(run, pattern, "", LEVELS, ())
    gap = run_offline(fixture, manifest, cutoffs[17])
    with pytest.raises(ValueError, match="INPUT_DATE_NOT_COVERED"):
        issue_setup(gap, cutoffs[14].as_of_date, "v1", LEVELS, ())
    with pytest.raises(ValueError, match="visible EOD"):
        invalid = replace(
            run, research_input=replace(run.research_input, eod_versions=())
        )
        issue_setup(invalid, pattern, "v1", LEVELS, ())


def test_first_touch_and_execution_states_are_independent() -> None:
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    run = run_offline(fixture, manifest, cutoffs[18])
    setup = issue_setup(run, cutoffs[16].as_of_date, "v1", LEVELS, ())
    dates = tuple(cutoff.as_of_date for cutoff in cutoffs[19:24])
    window = freeze_first_touch_window(setup, manifest.calendar_revision, dates)
    assert window.setup_id == setup.setup_id and window.sessions == dates
    for invalid in (dates[:4], dates[::-1], (setup.issuance.as_of_date, *dates[:4])):
        with pytest.raises(ValueError, match="five distinct"):
            freeze_first_touch_window(setup, manifest.calendar_revision, invalid)
    with pytest.raises(ValueError, match="calendar"):
        freeze_first_touch_window(setup, "different-calendar", dates)

    session = dates[0]
    cutoff = cutoffs[19]
    outcome = FirstTouchOutcome(
        window, cutoff, OutcomeStatus.AMBIGUOUS, fixture.versions, session, 1
    )
    assert outcome.resolution_date == session and outcome.mfe_ratio is None
    assert (
        execution_input_status(setup, window, session, cutoffs[18], None)
        == ExecutionStatus.PENDING
    )
    assert (
        execution_input_status(setup, window, dates[1], cutoff, None)
        == ExecutionStatus.PENDING
    )
    assert (
        execution_input_status(setup, window, session, cutoff, None)
        == ExecutionStatus.INSUFFICIENT_EVIDENCE
    )
    with pytest.raises(ValueError, match="setup window"):
        execution_input_status(setup, window, setup.issuance.as_of_date, cutoff, None)

    bar = fixture.bars[19]
    candidate = RawExecutionEvidence(
        replace(bar, raw=bar.adjusted),
        setup.setup_id,
        "conversion-v1",
        1,
        at(session, 16),
    )
    assert execution_input_status(setup, window, session, cutoff, candidate) is None
    unavailable = (
        replace(candidate, bar=bar),
        replace(candidate, setup_id="other"),
        replace(
            candidate,
            bar=replace(candidate.bar, business_date=session + timedelta(days=1)),
        ),
        replace(candidate, bar=replace(candidate.bar, raw=Ohlc(1, 0, 0, 1))),
        replace(
            candidate,
            bar=replace(
                candidate.bar, listing=replace(bar.listing, instrument_id="other")
            ),
        ),
        replace(
            candidate,
            bar=replace(
                candidate.bar, version=replace(bar.version, covered_dates=frozenset())
            ),
        ),
        replace(candidate, known_at=at(session, 18)),
        replace(candidate, conversion_version=""),
        replace(candidate, raw_per_adjusted=float("nan")),
        replace(candidate, raw_per_adjusted=0),
    )
    for evidence in unavailable:
        assert (
            execution_input_status(setup, window, session, cutoff, evidence)
            == ExecutionStatus.INSUFFICIENT_EVIDENCE
        )
    earlier = ResearchCutoff(session, at(session, 15))
    assert (
        execution_input_status(setup, window, session, earlier, candidate)
        == ExecutionStatus.INSUFFICIENT_EVIDENCE
    )
