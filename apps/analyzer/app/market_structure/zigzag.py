"""A causal ATR reversal candidate on pinned offline EOD observations."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from math import isfinite

from app.market_structure.contract import ResearchInput
from app.market_structure.models import PriceBasis, Swing, SwingDirection
from app.market_structure.volatility import Volatility, calculate_volatility

RULE_VERSION = "atr-zigzag-v1"


@dataclass(frozen=True)
class ZigZagEvaluation:
    confirmed: tuple[Swing, ...]
    # Before the first reversal both directions can still be open.
    provisional: tuple[Swing, ...]


@dataclass(frozen=True)
class _Extreme:
    direction: SwingDirection
    price: float
    business_date: date
    reversal: float


@dataclass(frozen=True)
class AtrZigZag:
    """Freeze the reversal distance at the candidate's adjusted high or low."""

    atr_multiplier: float = 2.0

    def __post_init__(self) -> None:
        if not isfinite(self.atr_multiplier) or self.atr_multiplier <= 0:
            raise ValueError("ATR multiplier must be finite and positive")

    def detect(
        self,
        research: ResearchInput,
        atr_by_date: Sequence[tuple[date, float]] = (),
    ) -> tuple[Swing, ...]:
        return self.evaluate(research, atr_by_date).confirmed

    def evaluate(
        self,
        research: ResearchInput,
        atr_by_date: Sequence[tuple[date, float]] = (),
    ) -> ZigZagEvaluation:
        metrics = {row.business_date: row for row in calculate_volatility(research)}
        # Callers may supply ATR values for comparison, but cannot substitute
        # values from a different cutoff, segment or data version.
        _validate_atr(atr_by_date, metrics)

        confirmed: list[Swing] = []
        provisional: tuple[Swing, ...] = ()
        for segment in research.bar_segments():
            high = low = None
            seeking: SwingDirection | None = None
            latest = metrics[segment[-1].bar.business_date]
            for item in segment:
                bar = item.bar
                metric = metrics[bar.business_date]
                atr = metric.atr_14
                if atr is None or atr <= 0:
                    continue

                distance = atr * self.atr_multiplier
                day = bar.business_date
                prices = bar.adjusted
                next_high = _Extreme(SwingDirection.HIGH, prices.high, day, distance)
                next_low = _Extreme(SwingDirection.LOW, prices.low, day, distance)
                if seeking != SwingDirection.LOW and (
                    high is None or next_high.price > high.price
                ):
                    high = next_high
                if seeking != SwingDirection.HIGH and (
                    low is None or next_low.price < low.price
                ):
                    low = next_low

                # A later adjusted close must confirm the turn. Do not infer
                # the order of intrabar highs and lows from daily OHLC.
                turned_high = (
                    high
                    if (
                        high is not None
                        and high.business_date < day
                        and high.price - prices.close >= high.reversal
                    )
                    else None
                )
                turned_low = (
                    low
                    if (
                        low is not None
                        and low.business_date < day
                        and prices.close - low.price >= low.reversal
                    )
                    else None
                )
                if turned_high is not None and turned_low is None:
                    confirmed.append(self._swing(turned_high, metric, confirmed=True))
                    seeking, high, low = SwingDirection.LOW, None, next_low
                elif turned_low is not None and turned_high is None:
                    confirmed.append(self._swing(turned_low, metric, confirmed=True))
                    seeking, high, low = SwingDirection.HIGH, next_high, None

            provisional = tuple(
                self._swing(extreme, latest, confirmed=False)
                for extreme in (high, low)
                if extreme is not None
            )
        return ZigZagEvaluation(tuple(confirmed), provisional)

    def _swing(
        self, extreme: _Extreme, metric: Volatility, *, confirmed: bool
    ) -> Swing:
        return Swing(
            direction=extreme.direction,
            price=extreme.price,
            basis=PriceBasis.ADJUSTED,
            pivot_date=extreme.business_date,
            confirmed_date=metric.business_date if confirmed else None,
            confirmed_at=metric.available_at if confirmed else None,
            rule_version=RULE_VERSION,
            parameter_version=f"atr_multiplier={self.atr_multiplier:g}",
            source_versions=metric.source_versions,
        )


def _validate_atr(
    atr_by_date: Sequence[tuple[date, float]], metrics: dict[date, Volatility]
) -> None:
    supplied = dict(atr_by_date)
    if len(supplied) != len(atr_by_date) or any(
        (row := metrics.get(day)) is None or value != row.atr_14
        for day, value in supplied.items()
    ):
        raise ValueError("Supplied ATR does not match the pinned research input")
