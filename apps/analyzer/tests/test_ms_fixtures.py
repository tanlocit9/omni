from hashlib import sha256

import pytest

from tests.ms_fixtures import (
    D25,
    D26,
    D27,
    PRICE_SERIES,
    price_fixture,
    transfer_fixture,
)


def test_transfer_fixture_identity_and_versions_are_deterministic() -> None:
    fixture = transfer_fixture()
    assert fixture == transfer_fixture()
    fixture.manifest.verify_content(fixture.payload)
    assert fixture.manifest.content_sha256 == sha256(fixture.payload).hexdigest()
    with pytest.raises(ValueError, match="pinned digest"):
        fixture.manifest.verify_content(fixture.payload + b" ")


def test_transfer_vectors_have_distinct_lineage_and_null_semantics() -> None:
    original = transfer_fixture()
    correction = transfer_fixture("corrected")
    missing = transfer_fixture("missing")
    assert (
        len({f.manifest.content_sha256 for f in (original, correction, missing)}) == 3
    )
    assert original.bars[1].raw.close == 100_000
    assert original.bars[2].adjusted.close == original.bars[1].adjusted.close == 50_000
    assert original.bars[2].volume_shares == 0
    assert original.bars[-1].volume_shares is None
    assert correction.bars[2].adjusted.close == 51_000
    assert correction.versions[1].data_version != original.versions[1].data_version
    assert D25 not in {bar.business_date for bar in original.bars}
    assert missing.versions[1].covered_dates == frozenset({D27})
    assert D26 not in {bar.business_date for bar in missing.bars}


@pytest.mark.parametrize("name", PRICE_SERIES)
def test_price_pattern_bars_preserve_expected_highs(name: str) -> None:
    bars = price_fixture(name)
    assert tuple(bar.adjusted.high for bar in bars) == PRICE_SERIES[name]
    assert {bar.version.data_version for bar in bars} == {f"fixture-eod-{name}"}
