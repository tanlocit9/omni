from contextlib import asynccontextmanager
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pandas as pd
import pytest
from py_common.messaging.atomic_work import atomic_work_id
from py_common.messaging.output_registration import REGISTRATION_TOPIC
from py_common.messaging.worker_completion import (
    COMPLETION_PROTOCOL,
    WorkerCompletionEvent,
)

from app.handlers import stock_prices
from app.stocks.clients.vnd_client import VNDirectClient


@asynccontextmanager
async def client_with_transport(handler):
    client = VNDirectClient()
    await client.close()
    client.client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        yield client
    finally:
        await client.close()


@pytest.mark.anyio
@pytest.mark.parametrize("pages", [1, 3])
async def test_stock_history_collects_and_normalizes_every_provider_page(pages):
    requested = []

    def handle(request):
        assert request.url.path == "/v4/stock_prices"
        assert request.url.params["q"] == "code:HPG"
        assert request.url.params["size"] == "2"
        assert request.url.params["sort"] == "date"
        page = int(request.url.params["page"])
        requested.append(page)
        return httpx.Response(
            200, json={"totalPages": pages, "data": [{"adClose": page}]}
        )

    async with client_with_transport(handle) as client:
        rows = await client.fetch_all_stock("HPG", size=2)
    assert rows == [{"ad_close": page} for page in range(1, pages + 1)]
    assert sorted(requested) == list(range(1, pages + 1))


@pytest.mark.anyio
@pytest.mark.parametrize("status_code", [429, 503])
async def test_stock_history_propagates_later_page_http_failure(status_code):
    requested = []

    def handle(request):
        page = request.url.params["page"]
        requested.append(page)
        if page == "1":
            return httpx.Response(200, json={"totalPages": 2, "data": [{"close": 10}]})
        headers = {"Retry-After": "30"} if status_code == 429 else {}
        return httpx.Response(status_code, headers=headers, text="fixture failure")

    async with client_with_transport(handle) as client:
        with pytest.raises(httpx.HTTPStatusError) as failure:
            await client.fetch_all_stock("HPG")
    assert failure.value.response.status_code == status_code
    assert failure.value.response.headers.get("Retry-After") == (
        "30" if status_code == 429 else None
    )
    assert requested == ["1", "2"]


@pytest.mark.anyio
@pytest.mark.parametrize("has_accepted_base", [False, True])
async def test_atomic_eod_429_reports_failure_without_publishing_output(
    monkeypatch, has_accepted_base
):
    business_date = date(2025, 1, 2)
    parameters = {"source": "VND"}
    payload = {
        "jobDefinitionId": str(uuid4()),
        "executionId": str(uuid4()),
        "jobType": "SYNC_STOCK_PRICE",
        "source": "VND",
        "workType": "SYMBOL",
        "workKey": "HOSE-HPG",
        "symbolKey": "HOSE-HPG",
        "businessDate": business_date.isoformat(),
        "parameters": parameters,
        "atomicWorkId": atomic_work_id(
            "SYNC_STOCK_PRICE", "SYMBOL", "HOSE-HPG", business_date, parameters
        ),
        "metadata": {
            "outputCompletion": {
                "storagePolicy": "VERSIONED",
                "protocol": COMPLETION_PROTOCOL,
                "atomicAttemptId": str(uuid4()),
                "eventId": str(uuid4()),
            },
            "backfillPolicy": {"dataPolicy": "REFRESH"},
        },
    }
    storage = AsyncMock()
    storage.read_work_base_dataframe.return_value = (
        pd.DataFrame({"date": [business_date], "close": [10]})
        if has_accepted_base
        else None
    )
    publisher = SimpleNamespace(publish=AsyncMock(), producer=AsyncMock())
    requests = []

    def handle(request):
        requests.append(request)
        assert request.url.path == "/v4/stock_prices"
        return httpx.Response(429, headers={"Retry-After": "30"})

    monkeypatch.setattr(
        stock_prices,
        "settings",
        SimpleNamespace(get_eod_path=lambda *_: "eod/hose/hpg.parquet"),
    )
    async with client_with_transport(handle) as client:
        monkeypatch.setattr(stock_prices, "get_or_create_client", lambda *_: client)
        status = await stock_prices.process_stock_price_message(
            payload, publisher, client, storage
        )

    assert len(requests) == 1
    assert status.status == "ERROR"
    assert status.execution_id == payload["executionId"]
    assert status.meta_json["atomicWorkId"] == payload["atomicWorkId"]
    assert "429" in status.error_message
    assert status.new_offset is None
    storage.read_work_base_dataframe.assert_awaited_once()
    storage.write_dataframe.assert_not_awaited()
    publisher.publish.assert_not_awaited()
    publisher.producer.send_and_wait.assert_awaited_once()
    published = publisher.producer.send_and_wait.await_args
    topic, body = published.args
    assert topic == REGISTRATION_TOPIC
    event = WorkerCompletionEvent.model_validate_json(body)
    assert event.status.status == "ERROR"
    assert event.status.execution_id == payload["executionId"]
    assert event.status.error_message == status.error_message
    assert event.status.new_offset is None
    assert (
        str(event.atomic_attempt_id)
        == payload["metadata"]["outputCompletion"]["atomicAttemptId"]
    )
    assert event.registration is None
    assert published.kwargs["key"] == str(event.atomic_attempt_id).encode("ascii")


@pytest.mark.anyio
@pytest.mark.parametrize(
    "payload,expected", [({}, []), ({"data": [{"adClose": 10}]}, [{"ad_close": 10}])]
)
async def test_recent_stock_uses_requested_limit_and_normalizes_rows(payload, expected):
    def handle(request):
        assert request.url.params["page"] == "1"
        assert request.url.params["size"] == "17"
        return httpx.Response(200, json=payload)

    async with client_with_transport(handle) as client:
        assert await client.fetch_recent_stock("HPG", size=17) == expected


@pytest.mark.anyio
@pytest.mark.parametrize("exchange", [None, "HOSE"])
async def test_symbol_page_preserves_filters_without_adding_an_absent_exchange(
    exchange,
):
    def handle(request):
        assert request.url.path == "/v4/stocks"
        expected = "type:STOCK~status:LISTED"
        if exchange:
            expected += "~floor:HOSE"
        assert request.url.params["q"] == expected
        assert request.url.params["page"] == "3"
        return httpx.Response(200, json={"data": [{"code": "HPG"}]})

    async with client_with_transport(handle) as client:
        assert await client.fetch_symbols_page(exchange, page=3) == {
            "data": [{"code": "HPG"}]
        }
