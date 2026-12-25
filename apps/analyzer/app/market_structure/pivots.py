"""Symmetric, as-of pivot candidates on contiguous adjusted EOD bars."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime

from app.market_structure.contract import (
    AvailableBar,
    ResearchInput,
    window_available_at,
)
from app.market_structure.models import EodVersion, PriceBasis, Swing, SwingDirection

RULE_VERSION = "confirmed-pivots-v1"


@dataclass(frozen=True)
class ProvisionalLeg:
    """The open leg tracks progress and does not add a confirmed pivot."""

    anchor: Swing | None
    through: date | None


@dataclass(frozen=True)
class PivotEvaluation:
    confirmed: tuple[Swing, ...]
    trailing_leg: ProvisionalLeg


@dataclass(frozen=True)
class _Candidate:
    pivot_date: date
    confirmed_date: date
    available_at: datetime
    high: float | None
    low: float | None
    source_versions: tuple[EodVersion, ...]


@dataclass(frozen=True)
class ConfirmedPivots:
    k: int = 2

    def __post_init__(self) -> None:
        if self.k < 1:
            raise ValueError("Pivot width k must be at least 1")

    def detect(
        self,
        research: ResearchInput,
        atr_by_date: Sequence[tuple[date, float]] = (),
    ) -> tuple[Swing, ...]:
        return self.evaluate(research).confirmed

    def evaluate(self, research: ResearchInput) -> PivotEvaluation:
        segments = research.bar_segments()
        candidates = sorted(
            self._candidates(segments),
            key=lambda candidate: (candidate.available_at, candidate.confirmed_date),
        )
        confirmed: list[Swing] = []
        for candidate in candidates:
            prior = confirmed[-1] if confirmed else None
            if prior is not None and candidate.pivot_date <= prior.pivot_date:
                # Late data can qualify an older window after the chain has moved on.
                continue
            high = (
                candidate.high
                if prior is None or prior.direction == SwingDirection.LOW
                else None
            )
            low = (
                candidate.low
                if prior is None or prior.direction == SwingDirection.HIGH
                else None
            )
            if high is not None and low is None:
                direction, price = SwingDirection.HIGH, high
            elif low is not None and high is None:
                direction, price = SwingDirection.LOW, low
            else:
                continue
            confirmed.append(
                Swing(
                    direction=direction,
                    price=price,
                    basis=PriceBasis.ADJUSTED,
                    pivot_date=candidate.pivot_date,
                    confirmed_date=candidate.confirmed_date,
                    confirmed_at=candidate.available_at,
                    rule_version=RULE_VERSION,
                    parameter_version=f"k={self.k}",
                    source_versions=candidate.source_versions,
                )
            )
        return PivotEvaluation(
            tuple(confirmed),
            ProvisionalLeg(
                anchor=confirmed[-1] if confirmed else None,
                through=segments[-1][-1].bar.business_date if segments else None,
            ),
        )

    def _candidates(
        self, segments: tuple[tuple[AvailableBar, ...], ...]
    ) -> Iterator[_Candidate]:
        for segment in segments:
            for center in range(self.k, len(segment) - self.k):
                window = segment[center - self.k : center + self.k + 1]
                left, middle, right = (
                    window[: self.k],
                    window[self.k],
                    window[self.k + 1 :],
                )
                high, low = middle.bar.adjusted.high, middle.bar.adjusted.low
                high_qualifies = all(p.bar.adjusted.high < high for p in left) and all(
                    p.bar.adjusted.high <= high for p in right
                )
                low_qualifies = all(p.bar.adjusted.low > low for p in left) and all(
                    p.bar.adjusted.low >= low for p in right
                )
                if high_qualifies or low_qualifies:
                    yield _Candidate(
                        pivot_date=middle.bar.business_date,
                        confirmed_date=right[-1].bar.business_date,
                        available_at=window_available_at(window),
                        high=high if high_qualifies else None,
                        low=low if low_qualifies else None,
                        source_versions=tuple(
                            dict.fromkeys(p.bar.version for p in window)
                        ),
                    )
