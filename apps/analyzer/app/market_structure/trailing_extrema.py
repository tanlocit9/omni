"""Causal trailing-window swing candidates for offline research."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.market_structure.contract import ResearchInput, window_available_at
from app.market_structure.models import PriceBasis, Swing, SwingDirection


@dataclass(frozen=True)
class TrailingExtrema:
    """Use an inclusive window of three eligible bars by research default."""

    window: int = 3

    def __post_init__(self) -> None:
        if self.window < 2:
            raise ValueError("Trailing extrema window must contain at least two bars")

    def detect(
        self,
        research: ResearchInput,
        atr_by_date: Sequence[tuple[date, float]] = (),
    ) -> tuple[Swing, ...]:
        """Emit strict breakouts. Ties and warm-up periods emit nothing."""
        swings = []
        for segment in research.bar_segments():
            for end in range(self.window, len(segment) + 1):
                lookback = segment[end - self.window : end]
                prior = lookback[:-1]
                current = lookback[-1].bar
                extrema = []
                if current.adjusted.high > max(row.bar.adjusted.high for row in prior):
                    extrema.append((SwingDirection.HIGH, current.adjusted.high))
                if current.adjusted.low < min(row.bar.adjusted.low for row in prior):
                    extrema.append((SwingDirection.LOW, current.adjusted.low))
                if not extrema:
                    continue

                available_at = window_available_at(lookback)
                versions = tuple(dict.fromkeys(row.bar.version for row in lookback))
                swings.extend(
                    Swing(
                        direction=direction,
                        price=price,
                        basis=PriceBasis.ADJUSTED,
                        pivot_date=current.business_date,
                        confirmed_date=current.business_date,
                        confirmed_at=available_at,
                        rule_version="trailing-extrema-v1",
                        parameter_version=f"window={self.window}",
                        source_versions=versions,
                    )
                    for direction, price in extrema
                )
        return tuple(swings)
