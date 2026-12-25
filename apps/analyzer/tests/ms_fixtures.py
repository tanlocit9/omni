"""Deterministic fixtures for the offline research contract."""

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, time
from hashlib import sha256
from typing import Literal

from app.market_structure.calendar import CalendarDay, ListingFact, SessionRequest
from app.market_structure.contract import EXCHANGE_ZONE, FixtureManifest, ResearchCutoff
from app.market_structure.models import EodBar, EodVersion, Listing, Ohlc

D23 = date(2026, 11, 23)
D24 = date(2026, 11, 24)
D25 = date(2026, 11, 25)
D26 = date(2026, 11, 26)
D27 = date(2026, 11, 27)
INSTRUMENT = "synthetic-zxt"
HNX = Listing(INSTRUMENT, "zxt-hnx", "HNX", "ZXT")
HOSE = Listing(INSTRUMENT, "zxt-hose", "HOSE", "ZXT")
CALENDAR_REV = "synthetic-calendar-v1"
LISTING_REV = "synthetic-listing-v1"

PRICE_SERIES = {
    "monotonic": (10, 11, 12, 13, 14),
    "plateau": (10, 12, 12, 12, 10),
    "symmetric_pivot": (10, 11, 15, 12, 11),
    "double_bottom": (14, 10, 13, 10, 14),
    "range": (12, 13, 12, 13, 12),
    "gap": (10, 11, 18, 19, 18),
}


def at(day: date, hour: int) -> datetime:
    return datetime.combine(day, time(hour), tzinfo=EXCHANGE_ZONE)


def price_fixture(name: str) -> tuple[EodBar, ...]:
    days = (D23, D24, D25, D26, D27)
    values = PRICE_SERIES[name]
    version = EodVersion(
        "HNX",
        "ZXT",
        f"fixture-eod-{name}",
        frozenset(days),
        at(D27, 16),
        "pattern-v1",
        "VND",
        1,
    )
    return tuple(
        EodBar(
            HNX,
            day,
            version,
            at(day, 16),
            Ohlc(high - 1, high, high - 2, high - 1),
            volume_shares=100,
        )
        for day, high in zip(days, values, strict=True)
    )


@dataclass(frozen=True)
class TransferFixture:
    manifest: FixtureManifest
    payload: bytes
    cutoff: ResearchCutoff
    requests: tuple[SessionRequest, ...]
    calendar: tuple[CalendarDay, ...]
    facts: tuple[ListingFact, ...]
    versions: tuple[EodVersion, ...]
    bars: tuple[EodBar, ...]


def transfer_fixture(
    variant: Literal["original", "missing", "corrected"] = "original",
) -> TransferFixture:
    corrected = variant == "corrected"
    cutoff = ResearchCutoff(D27, at(D27, 19))
    requests = (
        SessionRequest(D23, "HNX"),
        SessionRequest(D24, "HNX"),
        SessionRequest(D25, "HOSE"),
        SessionRequest(D26, "HOSE"),
        SessionRequest(D27, "HOSE"),
    )
    calendar = tuple(
        CalendarDay(request, CALENDAR_REV, at(D23, 8), at(request.business_date, 16))
        for request in requests
    )
    end = date(2026, 11, 28)
    facts = (
        ListingFact(INSTRUMENT, D23, D25, LISTING_REV, at(D23, 8), "start", HNX),
        ListingFact(INSTRUMENT, D25, D26, LISTING_REV, at(D25, 8), "halt", None),
        ListingFact(INSTRUMENT, D26, end, LISTING_REV, at(D26, 8), "transfer", HOSE),
    )
    hnx = EodVersion(
        "HNX",
        "ZXT",
        "fixture-eod-hnx-v1",
        frozenset({D23, D24}),
        at(D24, 16),
        "split-adjustment-v1",
        "VND",
        1,
    )
    hose = EodVersion(
        "HOSE",
        "ZXT",
        f"fixture-eod-hose-{variant}",
        frozenset({D27} if variant == "missing" else {D26, D27}),
        at(D27, 18 if corrected else 16),
        "split-adjustment-v1",
        "VND",
        1,
    )
    versions = (hnx, hose)
    first_hose = (
        ()
        if variant == "missing"
        else (_bar(HOSE, D26, hose, 51_000 if corrected else 50_000, 50_000, 0),)
    )
    bars = (
        _bar(HNX, D23, hnx, 50_000, 100_000, 100),
        _bar(HNX, D24, hnx, 50_000, 100_000, 110),
        *first_hose,
        _bar(HOSE, D27, hose, 52_000, 52_000, None),
    )
    payload = json.dumps(
        {
            "calendar": [asdict(day) for day in calendar],
            "facts": [asdict(fact) for fact in facts],
            "versions": [asdict(version) for version in versions],
            "bars": [asdict(bar) for bar in bars],
        },
        default=_encode_value,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    manifest = FixtureManifest(
        "synthetic-transfer",
        variant,
        CALENDAR_REV,
        LISTING_REV,
        sha256(payload).hexdigest(),
    )
    return TransferFixture(
        manifest, payload, cutoff, requests, calendar, facts, versions, bars
    )


def _bar(
    listing: Listing,
    day: date,
    version: EodVersion,
    adjusted: int,
    raw: int,
    volume: int | None,
) -> EodBar:
    return EodBar(
        listing,
        day,
        version,
        at(day, 16),
        Ohlc(adjusted, adjusted + 1_000, adjusted - 1_000, adjusted),
        Ohlc(raw, raw + 1_000, raw - 1_000, raw),
        volume,
    )


def _encode_value(value: object) -> str | list[date]:
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, frozenset):
        return sorted(value)
    raise TypeError(f"Unsupported fixture value {value!r}")
