"""Read a Market Structure chart through an exact accepted analysis proof."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.market_structure_contract import (
    AnalysisPin,
    SectorChartBar,
    SectorChartResponse,
    validate_chart_pin,
)


@dataclass(frozen=True)
class EodChartRef:
    listing_id: str
    data_version: str
    storage_version_id: str


@dataclass(frozen=True)
class AcceptedChartProof:
    pin: AnalysisPin
    eod: EodChartRef


@dataclass(frozen=True)
class BoundChartData:
    source: EodChartRef
    price_unit: str
    bars: tuple[SectorChartBar, ...]


async def read_pinned_chart(
    pin: AnalysisPin,
    *,
    read_proof: Callable[[AnalysisPin], Awaitable[AcceptedChartProof | None]],
    read_eod: Callable[[EodChartRef], Awaitable[BoundChartData | None]],
) -> SectorChartResponse | None:
    """Read an exact accepted pin, or report that its chart is unavailable.

    The proof provider resolves authorized, accepted analysis identities. The EOD
    provider reads and verifies the immutable version before returning bound data.
    A provider represents missing proof or bytes with None.
    """
    proof = await read_proof(pin)
    if proof is None or proof.pin != pin:
        return None

    eod = proof.eod
    if (
        eod.listing_id != pin.listing_id
        or eod.data_version != pin.eod_data_version
        or not eod.storage_version_id.strip()
        or eod.storage_version_id == "null"
    ):
        return None

    data = await read_eod(eod)
    if data is None or data.source != eod:
        return None

    try:
        chart = SectorChartResponse(
            pin=proof.pin, price_unit=data.price_unit, bars=data.bars
        )
        validate_chart_pin(pin, chart)
    except ValueError:
        return None
    return chart
