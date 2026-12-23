import pytest

from app.entry_setups.alert_timing import (
    METHOD_VERSION,
    PaceEvidence,
    ZoneTimingStatus,
    estimate_sessions_to_zone,
)
from app.market_structure.zones import ZoneKind


@pytest.mark.parametrize("side", [ZoneKind.RESISTANCE, ZoneKind.SUPPORT])
def test_estimates_net_paces_and_bounds_for_both_sides(side: ZoneKind) -> None:
    rising = (90, 90, 97, 95, 98, 90, 91, 91, 95, 99, 100)
    closes = rising if side == ZoneKind.RESISTANCE else tuple(200 - p for p in rising)

    result = estimate_sessions_to_zone(side, 7, closes)

    assert result.status == ZoneTimingStatus.ESTIMATED
    assert result.method_version == METHOD_VERSION
    assert result.paces == (PaceEvidence(3, 3), PaceEvidence(5, 2), PaceEvidence(10, 1))
    assert (
        result.earliest_sessions,
        result.central_sessions,
        result.latest_sessions,
    ) == (
        3,
        4,
        7,
    )
    assert result == estimate_sessions_to_zone(side, 7, closes)


def test_reached_has_zero_remaining_sessions_without_history() -> None:
    result = estimate_sessions_to_zone(ZoneKind.SUPPORT, 0, ())

    assert result.status == ZoneTimingStatus.REACHED
    assert (
        result.earliest_sessions,
        result.central_sessions,
        result.latest_sessions,
    ) == (
        0,
        0,
        0,
    )
    assert result.paces == tuple(PaceEvidence(window, None) for window in (3, 5, 10))


@pytest.mark.parametrize(
    ("closes", "central_pace"),
    [
        ((95, 96, 97, 98, 99), None),
        ((99, 94, 95, 96, 97, 99), 0),
        ((100, 90, 91, 95, 97, 99), -0.2),
    ],
)
def test_missing_flat_or_reversed_central_pace_is_unavailable(
    closes: tuple[float, ...], central_pace: float | None
) -> None:
    result = estimate_sessions_to_zone(ZoneKind.RESISTANCE, 8, closes)

    assert result.status == ZoneTimingStatus.UNAVAILABLE
    assert result.central_sessions is None
    assert result.earliest_sessions is None
    assert result.latest_sessions is None
    assert result.paces[1].price_units_per_session == central_pace
    assert result.paces[0].price_units_per_session > 0


@pytest.mark.parametrize(
    ("closes", "paces", "earliest", "central"),
    [
        ((90, 91, 91, 95, 99, 100), (3, 2, None), 3, 4),
        ((110, 101, 103, 101, 100, 90, 103, 103, 102, 101, 100), (-1, 2, -1), 4, 4),
    ],
)
def test_missing_or_nonpositive_scenario_leaves_latest_open(
    closes: tuple[float, ...],
    paces: tuple[float | None, ...],
    earliest: int,
    central: int,
) -> None:
    result = estimate_sessions_to_zone(ZoneKind.RESISTANCE, 7, closes)

    assert result.status == ZoneTimingStatus.ESTIMATED
    assert tuple(item.price_units_per_session for item in result.paces) == paces
    assert result.earliest_sessions == earliest
    assert result.central_sessions == central
    assert result.latest_sessions is None


@pytest.mark.parametrize("distance", [-1, float("nan"), float("inf")])
def test_distance_must_be_nonnegative_and_finite(distance: float) -> None:
    with pytest.raises(ValueError, match="nonnegative"):
        estimate_sessions_to_zone(ZoneKind.SUPPORT, distance, ())
