"""Consume one real Kafka command with a synthetic VSDC HTTP transport."""

import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import httpx
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from app.handlers.vsdc_listings import consume_listing_requests


def vsdc_response(request):
    if request.method == "GET":
        return httpx.Response(200, text='<meta name="__VPToken" content="fixture">')
    assert request.headers["__VPToken"] == "fixture"
    assert json.loads(request.content)["CurrentPage"] == 1
    if request.url.path == "/isustocks/search":
        table = "tbListSymbol"
        row = (
            "1",
            "SYNC",
            "VN00000SYNC1",
            "Fixture listing",
            "Cổ phiếu",
            "HOSE",
            "Hà Nội",
            "Hiệu lực",
        )
    else:
        assert request.url.path == "/mack-chuyensan/search"
        table = "tblListMaCKChuyenSan"
        row = (
            "1",
            "SYNC",
            "VN00000SYNC1",
            "Fixture listing",
            "HNX",
            "HOSE",
            "25/11/2026",
            "Fixture transfer",
        )
    cells = "".join(f"<td>{value}</td>" for value in row)
    return httpx.Response(
        200,
        text=f'<table id="{table}"><tr>{cells}</tr></table>'
        "<div id='d_total_rec'>Hiển thị: 1 - 1 / 1 bản ghi</div>",
    )


class OneCommand:
    def __init__(self, consumer):
        self.consumer = consumer
        self.commit = consumer.commit

    async def __aiter__(self):
        yield await self.consumer.getone()


async def main():
    bootstrap = sys.argv[1]
    consumer = AIOKafkaConsumer(
        "topic-sync-listings",
        bootstrap_servers=bootstrap,
        group_id="test-listing-sync",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
    )
    producer = AIOKafkaProducer(bootstrap_servers=bootstrap)
    client = httpx.AsyncClient(
        base_url="https://vsdc.vn", transport=httpx.MockTransport(vsdc_response)
    )
    await consumer.start()
    try:
        await producer.start()
        with patch("app.handlers.vsdc_listings.httpx.AsyncClient", return_value=client):
            await asyncio.wait_for(
                consume_listing_requests(
                    OneCommand(consumer), producer, "topic-import-listings"
                ),
                25,
            )
    finally:
        await producer.stop()
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
