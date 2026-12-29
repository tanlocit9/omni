"""Serialize a successful exact-session zone evaluation for MSI-30."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from math import isfinite

from app.entry_setups.early_alerts import (
    RULE_VERSION,
    AlertFrame,
    AlertStatus,
    ZoneAlert,
)
from app.market_structure.eod_adapter import _valid_bar
from app.market_structure.models import EodVersion, PriceBasis, SessionState
from app.market_structure.snapshot import StructureSnapshot, _basis
from app.market_structure.zones import PriceZone, ZoneKind

PUBLICATION_SCHEMA_VERSION = "market-structure-publication-v1"
_DATA_VERSION = re.compile(r"sha256:[0-9a-f]{64}")
_REASONS = {
    "APPROACHING": "CLOSE_APPROACHES_ZONE",
    "TOUCHED_THIS_SESSION": "OHLC_OVERLAPS_ZONE",
    "NEAR_ZONE": "CLOSE_NEAR_ZONE",
    "BREAK": "CLOSE_BEYOND_FAR_EDGE",
}


@dataclass(frozen=True)
class PublicationObservation:
    state: str
    side: ZoneKind
    low: float
    high: float
    distance_atr: float | None
    reason: str
    pivot_date: date
    zone_id: str | None
    toward_zone: bool | None = None
    previous_session_date: date | None = None


@dataclass(frozen=True)
class MarketStructurePublicationRow:
    date: date
    as_of_at: datetime
    instrument_id: str
    listing_id: str
    exchange: str
    code: str
    eod_data_version: str
    input_versions: tuple[EodVersion, ...]
    price_basis: PriceBasis
    currency: str
    units_per_price: int
    adjustment_vintage: str
    open: float
    high: float
    low: float
    close: float
    observations: tuple[PublicationObservation, ...]
    schema_version: str = PUBLICATION_SCHEMA_VERSION
    rule_version: str = RULE_VERSION


def build_publication_row(
    frame: AlertFrame,
    snapshot: StructureSnapshot,
    *,
    approved_eod_versions: tuple[EodVersion, ...],
    prior_eod_versions: tuple[EodVersion, ...] = (),
) -> MarketStructurePublicationRow | None:
    """Return one exact row with current and independently observed prior lineage."""
    cutoff = snapshot.cutoff
    bar = snapshot.cutoff_bar
    if (
        frame.cutoff != cutoff
        or frame.status != AlertStatus.EVALUATED
        or frame.session_state != SessionState.VALID_BAR
        or snapshot.cutoff_session_state != SessionState.VALID_BAR
        or bar is None
        or bar.business_date != cutoff.as_of_date
        or bar.listing.instrument_id != snapshot.instrument_id
        or cutoff.as_of_at.microsecond % 1000 != 0
        or not _valid_bar(bar)
    ):
        return None

    exact = tuple(
        item for item in frame.bars if item.business_date == cutoff.as_of_date
    )
    version = bar.version
    listing = bar.listing
    if (
        exact != (bar,)
        or not all(
            item.strip()
            for item in (
                listing.instrument_id,
                listing.listing_id,
                listing.exchange,
                listing.code,
            )
        )
        or (version.exchange.casefold(), version.code.casefold())
        != (listing.exchange.casefold(), listing.code.casefold())
        or cutoff.as_of_date not in version.covered_dates
        or not version.currency.strip()
        or version.units_per_price <= 0
        or not version.adjustment_vintage.strip()
    ):
        return None

    volatility = snapshot.cutoff_volatility
    if (
        volatility is None
        or volatility.business_date != bar.business_date
        or volatility.atr_14 is None
        or not isfinite(volatility.atr_14)
        or volatility.atr_14 <= 0
        or version not in volatility.source_versions
        or volatility.available_at.utcoffset() is None
        or not cutoff.includes(bar.business_date, volatility.available_at)
    ):
        return None

    zones = tuple(alert.zone for alert in frame.alerts) + frame.breaks
    if any(not _eligible_zone(zone, snapshot) for zone in zones) or any(
        not _eligible_alert(alert) for alert in frame.alerts
    ):
        return None
    sources = {
        version,
        *prior_eod_versions,
        *snapshot.source_versions,
        *volatility.source_versions,
        *(source for alert in frame.alerts for source in alert.source_versions),
        *(
            source
            for zone in zones
            for source in (zone.reference_version, *zone.source_versions)
        ),
        *(source for zone in zones for source in zone.pivots[0].source_versions),
        *(item.version for item in frame.bars),
    }
    if not sources <= set(approved_eod_versions) or any(
        not _DATA_VERSION.fullmatch(source.data_version)
        or source.known_at.utcoffset() is None
        or not cutoff.includes(bar.business_date, source.known_at)
        for source in sources
    ):
        return None
    if any(
        item.listing.instrument_id != snapshot.instrument_id
        or item.business_date not in item.version.covered_dates
        or item.known_at.utcoffset() is None
        or not cutoff.includes(item.business_date, item.known_at)
        for item in frame.bars
    ):
        return None

    observations = {
        _observation(
            alert.zone,
            alert.observation,
            alert.distance_atr,
            alert.zone_id,
            toward_zone=alert.toward_zone,
            previous_session_date=frame.previous_bar_date,
        )
        for alert in frame.alerts
    }
    observations.update(
        _observation(
            zone, "BREAK", None, None, previous_session_date=frame.previous_bar_date
        )
        for zone in frame.breaks
    )
    prices = bar.adjusted
    return MarketStructurePublicationRow(
        date=bar.business_date,
        as_of_at=cutoff.as_of_at.astimezone(UTC),
        instrument_id=listing.instrument_id,
        listing_id=listing.listing_id,
        exchange=listing.exchange,
        code=listing.code,
        eod_data_version=version.data_version,
        input_versions=tuple(sorted(sources, key=_source_key)),
        price_basis=PriceBasis.ADJUSTED,
        currency=version.currency,
        units_per_price=version.units_per_price,
        adjustment_vintage=version.adjustment_vintage,
        open=prices.open,
        high=prices.high,
        low=prices.low,
        close=prices.close,
        observations=tuple(sorted(observations, key=_observation_key)),
    )


def _eligible_alert(alert: ZoneAlert) -> bool:
    return (
        bool(alert.zone_id.strip())
        and alert.rule_version == RULE_VERSION
        and isfinite(alert.distance_atr)
        and alert.distance_atr >= 0
    )


def _eligible_zone(zone: PriceZone, snapshot: StructureSnapshot) -> bool:
    bar = snapshot.cutoff_bar
    return (
        bar is not None
        and 0 < zone.zone_low <= zone.zone_center <= zone.zone_high
        and isfinite(zone.zone_high)
        and _basis(zone.reference_version) == _basis(bar.version)
        and bool(zone.pivots)
        and zone.available_at.utcoffset() is not None
        and snapshot.cutoff.includes(zone.pivots[0].pivot_date, zone.available_at)
        and zone.pivots[0].basis == PriceBasis.ADJUSTED
        and zone.pivots[0].confirmed_at is not None
        and zone.pivots[0].confirmed_at.utcoffset() is not None
        and zone.pivots[0].confirmed_at <= zone.available_at
    )


def _observation(
    zone: PriceZone,
    state: str,
    distance: float | None,
    zone_id: str | None,
    *,
    toward_zone: bool | None = None,
    previous_session_date: date | None = None,
) -> PublicationObservation:
    return PublicationObservation(
        state,
        zone.kind,
        zone.zone_low,
        zone.zone_high,
        distance,
        _REASONS[state],
        zone.pivots[0].pivot_date,
        zone_id,
        toward_zone,
        previous_session_date,
    )


def _observation_key(item: PublicationObservation) -> tuple:
    return (
        item.side,
        item.low,
        item.high,
        item.pivot_date,
        item.state,
        item.zone_id or "",
        -1 if item.distance_atr is None else item.distance_atr,
    )


def _source_key(source: EodVersion) -> tuple:
    return (
        source.exchange,
        source.code,
        source.data_version,
        source.known_at,
        source.adjustment_vintage,
        source.currency,
        source.units_per_price,
        tuple(sorted(source.covered_dates)),
    )
