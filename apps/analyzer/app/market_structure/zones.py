"""As-of support and resistance bands for the approved offline pivot baseline."""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from math import isfinite

from app.market_structure.contract import AvailableBar, ResearchInput, _price_basis
from app.market_structure.models import EodBar, EodVersion, Swing, SwingDirection
from app.market_structure.pivots import ConfirmedPivots
from app.market_structure.volatility import Volatility, calculate_volatility

ZONE_RULE_VERSION = "atr-price-zones-v1"


class ZoneKind(StrEnum):
    SUPPORT = "SUPPORT"
    RESISTANCE = "RESISTANCE"


class ZoneStatus(StrEnum):
    ACTIVE = "ACTIVE"
    BROKEN = "BROKEN"
    EXPIRED = "EXPIRED"


@dataclass(frozen=True)
class ZoneParameters:
    half_width_atr: float = 0.5
    expire_after_bars: int = 20

    def __post_init__(self) -> None:
        if not isfinite(self.half_width_atr) or self.half_width_atr <= 0:
            raise ValueError("Zone width must be a finite positive ATR fraction")
        if self.expire_after_bars < 1:
            raise ValueError("Zone expiry requires at least one observed bar")


@dataclass(frozen=True)
class PriceZone:
    kind: ZoneKind
    status: ZoneStatus
    zone_low: float
    zone_high: float
    zone_center: float
    available_at: datetime
    pivots: tuple[Swing, ...]
    touch_count: int
    first_touch_date: date | None
    last_touch_date: date | None
    bars_since_touch: int
    mean_rebound_atr: float | None
    status_date: date | None
    reference_version: EodVersion
    source_versions: tuple[EodVersion, ...]
    rule_version: str = ZONE_RULE_VERSION


def pivot_shape(pivot: Swing) -> tuple[object, ...]:
    """Economic identity across snapshots that retain the same confirmed pivot."""
    return (
        pivot.direction,
        pivot.price,
        pivot.basis,
        pivot.pivot_date,
        pivot.confirmed_date,
        pivot.rule_version,
        pivot.parameter_version,
    )


@dataclass(frozen=True)
class _Seed:
    swing: Swing
    atr: float
    ready_at: datetime
    confirmed_date: date
    bar: EodBar
    versions: tuple[EodVersion, ...]

    @property
    def kind(self) -> ZoneKind:
        return (
            ZoneKind.SUPPORT
            if self.swing.direction == SwingDirection.LOW
            else ZoneKind.RESISTANCE
        )


@dataclass
class _Zone:
    seed: _Seed
    low: float
    high: float
    pivots: list[Swing] = field(default_factory=list)
    versions: dict[EodVersion, None] = field(default_factory=dict)
    status: ZoneStatus = ZoneStatus.ACTIVE
    status_date: date | None = None
    touch_count: int = 0
    first_touch: date | None = None
    last_touch: date | None = None
    idle_bars: int = 0
    touching: bool = False
    touch_atr: float | None = None
    rebound_total: float = 0.0
    rebound_count: int = 0

    def add(self, seed: _Seed) -> None:
        self.pivots.append(seed.swing)
        self.versions.update(dict.fromkeys(seed.versions))

    def observe(
        self, row: AvailableBar, metric: Volatility, consecutive: bool, expiry: int
    ) -> None:
        bar = row.bar
        prices = bar.adjusted
        day = bar.business_date
        self.versions[bar.version] = None
        favorable = (
            prices.close - self.high
            if self.seed.kind == ZoneKind.SUPPORT
            else self.low - prices.close
        )
        broken = (
            prices.close < self.low
            if self.seed.kind == ZoneKind.SUPPORT
            else prices.close > self.high
        )
        if broken:
            self.status, self.status_date = ZoneStatus.BROKEN, day
            return

        ongoing = consecutive and self.touching
        touches = prices.high >= self.low and prices.low <= self.high
        if touches:
            if not ongoing:
                self.touch_count += 1
                self.first_touch = self.first_touch or day
                atr = metric.atr_14
                self.touch_atr = None
                if (
                    atr is not None
                    and atr > 0
                    and metric.available_at <= row.available_at
                ):
                    self.touch_atr = atr
                    self.versions.update(dict.fromkeys(metric.source_versions))
            self.last_touch = day
            self.idle_bars = 0
        else:
            if ongoing and self.touch_atr is not None and favorable > 0:
                self.rebound_total += favorable / self.touch_atr
                self.rebound_count += 1
            self.idle_bars += 1
            if self.idle_bars >= expiry:
                self.status, self.status_date = ZoneStatus.EXPIRED, day
        self.touching = touches

    def snapshot(self) -> PriceZone:
        return PriceZone(
            kind=self.seed.kind,
            status=self.status,
            zone_low=self.low,
            zone_high=self.high,
            zone_center=self.seed.swing.price,
            available_at=self.seed.ready_at,
            pivots=tuple(self.pivots),
            touch_count=self.touch_count,
            first_touch_date=self.first_touch,
            last_touch_date=self.last_touch,
            bars_since_touch=self.idle_bars,
            mean_rebound_atr=(
                self.rebound_total / self.rebound_count if self.rebound_count else None
            ),
            status_date=self.status_date,
            reference_version=self.seed.bar.version,
            source_versions=tuple(self.versions),
        )


