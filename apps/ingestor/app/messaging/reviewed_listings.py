"""Publish a reviewed VSDC batch with its original source payloads."""

import argparse
import asyncio
import json
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from py_common.kafka import KafkaClientFactory
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

MAX_BYTES = 256 * 1024
MAX_EVENTS = 10
PARTITION_KEY = b"reviewed-listing-timeline"


class ListingObservation(BaseModel):
    """Reviewed source observation, with optional confirmed exchange sessions."""

    model_config = ConfigDict(extra="forbid")

    kind: str
    isin: str
    code: str
    exchange: str | None = None
    fromExchange: str | None = None
    toExchange: str | None = None
    status: str | None = None
    observedOn: str | None = None
    effectiveOn: str | None = None
    lastSessionOn: str | None = None
    firstSessionOn: str | None = None
    noTradeDates: list[str] = Field(default_factory=list)
    sourceUrl: str
    noticeId: str | None = None
    retrievedAt: AwareDatetime
    rawPayload: str

    @field_validator(
        "kind",
        "isin",
        "code",
        "exchange",
        "fromExchange",
        "toExchange",
        "status",
        mode="before",
    )
    @classmethod
    def normalize_identifiers(cls, value):
        if not isinstance(value, str):
            return value
        return value.strip().upper()

    @field_validator("exchange", "fromExchange", "toExchange")
    @classmethod
    def normalize_exchange(cls, value):
        return "HOSE" if value == "HSX" else value

    @field_validator("status")
    @classmethod
    def normalize_status(cls, value):
        return {
            "ĐANG GIAO DỊCH": "ACTIVE",
            "ĐANG NIÊM YẾT": "ACTIVE",
            "HỦY NIÊM YẾT": "INACTIVE",
        }.get(value, value)

    @field_validator("retrievedAt")
    @classmethod
    def normalize_retrieval_time(cls, value):
        return value.astimezone(UTC)

    @field_validator("observedOn", "effectiveOn", "lastSessionOn", "firstSessionOn")
    @classmethod
    def normalize_dates(cls, value):
        return None if value is None else _date(value)

    @field_validator("noTradeDates")
    @classmethod
    def normalize_no_trade_dates(cls, values):
        return sorted({_date(value) for value in values})


def _date(value: str) -> str:
    value = value.strip()
    if "/" in value:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    return date.fromisoformat(value).isoformat()


def encode_listing_batch(
    observations: object, sync_request_id: UUID | None = None
) -> tuple[UUID, bytes]:
    if not isinstance(observations, list) or not 1 <= len(observations) <= MAX_EVENTS:
        raise ValueError("Provide 1–10 reviewed listing observations")
    rows = [
        ListingObservation.model_validate(row).model_dump(
            mode="json", exclude_none=True
        )
        for row in observations
    ]
    identity = json.dumps(
        rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    batch_id = uuid5(NAMESPACE_URL, f"omni:reviewed-listings:{identity}")
    batch = {"schemaVersion": 2, "batchId": str(batch_id), "observations": rows}
    if sync_request_id is not None:
        batch["syncRequestId"] = str(sync_request_id)
    body = json.dumps(batch, ensure_ascii=False).encode("utf-8")
    if len(body) > MAX_BYTES:
        raise ValueError("Normalized listing batch exceeds 256 KiB")
    return batch_id, body


def load_batch(path: Path) -> tuple[UUID, bytes]:
    with path.open("rb") as source:
        payload = source.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("Reviewed listing batch exceeds 256 KiB")
    batch = json.loads(payload.decode("utf-8"))
    if isinstance(batch, dict) and set(batch) == {"observations"}:
        return encode_listing_batch(batch["observations"])
    if not isinstance(batch, dict) or set(batch) != {
        "schemaVersion",
        "batchId",
        "events",
    }:
        raise ValueError("Invalid reviewed listing batch envelope")
    if type(batch["schemaVersion"]) is not int or batch["schemaVersion"] != 1:
        raise ValueError("Unsupported reviewed listing batch schemaVersion")
    events = batch["events"]
    if not isinstance(events, list) or not 1 <= len(events) <= MAX_EVENTS:
        raise ValueError("Reviewed listing batch must contain 1–10 events")
    if not isinstance(batch["batchId"], str):
        raise ValueError("Reviewed listing batch requires a batchId UUID")
    return UUID(batch["batchId"]), payload


async def publish_batch(payload: bytes) -> None:
    from app.settings import settings

    producer = KafkaClientFactory.create_producer(settings.kafka)
    try:
        await producer.start()
        await producer.send_and_wait(
            settings.topics.topic_import_listings, payload, key=PARTITION_KEY
        )
    finally:
        await producer.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    batch_id, payload = load_batch(args.batch)
    if args.publish:
        asyncio.run(publish_batch(payload))
        print(f"Kafka acknowledged reviewed listing batch {batch_id}")
    else:
        print(f"Reviewed listing envelope {batch_id} is valid ({len(payload)} bytes)")


if __name__ == "__main__":
    main()
