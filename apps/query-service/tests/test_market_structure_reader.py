import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.market_structure_contract import SectorChartResponse, SectorScannerResponse
from app.market_structure_reader import (
    AcceptedChartProof,
    BoundChartData,
    EodChartRef,
    read_pinned_chart,
)


@pytest.fixture
def charts():
    fixture = (
        Path(__file__).resolve().parents[3]
        / "libs/contracts/fixtures/market-structure-scanner-v1.json"
    )
    payload = json.loads(fixture.read_text(encoding="utf-8"))
    scanner = SectorScannerResponse.model_validate(payload["scanner"])
    charts = [SectorChartResponse.model_validate(item) for item in payload["charts"]]
    charts_by_pin = {chart.pin: chart for chart in charts}
    return {row.state.value: charts_by_pin[row.pin] for row in scanner.rows if row.pin}


def evidence(chart):
    pin = chart.pin
    source = EodChartRef(pin.listing_id, pin.eod_data_version, "fixture-immutable-eod")
    return AcceptedChartProof(pin, source), BoundChartData(
        source, chart.price_unit, chart.bars
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["VALID_EMPTY", "STALE"])
async def test_reads_exact_chart_only_after_proof(charts, state):
    chart = charts[state]
    proof, data = evidence(chart)
    events = []

    async def read_proof(pin):
        assert pin == chart.pin
        events.append("proof")
        return proof

    async def read_eod(source):
        assert source == data.source
        assert source.data_version != chart.pin.analysis_data_version
        events.append("eod")
        return data

    assert (
        await read_pinned_chart(chart.pin, read_proof=read_proof, read_eod=read_eod)
        == chart
    )
    assert events == ["proof", "eod"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid", ["missing", "pin", "listing", "analysis_as_eod", "empty_id", "null_id"]
)
async def test_missing_or_wrong_proof_prevents_even_a_warm_eod_read(charts, invalid):
    chart = charts["STALE"]
    proof, data = evidence(chart)
    match invalid:
        case "missing":
            proof = None
        case "pin":
            proof = replace(proof, pin=charts["VALID_EMPTY"].pin)
        case "listing":
            proof = replace(proof, eod=replace(proof.eod, listing_id="other-listing"))
        case "analysis_as_eod":
            proof = replace(
                proof,
                eod=replace(proof.eod, data_version=chart.pin.analysis_data_version),
            )
        case "empty_id":
            proof = replace(proof, eod=replace(proof.eod, storage_version_id=" "))
        case "null_id":
            proof = replace(proof, eod=replace(proof.eod, storage_version_id="null"))

    read_proof = AsyncMock(return_value=proof)
    read_eod = AsyncMock(return_value=data)
    assert (
        await read_pinned_chart(chart.pin, read_proof=read_proof, read_eod=read_eod)
        is None
    )
    read_proof.assert_awaited_once_with(chart.pin)
    read_eod.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid", ["missing", "different_bytes", "missing_pinned_day"]
)
async def test_unavailable_pinned_bytes_never_substitute_current_data(charts, invalid):
    chart = charts["STALE"]
    proof, data = evidence(chart)
    match invalid:
        case "missing":
            data = None
        case "different_bytes":
            data = replace(
                data, source=replace(data.source, storage_version_id="newer")
            )
        case "missing_pinned_day":
            data = replace(data, bars=data.bars[:-1])

    read_eod = AsyncMock(return_value=data)
    assert (
        await read_pinned_chart(
            chart.pin, read_proof=AsyncMock(return_value=proof), read_eod=read_eod
        )
        is None
    )
    read_eod.assert_awaited_once_with(proof.eod)
