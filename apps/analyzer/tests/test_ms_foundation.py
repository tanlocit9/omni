from dataclasses import replace
from datetime import UTC, date
from decimal import Decimal
from hashlib import sha256

import pytest

from app.market_structure.calendar import CalendarDay, ListingFact, SessionRequest
from app.market_structure.contract import (
    FixtureManifest,
    ResearchCutoff,
    window_available_at,
)
from app.market_structure.models import EodBar, EodVersion, Listing, Ohlc, SessionState
from app.market_structure.offline_runner import OfflineFixture, run_offline
from app.market_structure.trailing_extrema import TrailingExtrema
from app.market_structure.volatility import calculate_volatility
from tests.ms_fixtures import at

# This synthetic instrument follows the announced dates, not a real security.
# https://vnx.vn/vi/thong-tin-tu-sgdck/VNX_QLHD/10005126
LAST_HNX = date(2026, 12, 23)
HALT_DAYS = (date(2026, 12, 24), date(2026, 12, 25))
WEEKEND = (date(2026, 12, 26), date(2026, 12, 27))
FIRST_HOSE = date(2026, 12, 28)
NOTICE = at(date(2026, 12, 14), 8)

INSTRUMENT = "synthetic-transfer-december"
HNX = Listing(INSTRUMENT, "dec-hnx", "HNX", "ZXF")
HOSE = Listing(INSTRUMENT, "dec-hose", "HOSE", "ZXF")
CALENDAR = "synthetic-dec-calendar-v1"
LISTINGS = "synthetic-dec-listings-v1"


@pytest.fixture
def cutover() -> OfflineFixture:
    requests = (
        SessionRequest(LAST_HNX, "HNX"),
        *(SessionRequest(day, "HNX") for day in (*HALT_DAYS, *WEEKEND)),
        SessionRequest(FIRST_HOSE, "HOSE"),
    )
    calendar = tuple(
        CalendarDay(
            request,
            CALENDAR,
            NOTICE,
            None if request.business_date in WEEKEND else at(request.business_date, 16),
        )
        for request in requests
    )
    facts = (
        ListingFact(INSTRUMENT, LAST_HNX, HALT_DAYS[0], LISTINGS, NOTICE, "hnx", HNX),
        ListingFact(
            INSTRUMENT, HALT_DAYS[0], WEEKEND[0], LISTINGS, NOTICE, "halt", None
        ),
        ListingFact(
            INSTRUMENT, FIRST_HOSE, date(2026, 12, 29), LISTINGS, NOTICE, "hose", HOSE
        ),
    )
    prices = Ohlc(50_000, 51_000, 49_000, 50_000)
    bars = []
    for listing, day in [(HNX, LAST_HNX), (HOSE, FIRST_HOSE)]:
        version = EodVersion(
            listing.exchange,
            listing.code,
            f"fixture-eod-{listing.listing_id}",
            frozenset({day}),
            at(day, 16),
            "adjusted-v1",
            "VND",
            1,
        )
        bars.append(EodBar(listing, day, version, at(day, 16), prices, volume_shares=0))
    return OfflineFixture(
        INSTRUMENT,
        requests,
        calendar,
        facts,
        tuple(b.version for b in bars),
        tuple(bars),
    )


def _pin(fixture: OfflineFixture) -> FixtureManifest:
    return FixtureManifest(
        "synthetic-december-cutover",
        "v1",
        CALENDAR,
        LISTINGS,
        sha256(fixture.canonical_bytes()).hexdigest(),
    )


def test_cutover_preserves_two_partitions_and_skips_only_confirmed_halt(
    cutover: OfflineFixture,
) -> None:
    manifest = _pin(cutover)
    cutoff = ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    result = run_offline(cutover, manifest, cutoff)
    assert result == run_offline(cutover, manifest, cutoff)
    assert result.research_input.manifest == manifest
    assert result.research_input.visible_bars == cutover.bars
    assert result.research_input.eod_versions == cutover.versions
    assert result.research_input.instrument_id == INSTRUMENT
    assert [
        row.session.business_date for row in result.research_input.observations
    ] == [LAST_HNX, *HALT_DAYS, *WEEKEND, FIRST_HOSE]
    assert [row.state for row in result.research_input.observations] == [
        SessionState.VALID_BAR,
        SessionState.CONFIRMED_NO_TRADE,
        SessionState.CONFIRMED_NO_TRADE,
        SessionState.CLOSED,
        SessionState.CLOSED,
        SessionState.VALID_BAR,
    ]
    assert result.research_input.require_cutoff_bar().listing == HOSE


def test_cutoff_ignores_later_partition_and_normalizes_run_identity(
    cutover: OfflineFixture,
) -> None:
    manifest = _pin(cutover)
    cutoff = ResearchCutoff(HALT_DAYS[-1], at(HALT_DAYS[-1], 18))
    before = run_offline(cutover, manifest, cutoff)
    assert before.research_input.visible_bars == cutover.bars[:1]
    assert before.research_input.eod_versions == cutover.versions[:1]
    assert (
        before.research_input.observations[-1].state == SessionState.CONFIRMED_NO_TRADE
    )
    with pytest.raises(ValueError, match=r"INPUT_DATE_NOT_COVERED.*CONFIRMED_NO_TRADE"):
        before.research_input.require_cutoff_bar()

    equivalent = replace(cutoff, as_of_at=cutoff.as_of_at.astimezone(UTC))
    assert run_offline(cutover, manifest, equivalent).run_id == before.run_id
    after = run_offline(
        cutover, manifest, ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    )
    assert before.run_id != after.run_id
    assert before.research_input.observations == after.research_input.observations[:3]


