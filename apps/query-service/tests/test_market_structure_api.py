from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.market_structure_api import ScannerFixtureSource, create_fixture_app
from main import create_app

SCANNER = "/v1/market-structure/scanner"
CHART = "/v1/market-structure/chart"


@pytest.mark.asyncio
async def test_fixture_scanner_links_to_the_exact_stale_and_valid_empty_charts():
    app = create_fixture_app()
    async with AsyncClient(
        transport=ASGITransport(app), base_url="http://test"
    ) as client:
        scanner = await client.get(SCANNER)
        assert scanner.status_code == 200
        assert scanner.headers["X-Omni-Evidence"] == "fixture"
        assert scanner.headers["Cache-Control"] == "no-store"
        rows = scanner.json()["rows"]
        assert len(rows) == 20
        expected = {row["state"]: row for row in rows if row["pin"] is not None}
        for state in ("VALID_EMPTY", "STALE", "READY"):
            selected = expected[state]
            chart = await client.post(CHART, json=selected["pin"])
            assert chart.status_code == 200
            assert chart.json()["pin"] == selected["pin"]
            assert chart.json()["bars"][-1]["date"] == selected["pin"]["businessDate"]
        assert expected["VALID_EMPTY"]["observation"] is None


@pytest.mark.asyncio
async def test_fixture_chart_will_not_substitute_another_identity_or_version():
    async with AsyncClient(
        transport=ASGITransport(create_fixture_app()), base_url="http://test"
    ) as client:
        scanner = (await client.get(SCANNER)).json()
        first, second = (row["pin"] for row in scanner["rows"][:2])
        for field in ("analysisDataVersion", "eodDataVersion", "listingId"):
            unproven = {**first, field: second[field]}
            assert (await client.post(CHART, json=unproven)).status_code == 404
        assert (
            await client.post(CHART, json={"businessDate": "2031-01-07"})
        ).status_code == 422


@pytest.mark.asyncio
async def test_normal_query_router_fails_closed_without_a_market_structure_source():
    async with AsyncClient(
        transport=ASGITransport(create_app()), base_url="http://test"
    ) as client:
        assert (await client.get(SCANNER)).status_code == 503


@pytest.mark.parametrize("fault", ["missing", "duplicate"])
def test_fixture_rejects_unpaired_or_duplicate_charts(tmp_path, fault):
    import json

    source = (
        Path(__file__).resolve().parents[3]
        / "libs/contracts/fixtures/market-structure-scanner-v1.json"
    )
    payload = json.loads(source.read_text(encoding="utf-8"))
    chart = payload["charts"].pop()
    if fault == "duplicate":
        payload["charts"] += [chart, chart]
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Fixture"):
        ScannerFixtureSource(path)