def build_price_zones(
    research: ResearchInput, parameters: ZoneParameters = ZoneParameters()
) -> tuple[PriceZone, ...]:
    """Build bands from the owner-selected Confirmed Pivots k=2 baseline."""
    return _build_zones(
        research,
        ConfirmedPivots(k=2).detect(research),
        calculate_volatility(research),
        parameters,
    )


def _build_zones(
    research: ResearchInput,
    swings: tuple[Swing, ...],
    volatility: tuple[Volatility, ...],
    parameters: ZoneParameters,
) -> tuple[PriceZone, ...]:
    segments = research.bar_segments()
    observed = {
        row.bar.business_date: row.bar for segment in segments for row in segment
    }
    atr_rows = {row.business_date: row for row in volatility}
    seeds = []
    for swing in swings:
        metric = atr_rows.get(swing.pivot_date)
        if swing.confirmed_at is None or swing.confirmed_date is None or metric is None:
            continue
        atr = metric.atr_14
        ready_at = max(swing.confirmed_at, metric.available_at)
        if (
            atr is None
            or atr <= 0
            or not research.cutoff.includes(swing.confirmed_date, ready_at)
        ):
            continue
        versions = tuple(
            dict.fromkeys((*swing.source_versions, *metric.source_versions))
        )
        seeds.append(
            _Seed(
                swing,
                atr,
                ready_at,
                swing.confirmed_date,
                observed[swing.pivot_date],
                versions,
            )
        )
    seeds.sort(
        key=lambda seed: (
            seed.ready_at,
            seed.confirmed_date,
            seed.swing.pivot_date,
            seed.kind,
            seed.swing.price,
        )
    )

    # Process known events by availability. A back-inserted older bar cannot
    # amend an already observed touch episode. Seeds become usable after their
    # confirmation, so the confirmation bar itself cannot count as a touch.
    bars = sorted(
        (
            (row.available_at, row.bar.business_date, segment, index, row)
            for segment, items in enumerate(segments)
            for index, row in enumerate(items)
        ),
        key=lambda item: (item[0], item[1]),
    )
    zones: list[_Zone] = []
    pending = iter(seeds)
    next_seed = next(pending, None)
    previous = None
    for available, day, segment, index, row in bars:
        while next_seed is not None and next_seed.ready_at < available:
            _add_seed(zones, next_seed, parameters.half_width_atr)
            next_seed = next(pending, None)
        if previous is not None and day <= previous[0]:
            continue
        bridge = row.preceding_evidence_known_at
        consecutive = previous is not None and previous[1:] == (segment, index - 1)
        consecutive = consecutive and (bridge is None or bridge <= available)
        previous = (day, segment, index)
        metric = atr_rows[day]
        basis = _price_basis(row.bar)
        for zone in zones:
            if (
                zone.status == ZoneStatus.ACTIVE
                and day > zone.seed.confirmed_date
                and _price_basis(zone.seed.bar) == basis
            ):
                zone.observe(row, metric, consecutive, parameters.expire_after_bars)

    if next_seed is not None:
        _add_seed(zones, next_seed, parameters.half_width_atr)
    for seed in pending:
        _add_seed(zones, seed, parameters.half_width_atr)
    return tuple(zone.snapshot() for zone in zones)


def _add_seed(zones: list[_Zone], seed: _Seed, half_width_atr: float) -> None:
    eligible = []
    basis = _price_basis(seed.bar)
    for zone in zones:
        if (
            zone.status != ZoneStatus.ACTIVE
            or zone.seed.kind != seed.kind
            or _price_basis(zone.seed.bar) != basis
        ):
            continue
        distance = abs(seed.swing.price - zone.seed.swing.price) / min(
            seed.atr, zone.seed.atr
        )
        if distance <= half_width_atr:
            eligible.append((distance, zone))
    if eligible:
        # Stable min keeps the first-created zone when normalized distances tie.
        min(eligible, key=lambda item: item[0])[1].add(seed)
    else:
        radius = seed.atr * half_width_atr
        zone = _Zone(
            seed, max(0.0, seed.swing.price - radius), seed.swing.price + radius
        )
        zone.add(seed)
        zones.append(zone)
