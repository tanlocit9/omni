import json
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import UUID

import pytest

from app.messaging.reviewed_listings import MAX_BYTES, load_batch, main, publish_batch

FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "libs/contracts/fixtures/reviewed-listing-batch-v1.json"
)


def test_normalizes_source_fields_without_supplying_platform_ids():
    fixture = FIXTURE.with_name("reviewed-listing-source.json")
    batch_id, payload = load_batch(fixture)
    data = json.loads(payload)
    assert data["schemaVersion"] == 2
    assert data["batchId"] == str(batch_id)
    transfer, notice, current = data["observations"]
    assert (transfer["isin"], transfer["code"], transfer["toExchange"]) == (
        "VN000000KFX1",
        "KFX",
        "HOSE",
    )
    assert transfer["effectiveOn"] == "2026-11-25"
    assert transfer["retrievedAt"] == "2026-12-07T03:00:00Z"
    assert transfer["rawPayload"] == "Synthetic VSDC transfer evidence"
    assert "securityId" not in transfer
    assert notice["noTradeDates"] == ["2026-11-25"]
    assert current["status"] == "ACTIVE"
    assert load_batch(fixture) == (batch_id, payload)


@pytest.mark.asyncio
async def test_reviewed_batch_sends_original_bytes_and_releases_producer():
    batch_id, payload = load_batch(FIXTURE)
    assert batch_id == UUID("ba720000-0000-4000-8000-000000000001")
    assert payload == FIXTURE.read_bytes()
    producer = AsyncMock()
    with patch(
        "app.messaging.reviewed_listings.KafkaClientFactory.create_producer",
        return_value=producer,
    ):
        await publish_batch(payload)
    producer.send_and_wait.assert_awaited_once_with(
        "topic-import-listings", payload, key=b"reviewed-listing-timeline"
    )
    producer.stop.assert_awaited_once()


@pytest.mark.parametrize("publish", [False, True])
def test_cli_only_publishes_with_explicit_flag(publish, capsys):
    args = ["reviewed_listings", str(FIXTURE)]
    if publish:
        args.append("--publish")
    with (
        patch("sys.argv", args),
        patch(
            "app.messaging.reviewed_listings.publish_batch", new_callable=AsyncMock
        ) as send,
    ):
        main()
    if publish:
        send.assert_awaited_once_with(FIXTURE.read_bytes())
        assert "Kafka acknowledged" in capsys.readouterr().out
    else:
        send.assert_not_awaited()
        assert "envelope" in capsys.readouterr().out


@pytest.mark.parametrize(
    "case",
    ["oversized", "wrong_version", "empty", "non_object", "missing_id", "numeric_id"],
)
def test_batch_validation_rejects_bad_envelopes(tmp_path, case):
    batch = tmp_path / "batch.json"
    payload = FIXTURE.read_bytes()
    if case == "oversized":
        payload = b" " * (MAX_BYTES + 1)
    elif case == "wrong_version":
        payload = payload.replace(b'"schemaVersion": 1', b'"schemaVersion": true')
    elif case == "non_object":
        payload = b"[]"
    elif case == "missing_id":
        payload = payload.replace(b'"batchId"', b'"unknownId"')
    elif case == "numeric_id":
        payload = payload.replace(b'"ba720000-0000-4000-8000-000000000001"', b"123")
    else:
        payload = (
            b'{"schemaVersion":1,"batchId":"ba720000-0000-4000-8000-000000000001",'
            b'"events":[]}'
        )
    batch.write_bytes(payload)
    with pytest.raises(ValueError):
        load_batch(batch)
