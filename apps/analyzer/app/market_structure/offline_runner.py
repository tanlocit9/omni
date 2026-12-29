"""Run the Market Structure foundation against one pinned in-memory fixture."""

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time
from hashlib import sha256

from app.market_structure.calendar import (
    CalendarDay,
    ListingFact,
    SessionRequest,
    resolve_sessions,
)
from app.market_structure.contract import (
    EXCHANGE_ZONE,
    FixtureManifest,
    ResearchCutoff,
    ResearchInput,
)
from app.market_structure.eod_adapter import adapt_eod
from app.market_structure.models import EodBar, EodVersion


@dataclass(frozen=True)
class OfflineFixture:
    instrument_id: str
    requests: tuple[SessionRequest, ...]
    calendar: tuple[CalendarDay, ...]
    listing_facts: tuple[ListingFact, ...]
    versions: tuple[EodVersion, ...]
    bars: tuple[EodBar, ...]

    def canonical_bytes(self) -> bytes:
        return _canonical_json(asdict(self))


@dataclass(frozen=True)
class ResearchRun:
    run_id: str
    research_input: ResearchInput


def run_at_day_end(
    fixture: OfflineFixture, manifest: FixtureManifest, day: date
) -> ResearchRun:
    return run_offline(
        fixture,
        manifest,
        ResearchCutoff(day, datetime.combine(day, time.max, EXCHANGE_ZONE)),
    )


def run_offline(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    cutoff: ResearchCutoff,
    *,
    allow_disjoint_versions: bool = False,
) -> ResearchRun:
    """Assemble the as-of input from the same records validated by the digest."""
    manifest.verify_content(fixture.canonical_bytes())
    return _assemble_run(
        fixture, manifest, cutoff, allow_disjoint_versions=allow_disjoint_versions
    )


def bind_offline_fixture(
    fixture: OfflineFixture, manifest: FixtureManifest
) -> Callable[[ResearchCutoff], ResearchRun]:
    """Validate one immutable fixture once for a sequence of in-process cuts."""
    manifest.verify_content(fixture.canonical_bytes())
    return lambda cutoff: _assemble_run(fixture, manifest, cutoff)


def _assemble_run(
    fixture: OfflineFixture,
    manifest: FixtureManifest,
    cutoff: ResearchCutoff,
    *,
    allow_disjoint_versions: bool = False,
) -> ResearchRun:
    sessions = resolve_sessions(
        fixture.instrument_id,
        cutoff,
        manifest,
        fixture.requests,
        fixture.calendar,
        fixture.listing_facts,
    )
    research_input = adapt_eod(
        manifest,
        fixture.instrument_id,
        cutoff,
        sessions,
        fixture.versions,
        fixture.bars,
        allow_disjoint_versions=allow_disjoint_versions,
    )
    identity = {
        "contract_version": research_input.contract_version,
        "manifest": asdict(manifest),
        "as_of_date": cutoff.as_of_date,
        "as_of_at": cutoff.as_of_at.astimezone(UTC),
    }
    return ResearchRun(sha256(_canonical_json(identity)).hexdigest(), research_input)


def _canonical_json(value: dict[str, object]) -> bytes:
    return json.dumps(
        value,
        default=_encode_value,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _encode_value(value: object) -> str | list[date]:
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, frozenset):
        return sorted(value)
    raise TypeError(f"Unsupported fixture value {value!r}")
