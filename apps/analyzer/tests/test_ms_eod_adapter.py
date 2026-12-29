from dataclasses import replace
from datetime import datetime

import pytest

from app.market_structure.calendar import resolve_sessions
from app.market_structure.contract import ResearchCutoff
from app.market_structure.eod_adapter import adapt_eod
from app.market_structure.models import Session, SessionState
from tests.ms_fixtures import (
    D23,
    D24,
    D25,
    D26,
    D27,
    HOSE,
    INSTRUMENT,
    at,
    transfer_fixture,
)


def _adapt(fixture, *, cutoff=None, sessions=None, versions=None, bars=None):
    cutoff = cutoff or fixture.cutoff
    if sessions is None:
        sessions = resolve_sessions(
            INSTRUMENT,
            cutoff,
            fixture.manifest,
            fixture.requests,
            fixture.calendar,
            fixture.facts,
        )
    return adapt_eod(
        fixture.manifest,
        INSTRUMENT,
        cutoff,
        sessions,
        fixture.versions if versions is None else versions,
        fixture.bars if bars is None else bars,
    )


def test_replay_orders_bars_preserves_price_basis_and_exact_version() -> None:
    fixture = transfer_fixture()
    result = _adapt(fixture, bars=reversed(fixture.bars))
    assert result == _adapt(fixture)
    assert result.contract_version == "research-input-v1"
    assert result.visible_bars == fixture.bars
    assert [bar.business_date for bar in result.visible_bars] == [D23, D24, D26, D27]
    assert result.observations[2].state == SessionState.CONFIRMED_NO_TRADE
    assert result.require_cutoff_bar().version == fixture.versions[1]
    assert result.visible_bars[1].raw.close == 100_000
    assert result.visible_bars[1].adjusted.close == 50_000
    assert result.visible_bars[2].volume_shares == 0
    assert result.visible_bars[3].volume_shares is None


def test_missing_eod_does_not_replace_exact_day_with_history() -> None:
    result = _adapt(transfer_fixture("missing"))
    assert result.observations[3].state == SessionState.MISSING_EOD
    assert result.observations[3].bar is None
    earlier = _adapt(transfer_fixture(), cutoff=ResearchCutoff(D25, at(D25, 18)))
    assert earlier.visible_bars[-1].business_date == D24
    with pytest.raises(ValueError, match="INPUT_DATE_NOT_COVERED.*CONFIRMED_NO_TRADE"):
        earlier.require_cutoff_bar()


def test_bar_pending_before_ingestion_due_and_uses_only_visible_versions() -> None:
    fixture = transfer_fixture()
    partial = _adapt(fixture, cutoff=ResearchCutoff(D27, at(D27, 15)))
    assert partial.observations[-1].state == SessionState.AWAITING_EOD
    assert partial.eod_versions == (fixture.versions[0],)
    assert partial.visible_bars == fixture.bars[:2]


def test_correction_only_changes_results_after_the_new_vintage_is_visible() -> None:
    original = transfer_fixture()
    correction = transfer_fixture("corrected")
    early = ResearchCutoff(D27, at(D27, 17))
    result = _adapt(original, cutoff=early)
    assert result.visible_bars[2].adjusted.close == 50_000
    unavailable = _adapt(correction, cutoff=early)
    assert unavailable.observations[3].state == SessionState.MISSING_EOD
    assert unavailable.eod_versions == (correction.versions[0],)
    assert _adapt(correction).visible_bars[2].adjusted.close == 51_000
    assert _adapt(original, cutoff=early) == result


def test_appending_unavailable_bars_does_not_change_frozen_prefix() -> None:
    fixture = transfer_fixture()
    cutoff = ResearchCutoff(D24, at(D24, 18))
    assert _adapt(fixture, cutoff=cutoff) == _adapt(
        fixture, cutoff=cutoff, bars=fixture.bars[:2]
    )


def test_explicit_reconstruction_rejects_overlapping_pins() -> None:
    fixture = transfer_fixture()
    original = fixture.versions[1]
    with pytest.raises(ValueError, match="overlap on a trading date"):
        adapt_eod(
            fixture.manifest,
            INSTRUMENT,
            fixture.cutoff,
            (),
            (*fixture.versions, replace(original, data_version="other-proof")),
            (),
            allow_disjoint_versions=True,
        )


@pytest.mark.parametrize("kind", ["adjusted", "raw", "missing-raw", "volume"])
def test_bar_validation_does_not_repair_bad_or_unavailable_prices(kind: str) -> None:
    fixture = transfer_fixture()
    first = fixture.bars[0]
    if kind == "adjusted":
        first = replace(first, adjusted=replace(first.adjusted, high=0))
    elif kind == "raw":
        first = replace(first, raw=replace(first.raw, low=101_000))
    elif kind == "volume":
        first = replace(first, volume_shares=-1)
    else:
        first = replace(first, raw=None)
    observation = _adapt(fixture, bars=(first, *fixture.bars[1:])).observations[0]
    if kind == "missing-raw":
        assert observation.state == SessionState.VALID_BAR
        assert observation.bar.raw is None
    else:
        assert observation.state == SessionState.INVALID_BAR
        assert observation.bar is None


@pytest.mark.parametrize(
    "case", ["version", "coverage", "duplicate", "scale", "pin", "unversioned"]
)
def test_adapter_rejects_invalid_lineage_and_duplicate_inputs(case: str) -> None:
    fixture = transfer_fixture()
    versions, bars = fixture.versions, fixture.bars
    if case == "version":
        versions = (replace(versions[0], data_version="other"), versions[1])
    elif case == "coverage":
        smaller = replace(versions[0], covered_dates=frozenset({D24}))
        bars = (replace(bars[0], version=smaller), *bars[1:])
        versions = (smaller, versions[1])
    elif case == "duplicate":
        bars = (*bars, bars[0])
    elif case == "scale":
        versions = (versions[0], replace(versions[1], units_per_price=1_000))
    elif case == "unversioned":
        versions = (replace(versions[0], data_version=""), versions[1])
    else:
        versions = (*versions, versions[1])
    with pytest.raises(ValueError):
        _adapt(fixture, versions=versions, bars=bars)


def test_cutoff_and_expected_session_guards() -> None:
    fixture = transfer_fixture()
    with pytest.raises(ValueError, match="time zone"):
        ResearchCutoff(D24, datetime(2026, 11, 24, 18))
    with pytest.raises(ValueError, match="local as-of date"):
        ResearchCutoff(D23, at(D24, 18))
    with pytest.raises(ValueError, match="listing and EOD"):
        _adapt(fixture, sessions=(Session(D27, SessionState.EXPECTED),))
    with pytest.raises(ValueError, match="Duplicate research session"):
        session = Session(D27, SessionState.EXPECTED, HOSE, at(D27, 16))
        _adapt(fixture, sessions=(session, session))
    with pytest.raises(ValueError, match="INPUT_DATE_NOT_COVERED.*MISSING_EOD"):
        _adapt(fixture, sessions=()).require_cutoff_bar()
