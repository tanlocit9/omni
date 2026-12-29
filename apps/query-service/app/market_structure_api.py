"""Market Structure HTTP reads backed by an explicitly supplied source."""

import json
from pathlib import Path
from typing import Protocol

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api import _require_actor
from app.market_structure_contract import (
    AnalysisPin,
    SectorChartResponse,
    SectorScannerResponse,
)
from app.market_structure_reader import (
    AcceptedChartProof,
    BoundChartData,
    EodChartRef,
    read_pinned_chart,
)
from app.market_structure_source import PilotReadUnavailable
from app.settings import settings


class MarketStructureSource(Protocol):
    async def read_scanner(self) -> SectorScannerResponse: ...

    async def read_chart(self, pin: AnalysisPin) -> SectorChartResponse | None: ...


router = APIRouter(prefix="/v1/market-structure")


def _source(request: Request, response: Response) -> MarketStructureSource:
    source = getattr(request.app.state, "market_structure_source", None)
    if source is None:
        raise HTTPException(503, "Market Structure data source unavailable")
    response.headers["Cache-Control"] = "no-store"
    if isinstance(source, ScannerFixtureSource):
        response.headers["X-Omni-Evidence"] = "fixture"
    else:
        _require_actor(request.headers.get("X-Omni-User"))
    return source


@router.get("/scanner", response_model=SectorScannerResponse)
async def scanner(request: Request, response: Response) -> SectorScannerResponse:
    try:
        return await _source(request, response).read_scanner()
    except PilotReadUnavailable as error:
        raise HTTPException(503, "Market Structure readiness unavailable") from error


@router.post("/chart", response_model=SectorChartResponse)
async def chart(
    pin: AnalysisPin, request: Request, response: Response
) -> SectorChartResponse:
    source = _source(request, response)
    try:
        result = await source.read_chart(pin)
    except PilotReadUnavailable as error:
        raise HTTPException(503, "Market Structure readiness unavailable") from error
    if result is None:
        raise HTTPException(404, "Pinned chart unavailable")
    return result


class ScannerFixtureSource:
    """Read the shared synthetic wire fixture through the same proof reader."""

    def __init__(self, path: Path) -> None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        self._scanner = SectorScannerResponse.model_validate(payload["scanner"])
        pins = {row.pin for row in self._scanner.rows if row.pin is not None}
        self._proofs: dict[AnalysisPin, AcceptedChartProof] = {}
        self._eod: dict[EodChartRef, BoundChartData] = {}
        for index, raw_chart in enumerate(payload["charts"]):
            chart = SectorChartResponse.model_validate(raw_chart)
            pin = chart.pin
            if pin not in pins or pin in self._proofs:
                raise ValueError("Fixture Chart requires one distinct Scanner pin")
            ref = EodChartRef(pin.listing_id, pin.eod_data_version, f"fixture-{index}")
            self._proofs[pin] = AcceptedChartProof(pin, ref)
            self._eod[ref] = BoundChartData(ref, chart.price_unit, chart.bars)
        if self._proofs.keys() != pins:
            raise ValueError("Fixture is missing a pinned Chart")

    async def read_scanner(self) -> SectorScannerResponse:
        return self._scanner

    async def read_proof(self, pin: AnalysisPin) -> AcceptedChartProof | None:
        return self._proofs.get(pin)

    async def read_eod(self, ref: EodChartRef) -> BoundChartData | None:
        return self._eod.get(ref)

    async def read_chart(self, pin: AnalysisPin) -> SectorChartResponse | None:
        return await read_pinned_chart(
            pin, read_proof=self.read_proof, read_eod=self.read_eod
        )


def create_fixture_app() -> FastAPI:
    fixture = (
        Path(__file__).resolve().parents[3]
        / "libs/contracts/fixtures/market-structure-scanner-v1.json"
    )
    app = FastAPI(title="Omni Market Structure synthetic fixture")
    app.state.market_structure_source = ScannerFixtureSource(fixture)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.query_cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["X-Omni-Evidence"],
    )
    app.include_router(router)
    return app
