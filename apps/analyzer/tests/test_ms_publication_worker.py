from dataclasses import replace
from datetime import timedelta

import pytest

from app.entry_setups import early_alerts
from app.market_structure.models import SessionState
from app.market_structure.offline_runner import run_offline
from app.market_structure.publication_worker import (
    ApprovedMarketStructureInput,
    evaluate_publication_candidate,
)
from tests.test_ms_benchmark import repin
from tests.test_ms_swing_selection import benchmark_fixture


def _bound_pair(case, day_index):
    fixture, manifest, cutoffs = benchmark_fixture(case)
    version = replace(fixture.versions[0], data_version="sha256:" + "a" * 64)
    fixture = replace(
        fixture,
        versions=(version,),
        bars=tuple(replace(bar, version=version) for bar in fixture.bars),
    )
    manifest = repin(manifest, fixture)
    return tuple(
        ApprovedMarketStructureInput(run_offline(fixture, manifest, cutoff), (version,))
        for cutoff in (cutoffs[day_index], cutoffs[day_index - 1])
    )


def _with_research(bound, **changes):
    research = replace(bound.run.research_input, **changes)
    return replace(bound, run=replace(bound.run, research_input=research))


def test_evaluates_zone_candidate_without_entry_setup(monkeypatch):
    current, prior = _bound_pair("turns", 22)

    def unexpected_setup(*_args, **_kwargs):
        pytest.fail("Publication must not evaluate an entry setup")

    monkeypatch.setattr(
        early_alerts, "evaluate_support_rebound_input", unexpected_setup
    )
    candidate = evaluate_publication_candidate(current, prior)
    assert candidate is not None
    assert candidate.date == current.run.research_input.cutoff.as_of_date
    assert candidate.observations
    assert candidate == evaluate_publication_candidate(current, prior)


def test_empty_evaluation_has_a_positive_exact_day_row():
    current, prior = _bound_pair("turns", 14)
    candidate = evaluate_publication_candidate(current, prior)
    assert candidate is not None
    assert not candidate.observations
    assert candidate.date == current.run.research_input.cutoff.as_of_date


@pytest.mark.parametrize(("case", "day"), [("gap", 17), ("turns", 3)])
def test_missing_current_date_and_atr_warmup_yield_no_row(case, day):
    assert evaluate_publication_candidate(*_bound_pair(case, day)) is None


def test_wrong_cutoff_and_wrong_approval_cannot_masquerade_as_valid_empty():
    current, prior = _bound_pair("turns", 22)
    stale_prior = _with_research(prior, instrument_id="another-instrument")
    wrong_version = replace(
        current.approved_eod_versions[0], data_version="sha256:" + "b" * 64
    )
    assert evaluate_publication_candidate(current, current) is None
    assert evaluate_publication_candidate(current, stale_prior) is None
    assert (
        evaluate_publication_candidate(
            replace(current, approved_eod_versions=(wrong_version,)), prior
        )
        is None
    )
    assert (
        evaluate_publication_candidate(
            current, replace(prior, approved_eod_versions=(wrong_version,))
        )
        is None
    )


def test_missing_prior_date_is_distinct_from_no_observation():
    current, prior = _bound_pair("turns", 22)
    observations = prior.run.research_input.observations
    missing = replace(observations[-1], state=SessionState.MISSING_EOD, bar=None)
    assert (
        evaluate_publication_candidate(
            current, _with_research(prior, observations=(*observations[:-1], missing))
        )
        is None
    )
    assert (
        evaluate_publication_candidate(current, _with_research(prior, observations=()))
        is None
    )


@pytest.mark.parametrize("same_adjustment", [True, False])
def test_prior_can_use_another_approved_digest_with_the_same_price_basis(
    same_adjustment,
):
    current, prior = _bound_pair("turns", 14)
    original = prior.approved_eod_versions[0]
    earlier_version = replace(
        original,
        data_version="sha256:" + "b" * 64,
        adjustment_vintage=original.adjustment_vintage if same_adjustment else "older",
    )
    observations = []
    for item in prior.run.research_input.observations:
        assert item.bar is not None
        observations.append(
            replace(item, bar=replace(item.bar, version=earlier_version))
        )
    prior = _with_research(
        prior, eod_versions=(earlier_version,), observations=tuple(observations)
    )
    candidate = evaluate_publication_candidate(
        current, replace(prior, approved_eod_versions=(earlier_version,))
    )
    if same_adjustment:
        assert candidate is not None and not candidate.observations
        assert candidate.eod_data_version == original.data_version
        assert set(candidate.input_versions) == {original, earlier_version}
    else:
        assert candidate is None


def test_future_bar_in_an_approval_is_rejected():
    current, prior = _bound_pair("turns", 22)
    research = current.run.research_input
    last = research.observations[-1]
    assert last.bar is not None
    premature = replace(
        last.bar, known_at=research.cutoff.as_of_at + timedelta(seconds=1)
    )
    assert (
        evaluate_publication_candidate(
            _with_research(
                current,
                observations=(
                    *research.observations[:-1],
                    replace(last, bar=premature),
                ),
            ),
            prior,
        )
        is None
    )


def test_prior_tail_allows_only_known_closed_sessions():
    current, prior = _bound_pair("turns", 22)
    observations = current.run.research_input.observations
    closed_session = replace(
        observations[-2].session,
        state=SessionState.CLOSED,
        evidence_known_at=prior.run.research_input.cutoff.as_of_at,
    )
    closed = replace(
        observations[-2], session=closed_session, state=SessionState.CLOSED, bar=None
    )
    current = _with_research(
        current, observations=(*observations[:-2], closed, observations[-1])
    )
    prior = _with_research(prior, observations=(*observations[:-2], closed))
    assert evaluate_publication_candidate(current, prior) is not None
    assert (
        evaluate_publication_candidate(
            current, _with_research(prior, observations=observations[:-2])
        )
        is None
    )
