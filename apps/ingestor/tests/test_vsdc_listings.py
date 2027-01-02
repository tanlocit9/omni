import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import httpx
import pytest
from aiokafka import TopicPartition

from app.handlers import vsdc_listings


@pytest.mark.asyncio
async def test_read_rows_uses_next_page(monkeypatch):
    monkeypatch.setattr(vsdc_listings.asyncio, "sleep", AsyncMock())
    pages = []

    def respond(request):
        if request.method == "GET":
            return httpx.Response(200, text='<meta name="__VPToken" content="test">')
        assert request.headers["__VPToken"] == "test"
        page = json.loads(request.content)["CurrentPage"]
        pages.append(page)
        numbers = range(1, 11) if page == 1 else [11]
        rows = "".join(f"<tr><td>{n}</td>{'<td></td>' * 7}</tr>" for n in numbers)
        return httpx.Response(
            200,
            text=f'<table id="tbListSymbol">{rows}</table>'
            '<div id="d_total_rec">Hiển thị: 1 - 10 / 11 bản ghi</div>',
        )

    async with httpx.AsyncClient(
        base_url=vsdc_listings.BASE_URL, transport=httpx.MockTransport(respond)
    ) as client:
        rows = [
            row[0][0]
            async for batch in vsdc_listings.read_rows(client, vsdc_listings.DIRECTORY)
            for row in batch
        ]
    assert pages == [1, 2]
    assert rows == [str(n) for n in range(1, 12)]


@pytest.mark.asyncio
async def test_failed_sync_retries_same_offset_before_committing(monkeypatch):
    monkeypatch.setattr(vsdc_listings.asyncio, "sleep", AsyncMock())
    request_id = uuid4()
    partition = TopicPartition("topic-sync-listings", 0)
    record = SimpleNamespace(
        topic=partition.topic,
        partition=partition.partition,
        offset=7,
        value=json.dumps({"schemaVersion": 1, "requestId": str(request_id)}).encode(),
    )
    sync = AsyncMock(side_effect=[httpx.ReadTimeout("VSDC timed out"), None])
    monkeypatch.setattr(vsdc_listings, "sync_listings", sync)

    class Consumer:
        assignment = Mock(return_value={partition})
        seek = Mock()
        commit = AsyncMock()

        async def __aiter__(self):
            yield record
            self.commit.assert_not_awaited()
            self.seek.assert_called_once_with(partition, 7)
            yield record

    consumer = Consumer()
    await vsdc_listings.consume_listing_requests(consumer, object(), "result")

    assert sync.await_count == 2
    consumer.commit.assert_awaited_once_with({partition: 8})


@pytest.mark.asyncio
async def test_sync_keeps_transfer_evidence_separate_from_current_status(monkeypatch):
    isin = "VN00000SYNC1"

    async def read_rows(_client, source):
        if source == vsdc_listings.DIRECTORY:
            values = ["SYNC", isin, "Fixture", "Equity", "HOSE", "Ha Noi", "Hiệu lực"]
        else:
            values = ["SYNC", isin, "Fixture", "HNX", "HOSE", "25/11/2026", "Transfer"]
        valid = [("1", ""), *((value, "") for value in values)]
        valid[-1] = (values[-1], "/vi/ad1/123")
        invalid = [*valid[:2], ("BAD-ISIN", ""), *valid[3:]]
        yield [valid, invalid]
        if source == vsdc_listings.TRANSFERS:
            bad_date = valid.copy()
            bad_date[6] = ("", "")
            yield [bad_date]

    monkeypatch.setattr(vsdc_listings, "read_rows", read_rows)
    request_id = uuid4()
    producer = SimpleNamespace(send_and_wait=AsyncMock())
    await vsdc_listings.sync_listings(request_id, producer, "result")

    assert producer.send_and_wait.await_count == 2
    batch_call, completion_call = producer.send_and_wait.await_args_list
    topic, payload = batch_call.args
    assert topic == "result"
    batch = json.loads(payload)
    assert batch["syncRequestId"] == str(request_id)
    current, transfer = batch["observations"]
    assert (current["exchange"], current["status"]) == ("HOSE", "ACTIVE")
    assert (transfer["fromExchange"], transfer["toExchange"]) == ("HNX", "HOSE")
    assert (transfer["effectiveOn"], transfer["noticeId"]) == ("2026-11-25", "123")
    assert transfer["sourceUrl"] == "https://vsdc.vn/vi/ad1/123"
    assert "firstSessionOn" not in transfer
    assert "lastSessionOn" not in transfer
    assert transfer["noTradeDates"] == []
    assert json.loads(transfer["rawPayload"])[2] == "Fixture"
    assert completion_call.args[0] == topic
    assert completion_call.kwargs["key"] == batch_call.kwargs["key"]
    assert json.loads(completion_call.args[1]) == {
        "schemaVersion": 3,
        "syncRequestId": str(request_id),
        "publishedCount": 2,
        "rejectedCount": 1,
    }


@pytest.mark.asyncio
async def test_repeated_page_fails_the_source_scan(monkeypatch):
    monkeypatch.setattr(vsdc_listings.asyncio, "sleep", AsyncMock())

    def respond(request):
        if request.method == "GET":
            return httpx.Response(200, text='<meta name="__VPToken" content="test">')
        rows = "".join(f"<tr><td>{n}</td>{'<td></td>' * 7}</tr>" for n in range(1, 11))
        return httpx.Response(
            200,
            text=f'<table id="tbListSymbol">{rows}</table>'
            '<div id="d_total_rec">Hiển thị: 1 - 10 / 11 bản ghi</div>',
        )

    async with httpx.AsyncClient(
        base_url=vsdc_listings.BASE_URL, transport=httpx.MockTransport(respond)
    ) as client:
        with pytest.raises(ValueError, match="incomplete or repeated"):
            async for _ in vsdc_listings.read_rows(client, vsdc_listings.DIRECTORY):
                pass


@pytest.mark.asyncio
@pytest.mark.parametrize("source", [vsdc_listings.DIRECTORY, vsdc_listings.TRANSFERS])
async def test_repeated_page_is_not_emitted(monkeypatch, source):
    monkeypatch.setattr(vsdc_listings.asyncio, "sleep", AsyncMock())

    def respond(request):
        if request.method == "GET":
            return httpx.Response(200, text='<meta name="__VPToken" content="fixture">')
        rows = "".join(f"<tr><td>{n}</td>{'<td></td>' * 7}</tr>" for n in range(1, 11))
        return httpx.Response(
            200,
            text=f'<table id="{source[2]}">{rows}</table>'
            '<div id="d_total_rec">Hiển thị: 1 - 10 / 20 bản ghi</div>',
        )

    async with httpx.AsyncClient(
        base_url=vsdc_listings.BASE_URL, transport=httpx.MockTransport(respond)
    ) as client:
        pages = vsdc_listings.read_rows(client, source)
        assert len(await anext(pages)) == 10
        with pytest.raises(ValueError, match="incomplete or repeated"):
            await anext(pages)
