from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi import FastAPI
from py_common.storage.exceptions import ManifestInvalidError

from app.api import router
from app.manager import QueryNotFoundError, QueryNotReadyError
from app.models import QueryState


class CapturingQueryManager:
    def __init__(self) -> None:
        self.actor: str | None = None

    async def submit(self, payload, actor: str):
        self.actor = actor
        return SimpleNamespace(query_id="query-1", state=QueryState.QUEUED)


@pytest.fixture
def app_and_manager() -> tuple[FastAPI, CapturingQueryManager]:
    app = FastAPI()
    manager = CapturingQueryManager()
    app.state.query_manager = manager
    app.include_router(router)
    return app, manager


@pytest.mark.asyncio
async def test_submit_query_rejects_anonymous_operator(
    app_and_manager: tuple[FastAPI, CapturingQueryManager],
) -> None:
    app, manager = app_and_manager
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/queries",
            json={"sql": "SELECT * FROM eod", "datasets": [{"dataset": "eod"}]},
        )

    assert response.status_code == 401
    assert response.json() == {"detail": "Authenticated operator identity is required"}
    assert manager.actor is None


@pytest.mark.asyncio
async def test_submit_query_propagates_authenticated_operator(
    app_and_manager: tuple[FastAPI, CapturingQueryManager],
) -> None:
    app, manager = app_and_manager
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/queries",
            headers={"X-Omni-User": "  sod  "},
            json={"sql": "SELECT * FROM eod", "datasets": [{"dataset": "eod"}]},
        )

    assert response.status_code == 202
    assert response.json() == {"queryId": "query-1", "state": "QUEUED"}
    assert manager.actor == "sod"


@pytest.mark.parametrize(
    ("exception", "status_code", "detail"),
    [
        (QueryNotFoundError("missing"), 404, "Query not found"),
        (QueryNotReadyError("QUEUED"), 409, "Query result is QUEUED"),
    ],
)
async def test_result_reports_missing_or_pending_query(exception, status_code, detail):
    app = FastAPI()
    app.state.query_manager = Mock(result=Mock(side_effect=exception))
    app.include_router(router)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/v1/queries/query-1/result")

    assert response.status_code == status_code
    assert response.json() == {"detail": detail}


@pytest.mark.parametrize("result_format", ["json", "arrow"])
async def test_query_result_preserves_rows_or_arrow_content(result_format):
    app = FastAPI()
    payload = SimpleNamespace(
        arrow=b"arrow bytes",
        columns=[],
        rows=[{"close": 15}],
        row_count=1,
        truncated=False,
    )
    record = SimpleNamespace(data_versions={})
    app.state.query_manager = Mock(result=Mock(return_value=(record, payload)))
    app.include_router(router)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/v1/queries/query-1/result", params={"format": result_format}
        )

    assert response.status_code == 200
    if result_format == "arrow":
        assert response.headers["content-type"] == "application/vnd.apache.arrow.stream"
        assert response.headers["x-omni-query-id"] == "query-1"
        assert response.content == payload.arrow
    else:
        assert response.json()["rows"] == payload.rows
        assert response.json()["rowCount"] == 1


@pytest.mark.parametrize(
    "path",
    [
        "/v1/datasets/eod/partitions?offset=-1",
        "/v1/datasets/eod/partition-options/code?limit=501",
    ],
)
async def test_catalog_http_rejects_out_of_range_bounds(path):
    app = FastAPI()
    app.include_router(router)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(path)

    assert response.status_code == 400


async def test_catalog_http_only_forwards_partition_filters():
    app = FastAPI()
    options = AsyncMock(return_value=["hpg"])
    app.state.catalog_service = SimpleNamespace(list_partition_options=options)
    app.include_router(router)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/v1/datasets/eod/partition-options/code",
            params={"limit": 10, "filter.exchange": "hose"},
        )

    assert response.status_code == 200
    assert response.json() == ["hpg"]
    options.assert_awaited_once_with("eod", "code", {"exchange": "hose"}, limit=10)


@pytest.mark.parametrize(
    ("path", "method", "expected"),
    [
        ("/v1/datasets/eod/partitions", "list_partitions", 503),
        ("/v1/datasets/eod/partition-options/code", "list_partition_options", 503),
        ("/v1/datasets", "list_datasets", 200),
    ],
)
async def test_catalog_http_reports_readiness_unavailable(path, method, expected):
    app = FastAPI()
    unavailable = AsyncMock(side_effect=ManifestInvalidError("readiness unavailable"))
    app.state.catalog_service = SimpleNamespace(**{method: unavailable})
    app.include_router(router)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(path)

    assert response.status_code == expected
    assert response.json() == (
        [] if expected == 200 else {"detail": "readiness unavailable"}
    )
