"""Calculate causal volatility features on validated offline EOD segments."""

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from statistics import fmean, stdev

from app.market_structure.contract import AvailableBar, ResearchInput
from app.market_structure.models import EodVersion, Ohlc

ATR_PERIOD = 14
SHORT_WINDOW = 20
LONG_WINDOW = 60


@dataclass(frozen=True)
class Volatility:
    business_date: date
    available_at: datetime
    source_versions: tuple[EodVersion, ...]
    segment_observations: int
    true_range: float
    atr_14: float | None
    atr_pct: float | None  # ATR / adjusted close, expressed as a fraction.
    rolling_high_20: float | None
    rolling_low_20: float | None
    rolling_high_60: float | None
    rolling_low_60: float | None
    volume_ratio: float | None
    return_volatility: float | None


def calculate_volatility(research: ResearchInput) -> tuple[Volatility, ...]:
    """Return one result per available bar. Warm-up values remain null."""
    return tuple(
        item
        for segment in research.bar_segments()
        for item in _segment_volatility(segment)
    )


def _segment_volatility(segment: tuple[AvailableBar, ...]) -> Iterator[Volatility]:
    prices: deque[Ohlc] = deque(maxlen=LONG_WINDOW)
    volumes: deque[int | None] = deque(maxlen=SHORT_WINDOW)
    returns: deque[float] = deque(maxlen=SHORT_WINDOW)
    seed: list[float] = []
    source_versions: dict[EodVersion, None] = {}
    previous_close = None
    atr = None
    available_at = segment[0].available_at

    for count, observation in enumerate(segment, start=1):
        bar = observation.bar
        adjusted = bar.adjusted
        true_range = adjusted.high - adjusted.low
        if previous_close is not None:
            true_range = max(
                true_range,
                abs(adjusted.high - previous_close),
                abs(adjusted.low - previous_close),
            )
            returns.append(adjusted.close / previous_close - 1)
        previous_close = adjusted.close

        if atr is None:
            seed.append(true_range)
            if count == ATR_PERIOD:
                atr = fmean(seed)
        else:
            atr += (true_range - atr) / ATR_PERIOD

        ratio = _volume_ratio(bar.volume_shares, volumes)
        volumes.append(bar.volume_shares)
        prices.append(adjusted)
        high_20, low_20 = _extrema(prices, SHORT_WINDOW)
        high_60, low_60 = _extrema(prices, LONG_WINDOW)
        # Recursive ATR carries the segment's full prefix lineage.
        source_versions[bar.version] = None
        available_at = max(
            available_at,
            observation.available_at,
            observation.preceding_evidence_known_at or observation.available_at,
        )

        yield Volatility(
            business_date=bar.business_date,
            available_at=available_at,
            source_versions=tuple(source_versions),
            segment_observations=count,
            true_range=true_range,
            atr_14=atr,
            atr_pct=None if atr is None else atr / adjusted.close,
            rolling_high_20=high_20,
            rolling_low_20=low_20,
            rolling_high_60=high_60,
            rolling_low_60=low_60,
            volume_ratio=ratio,
            return_volatility=stdev(returns) if len(returns) == SHORT_WINDOW else None,
        )


def _extrema(prices: deque[Ohlc], length: int) -> tuple[float | None, float | None]:
    if len(prices) < length:
        return None, None
    window = tuple(prices)[-length:]
    return max(price.high for price in window), min(price.low for price in window)


def _volume_ratio(volume: int | None, prior: deque[int | None]) -> float | None:
    available = [value for value in prior if value is not None]
    if volume is None or len(available) < SHORT_WINDOW:
        return None
    prior_mean = fmean(available)
    return volume / prior_mean if prior_mean > 0 else None
