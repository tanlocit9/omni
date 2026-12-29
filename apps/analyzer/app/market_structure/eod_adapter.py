"""Assemble research observations from in-memory sessions and pinned EOD bars."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from math import isfinite

from app.market_structure.contract import (
    FixtureManifest,
    ResearchCutoff,
    ResearchInput,
    require_aware,
)
from app.market_structure.models import (
    EodBar,
    EodVersion,
    Observation,
    Ohlc,
    Session,
    SessionState,
)


def adapt_eod(
    manifest: FixtureManifest,
    instrument_id: str,
    cutoff: ResearchCutoff,
    sessions: Iterable[Session],
    versions: Iterable[EodVersion],
    bars: Iterable[EodBar],
    *,
    allow_disjoint_versions: bool = False,
) -> ResearchInput:
    pinned: dict[tuple[str, str], list[EodVersion]] = defaultdict(list)
    for version in versions:
        key = (version.exchange, version.code)
        require_aware(version.known_at)
        if pinned[key] and not allow_disjoint_versions:
            raise ValueError("Pin one EOD version per listing partition")
        if any(v.covered_dates & version.covered_dates for v in pinned[key]):
            raise ValueError("Pinned EOD versions overlap on a trading date")
        if (
            not version.data_version
            or not version.adjustment_vintage
            or not version.currency
            or version.units_per_price <= 0
        ):
            raise ValueError("EOD version requires lineage, currency and price units")
        pinned[key].append(version)

    visible_versions = tuple(
        version
        for key in sorted(pinned)
        for version in pinned[key]
        if version.known_at <= cutoff.as_of_at
    )
    if len({(v.currency, v.units_per_price) for v in visible_versions}) > 1:
        raise ValueError("One research input requires a consistent price unit")

    visible_bars: dict[tuple[str, date], EodBar] = {}
    date_keys = set()
    for bar in bars:
        if not cutoff.includes(bar.business_date, bar.known_at):
            continue
        partition = (bar.listing.exchange, bar.listing.code)
        if bar.listing.instrument_id != instrument_id or bar.version not in pinned.get(
            partition, ()
        ):
            raise ValueError("EOD row does not match the pinned instrument and version")
        if bar.version.known_at > cutoff.as_of_at:
            continue
        if bar.business_date not in bar.version.covered_dates:
            raise ValueError("EOD row is outside the pinned date coverage")

        date_key = (partition, bar.business_date)
        listing_key = (bar.listing.listing_id, bar.business_date)
        if date_key in date_keys or listing_key in visible_bars:
            raise ValueError("Duplicate date in pinned EOD partition or listing")
        date_keys.add(date_key)
        visible_bars[listing_key] = bar

    ordered = sorted(
        (session for session in sessions if session.business_date <= cutoff.as_of_date),
        key=lambda session: session.business_date,
    )
    if len({session.business_date for session in ordered}) != len(ordered):
        raise ValueError("Duplicate research session date")

    return ResearchInput(
        manifest=manifest,
        instrument_id=instrument_id,
        cutoff=cutoff,
        eod_versions=visible_versions,
        observations=tuple(
            _observe_session(instrument_id, cutoff, session, visible_bars)
            for session in ordered
        ),
    )


def _observe_session(
    instrument_id: str,
    cutoff: ResearchCutoff,
    session: Session,
    visible_bars: dict[tuple[str, date], EodBar],
) -> Observation:
    if session.state != SessionState.EXPECTED:
        return Observation(session, session.state)

    listing = session.listing
    due = session.expected_eod_at
    if listing is None or listing.instrument_id != instrument_id or due is None:
        raise ValueError(
            "Expected session requires its listing and EOD availability time"
        )
    require_aware(due)
    if cutoff.as_of_at < due:
        return Observation(session, SessionState.AWAITING_EOD)

    bar = visible_bars.get((listing.listing_id, session.business_date))
    if bar is None:
        return Observation(session, SessionState.MISSING_EOD)
    if bar.listing != listing or not _valid_bar(bar):
        return Observation(session, SessionState.INVALID_BAR)
    return Observation(session, SessionState.VALID_BAR, bar)


def _valid_bar(bar: EodBar) -> bool:
    return (
        _valid_prices(bar.adjusted)
        and (bar.raw is None or _valid_prices(bar.raw))
        and (
            bar.volume_shares is None
            or (type(bar.volume_shares) is int and bar.volume_shares >= 0)
        )
    )


def _valid_prices(prices: Ohlc) -> bool:
    values = (prices.open, prices.high, prices.low, prices.close)
    return (
        all(
            type(value) in (int, float) and isfinite(value) and value > 0
            for value in values
        )
        and prices.low <= min(prices.open, prices.close)
        and max(prices.open, prices.close) <= prices.high
    )
