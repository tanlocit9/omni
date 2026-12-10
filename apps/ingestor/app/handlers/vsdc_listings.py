"""Read and normalize the public VSDC listing search tables."""

import asyncio
import json
import logging
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from unicodedata import normalize
from urllib.parse import urljoin
from uuid import UUID
from zoneinfo import ZoneInfo

import httpx
from aiokafka import TopicPartition
from aiokafka.errors import KafkaError
from pydantic import ValidationError

from app.messaging.reviewed_listings import (
    MAX_EVENTS,
    PARTITION_KEY,
    ListingObservation,
    encode_listing_batch,
)

logger = logging.getLogger(__name__)
BASE_URL = "https://vsdc.vn"
DIRECTORY = ("/vi/is", "/isustocks/search", "tbListSymbol", "||1|1,2,3|1|VI|||||")
TRANSFERS = (
    "/vi/tra-cuu-thong-ke/TK_MACK_CHUYENSAN?tab=4",
    "/mack-chuyensan/search",
    "tblListMaCKChuyenSan",
    "|VI",
)
VENUES = {"HOSE", "HNX", "UPCOM"}
PAGE_SIZE = 10
MAX_PAGES = 225


class VsdcTable(HTMLParser):
    """Read a specific table and keep its source links."""

    def __init__(self, table_id: str):
        super().__init__()
        self.table_id = table_id
        self.token: str | None = None
        self.rows: list[list[tuple[str, str]]] = []
        self._table = False
        self._row: list[tuple[str, str]] | None = None
        self._cell: list[str] | None = None
        self._link = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("name") == "__VPToken":
            self.token = attrs.get("content")
        if tag == "table" and attrs.get("id") == self.table_id:
            self._table = True
        if not self._table:
            return
        if tag == "tr":
            self._row = []
        elif tag == "td" and self._row is not None:
            self._cell = []
            self._link = ""
        elif tag == "a" and self._cell is not None:
            self._link = attrs.get("href") or ""

    def handle_endtag(self, tag):
        if tag == "td" and self._cell is not None and self._row is not None:
            self._row.append((" ".join("".join(self._cell).split()), self._link))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
        elif tag == "table":
            self._table = False

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


async def read_rows(client: httpx.AsyncClient, source: tuple[str, str, str, str]):
    home, search, table_id, search_key = source
    landing = await client.get(home)
    landing.raise_for_status()
    parser = VsdcTable(table_id)
    parser.feed(landing.text)
    if not parser.token:
        raise ValueError("VSDC listing form has no page token")

    total = None
    for page in range(1, MAX_PAGES + 1):
        response = await client.post(
            search,
            headers={
                "__VPToken": parser.token,
                "Referer": str(landing.url),
                "X-Requested-With": "XMLHttpRequest",
            },
            json={
                "SearchKey": search_key,
                "CurrentPage": page,
                "RecordOnPage": PAGE_SIZE,
                "OrderBy": "",
                "OrderType": "",
            },
        )
        response.raise_for_status()
        fragment = VsdcTable(table_id)
        fragment.feed(response.text)
        result = re.search(
            r"d_total_rec[^>]*>[^/]+/\s*([\d,.]+)\s+bản ghi", response.text
        )
        if result is None:
            raise ValueError("VSDC listing pagination format changed")
        count = int(re.sub(r"\D", "", result[1]))
        if total is None:
            total = count
        if total != count or count > MAX_PAGES * PAGE_SIZE:
            raise ValueError("VSDC listing result changed or exceeded the page limit")
        first = (page - 1) * PAGE_SIZE + 1
        last = min(first + PAGE_SIZE - 1, count)
        if [row[0][0] for row in fragment.rows] != [
            str(i) for i in range(first, last + 1)
        ]:
            raise ValueError("VSDC returned an incomplete or repeated listing page")
        if any(len(row) != 8 for row in fragment.rows):
            raise ValueError("VSDC listing table columns changed")
        yield fragment.rows
        if last >= count:
            return
        await asyncio.sleep(0.2)