def test_first_hose_session_waits_for_its_own_eod(cutover: OfflineFixture) -> None:
    early = ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 15))
    waiting = run_offline(cutover, _pin(cutover), early).research_input
    assert waiting.observations[-1].state == SessionState.AWAITING_EOD
    assert waiting.visible_bars == cutover.bars[:1]

    missing = replace(cutover, bars=cutover.bars[:1])
    closed = ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    result = run_offline(missing, _pin(missing), closed).research_input
    assert result.observations[-1].state == SessionState.MISSING_EOD
    with pytest.raises(ValueError, match=r"INPUT_DATE_NOT_COVERED.*MISSING_EOD"):
        result.require_cutoff_bar()


def test_cutover_segments_respect_session_and_adjustment_evidence(
    cutover: OfflineFixture,
) -> None:
    cutoff = ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    result = run_offline(cutover, _pin(cutover), cutoff).research_input
    (segment,) = result.bar_segments()
    assert tuple(item.bar for item in segment) == cutover.bars
    assert segment[1].available_at == at(FIRST_HOSE, 16)

    revision = replace(cutover.versions[1], adjustment_vintage="different-basis")
    revised_bar = replace(cutover.bars[1], version=revision)
    incompatible = replace(
        cutover,
        versions=(cutover.versions[0], revision),
        bars=(cutover.bars[0], revised_bar),
    )
    left, right = run_offline(
        incompatible, _pin(incompatible), cutoff
    ).research_input.bar_segments()
    assert left[0].bar == cutover.bars[0]
    assert right[0].bar == revised_bar


def test_missing_expected_bar_breaks_segment_before_the_next_valid_bar(
    cutover: OfflineFixture,
) -> None:
    missing_day = HALT_DAYS[0]
    facts = (
        replace(cutover.listing_facts[0], ends_before=HALT_DAYS[-1]),
        replace(cutover.listing_facts[1], starts_on=HALT_DAYS[-1]),
        cutover.listing_facts[2],
    )
    missing = replace(cutover, listing_facts=facts)
    result = run_offline(
        missing, _pin(missing), ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    ).research_input
    assert result.observations[1].session.business_date == missing_day
    assert result.observations[1].state == SessionState.MISSING_EOD
    assert [len(segment) for segment in result.bar_segments()] == [1, 1]


def test_bar_availability_includes_late_evidence_for_skipped_session(
    cutover: OfflineFixture,
) -> None:
    late = at(FIRST_HOSE, 17)
    facts = (
        cutover.listing_facts[0],
        replace(cutover.listing_facts[1], known_at=late),
        cutover.listing_facts[2],
    )
    new_bar = replace(
        cutover.bars[1],
        adjusted=replace(cutover.bars[1].adjusted, high=52_000),
    )
    fixture = replace(cutover, listing_facts=facts, bars=(cutover.bars[0], new_bar))
    before = run_offline(
        fixture, _pin(fixture), ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 16))
    ).research_input
    assert [len(segment) for segment in before.bar_segments()] == [1, 1]
    assert TrailingExtrema(window=2).detect(before) == ()

    after = run_offline(
        fixture, _pin(fixture), ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    ).research_input
    (segment,) = after.bar_segments()
    assert window_available_at(segment) == late
    assert window_available_at(segment[1:]) == at(FIRST_HOSE, 16)
    (swing,) = TrailingExtrema(window=2).detect(after)
    assert swing.confirmed_at == late
    metrics = calculate_volatility(after)
    assert metrics[-1].available_at == late
    assert metrics[-1].segment_observations == 2


def test_old_venue_request_does_not_consume_the_new_venue_bar(
    cutover: OfflineFixture,
) -> None:
    old_venue = SessionRequest(FIRST_HOSE, "HNX")
    fixture = replace(
        cutover,
        requests=(*cutover.requests[:-1], old_venue),
        calendar=(*cutover.calendar, replace(cutover.calendar[-1], request=old_venue)),
    )
    result = run_offline(
        fixture, _pin(fixture), ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    ).research_input
    assert result.observations[-1].state == SessionState.UNKNOWN_LISTING
    assert result.visible_bars == cutover.bars[:1]


def test_scope_and_bars_are_bound_to_verified_digest(cutover: OfflineFixture) -> None:
    pinned = _pin(cutover)
    cutoff = ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    for changed in (
        replace(cutover, requests=cutover.requests[:-1]),
        replace(cutover, bars=cutover.bars[:1]),
    ):
        with pytest.raises(ValueError, match="pinned digest"):
            run_offline(changed, pinned, cutoff)


def test_runner_rejects_re_pinned_duplicate_and_unsupported_fixture_values(
    cutover: OfflineFixture,
) -> None:
    cutoff = ResearchCutoff(FIRST_HOSE, at(FIRST_HOSE, 18))
    duplicate = replace(cutover, bars=(*cutover.bars, cutover.bars[0]))
    with pytest.raises(ValueError, match="Duplicate date"):
        run_offline(duplicate, _pin(duplicate), cutoff)

    malformed = replace(
        cutover,
        bars=(
            replace(cutover.bars[0], volume_shares=Decimal("0.5")),
            *cutover.bars[1:],
        ),
    )
    with pytest.raises(TypeError, match="Unsupported fixture value"):
        run_offline(malformed, _pin(cutover), cutoff)
