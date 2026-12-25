from dataclasses import replace
from hashlib import sha256

import pytest

from app.entry_setups.models import SetupStatus
from app.entry_setups.support_rebound import RULE_VERSION, evaluate_support_rebound
from app.market_structure.models import Ohlc, PriceBasis
from tests.test_ms_swing_selection import benchmark_fixture


def rebound_fixture(confirmation_close: float = 102, second_low: float = 95):
    fixture, manifest, cutoffs = benchmark_fixture("plateau")
    closes = (
        (100,) * 14
        + (
            104,
            110,
            104,
            98,
            94,
            100,
            106,
            110,
            103,
            98,
            second_low,
            max(97, second_low + 1),
            confirmation_close,
        )
        + (101,)
    )
    bars = tuple(
        replace(bar, adjusted=Ohlc(price, price + 1, price - 1, price))
        for bar, price in zip(fixture.bars, closes, strict=True)
    )
    fixture = replace(fixture, bars=bars)
    manifest = replace(
        manifest, content_sha256=sha256(fixture.canonical_bytes()).hexdigest()
    )
    return fixture, manifest, cutoffs


def test_confirms_rebound_against_an_older_support_and_prior_high() -> None:
    fixture, manifest, cutoffs = rebound_fixture()
    cutoff = cutoffs[26]
    result = evaluate_support_rebound(fixture, manifest, cutoff)
    assert result.decision.status == SetupStatus.CONFIRMED
    assert result.evidence is not None
    assert result.evidence.pivot.pivot_date == cutoffs[24].as_of_date
    assert result.evidence.support.pivots[0].pivot_date == cutoffs[18].as_of_date
    assert result.evidence.prior_high.price == 111
    assert result.evidence.support.available_at < result.evidence.pivot.confirmed_at
    setup = result.decision.issued
    assert setup is not None
    assert setup.issuance == cutoff and setup.pattern_date == cutoffs[24].as_of_date
    assert (setup.rule_version, setup.price_basis) == (
        RULE_VERSION,
        PriceBasis.ADJUSTED,
    )
    assert setup.levels.invalidation <= result.evidence.pivot.price
    assert setup.levels.entry_low == result.evidence.recovery_price
    assert (setup.levels.entry_high, setup.levels.target) == (102, 111)
    assert setup.input_versions == fixture.versions

    later = evaluate_support_rebound(fixture, manifest, cutoffs[-1])
    assert later.decision.status == SetupStatus.NO_SETUP
    assert evaluate_support_rebound(fixture, manifest, cutoff) == result

    prefix = replace(fixture, bars=fixture.bars[:27])
    prefix_manifest = replace(
        manifest, content_sha256=sha256(prefix.canonical_bytes()).hexdigest()
    )
    replay = evaluate_support_rebound(prefix, prefix_manifest, cutoff)
    assert replay.evidence == result.evidence
    assert replay.decision.issued is not None
    assert (
        replace(replay.decision.issued, setup_id=setup.setup_id, run_id=setup.run_id)
        == setup
    )


@pytest.mark.parametrize(
    "close, low, index, expected, reason",
    [
        (102, 95, 25, SetupStatus.NO_SETUP, "NO_NEW_CONFIRMED_LOW"),
        (102, 95, 20, SetupStatus.NO_SETUP, "NO_PREEXISTING_ACTIVE_SUPPORT"),
        (102, 97, 26, SetupStatus.NO_SETUP, "NO_PREEXISTING_ACTIVE_SUPPORT"),
        (95.5, 95, 26, SetupStatus.WATCHING, "CLOSE_BELOW_RECOVERY"),
        (112, 95, 26, SetupStatus.NO_SETUP, "INVALID_BARRIER_ORDER"),
        (102, 95, 10, SetupStatus.INSUFFICIENT_DATA, "CUTOFF_ATR_UNAVAILABLE"),
    ],
)
def test_reports_explicit_reasons_without_issuing(close, low, index, expected, reason):
    fixture, manifest, cutoffs = rebound_fixture(close, low)
    result = evaluate_support_rebound(fixture, manifest, cutoffs[index])
    assert (result.decision.status, result.decision.reason_codes) == (
        expected,
        (reason,),
    )
    assert result.decision.issued is None


def test_missing_exact_confirmation_bar_never_uses_previous_close() -> None:
    fixture, manifest, cutoffs = rebound_fixture()
    fixture = replace(fixture, bars=(*fixture.bars[:26], *fixture.bars[27:]))
    manifest = replace(
        manifest, content_sha256=sha256(fixture.canonical_bytes()).hexdigest()
    )
    result = evaluate_support_rebound(fixture, manifest, cutoffs[26])
    assert result.decision.status == SetupStatus.INSUFFICIENT_DATA
    assert result.decision.reason_codes == ("MISSING_EOD",)