async def fetch_listings(client: httpx.AsyncClient) -> list[dict]:
    retrieved = datetime.now(UTC)
    observed_on = retrieved.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
    observations = []
    for source in (DIRECTORY, TRANSFERS):
        async for rows in read_rows(client, source):
            for row in rows:
                fields = [item[0] for item in row[1:]]
                code, isin, _name, first, second, third, last = fields
                code, isin = code.upper(), isin.upper()
                if not re.fullmatch(r"[A-Z0-9_]{1,32}", code) or not re.fullmatch(
                    r"[A-Z]{2}[A-Z0-9]{9}[0-9]", isin
                ):
                    logger.warning("Skipping VSDC row without a valid ticker and ISIN")
                    continue
                link = row[1][1] if source == DIRECTORY else row[-1][1]
                details = {
                    "isin": isin,
                    "code": code,
                    "sourceUrl": urljoin(
                        BASE_URL,
                        link
                        if link.startswith("/") and not link.startswith("//")
                        else source[0],
                    ),
                    "retrievedAt": retrieved.isoformat(),
                    "rawPayload": json.dumps(fields, ensure_ascii=False),
                }
                if source == DIRECTORY and second.upper() in VENUES:
                    observations.append(
                        {
                            **details,
                            "kind": "DIRECTORY",
                            "exchange": second.upper(),
                            "status": "ACTIVE"
                            if normalize("NFC", last) == "Hiệu lực"
                            else "UNKNOWN",
                            "observedOn": observed_on,
                        }
                    )
                elif (
                    source == TRANSFERS
                    and {first.upper(), second.upper()} <= VENUES
                    and first.upper() != second.upper()
                ):
                    observations.append(
                        {
                            **details,
                            "kind": "TRANSFER",
                            "fromExchange": first.upper(),
                            "toExchange": second.upper(),
                            "effectiveOn": third,
                            "noticeId": link.rsplit("/", 1)[-1] or None,
                        }
                    )
    return observations


async def sync_listings(request_id: UUID, producer, result_topic: str) -> None:
    async with asyncio.timeout(240):
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=15) as client:
            observations = await fetch_listings(client)
    valid = []
    for row in observations:
        try:
            normalized = ListingObservation.model_validate(row)
        except ValidationError as invalid:
            logger.warning(
                "Listing sync %s skipped %s %s from %s: %s",
                request_id,
                row["code"],
                row["isin"],
                row["sourceUrl"],
                [error["loc"] for error in invalid.errors()],
            )
            continue
        valid.append(normalized.model_dump(mode="json", exclude_none=True))
    batches = [
        encode_listing_batch(valid[i : i + MAX_EVENTS], request_id)[1]
        for i in range(0, len(valid), MAX_EVENTS)
    ]
    for payload in batches:
        await producer.send_and_wait(result_topic, payload, key=PARTITION_KEY)
    completion = json.dumps(
        {
            "schemaVersion": 3,
            "syncRequestId": str(request_id),
            "rejectedCount": len(observations) - len(valid),
            "publishedCount": len(valid),
        }
    ).encode("utf-8")
    await producer.send_and_wait(result_topic, completion, key=PARTITION_KEY)
    logger.info(
        "VSDC listing sync %s published %s observations", request_id, len(valid)
    )


async def consume_listing_requests(consumer, producer, result_topic: str) -> None:
    async for record in consumer:
        partition = TopicPartition(record.topic, record.partition)
        try:
            body = json.loads(record.value)
            if not isinstance(body, dict) or body.get("schemaVersion") != 1:
                raise ValueError("Invalid listing sync command")
            request_id = UUID(body["requestId"])
        except KeyError, ValueError, TypeError, AttributeError:
            logger.warning(
                "Skipping malformed listing sync command at %s:%s",
                record.partition,
                record.offset,
            )
            request_id = None
        try:
            if request_id is not None:
                async with asyncio.timeout(270):
                    await sync_listings(request_id, producer, result_topic)
            await consumer.commit({partition: record.offset + 1})
        except (KafkaError, httpx.HTTPError, TimeoutError, ValueError):
            logger.exception(
                "Listing sync %s failed at %s:%s. Keeping the offset for retry",
                request_id,
                partition,
                record.offset,
            )
            await asyncio.sleep(20)
            if partition in consumer.assignment():
                consumer.seek(partition, record.offset)
