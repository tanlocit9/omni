from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pandas as pd
import pytest
from py_common.messaging.atomic_work import atomic_work_id
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.manifest import (
    calculate_schema_hash,
    extract_schema_from_dataframe,
)
from py_common.storage.output_readiness import PostgresMetadataReader
from py_common.storage.parquet import ParquetCodec, ParquetStorage
from py_common.storage.ports import VersionedStorage
from py_common.storage.providers import StorageProvider
from py_common.storage.work_rows import scope_for_work, work_version

from app.market_structure.publication_eod import AdmittedEodWindow, read_publication_eod

PARTITION = {"exchange": "hose", "code": "acb"}
START = date(2026, 12, 23)
DAYS = tuple(START + timedelta(days=i) for i in range(4))


def work_proof(day, frame, version, index):
    work_id = atomic_work_id("SYNC_STOCK_PRICE", "SYMBOL", "HOSE-ACB", day, {})
    scope, rows = scope_for_work(
        {
            "jobType": "SYNC_STOCK_PRICE",
            "workType": "SYMBOL",
            "businessDate": day,
            "atomicWorkId": work_id,
        },
        "eod",
        frame,
    )
    columns = extract_schema_from_dataframe(rows)
    schema = calculate_schema_hash(columns)
    binding = {
        "dataset": "eod",
        "partition": PARTITION,
        "atomicWorkId": work_id,
        "atomicAttemptId": f"00000000-0000-0000-0000-00000000000{index}",
        "businessDate": day.isoformat(),
        "dataVersion": work_version("eod", PARTITION, scope, rows, schema, []),
    }
    output = {
        "dataset": "eod",
        "partition": PARTITION,
        "dataVersion": binding["dataVersion"],
        "coverageDates": [day.isoformat()],
        "rowCount": 1,
        "totalBytes": 100,
        "schemaVersion": 1,
        "schemaHash": schema,
        "columns": [vars(column) for column in columns],
        "inputs": [],
        "workScope": scope,
        "storageVersionId": version,
    }
    return binding, {
        **binding,
        "output": output,
        "executionId": binding["atomicAttemptId"],
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    [
        "none",
        "policy",
        "same-day",
        "binding",
        "missing-proof",
        "wrong-attempt",
        "object",
        "bytes",
        "missing-row",
        "duplicate-row",
    ],
)
async def test_reads_two_eod_roles_from_their_own_immutable_objects(change):
    latest = pd.DataFrame({"date": DAYS, "ad_close": [102, 104, 106, 108]})
    earlier = pd.DataFrame({"date": DAYS[:2], "ad_close": [100, 103]})
    current = AdmittedEodWindow(DAYS[:3], "current-object")
    prior = AdmittedEodWindow(DAYS[:2], "prior-object")
    current_binding, current_proof = work_proof(
        DAYS[2], latest, current.storage_version_id, 1
    )
    prior_binding, prior_proof = work_proof(
        DAYS[1], earlier, prior.storage_version_id, 2
    )
    metadata = {
        "outputCompletion": {"storagePolicy": "VERSIONED"},
        "approvedInputs": [prior_binding, current_binding],
    }
    if change == "policy":
        metadata["outputCompletion"]["storagePolicy"] = "CANONICAL"
    elif change == "same-day":
        prior = current
    elif change == "binding":
        metadata["approvedInputs"].pop(0)
    elif change == "wrong-attempt":
        prior_proof["atomicAttemptId"] = current_binding["atomicAttemptId"]
    elif change == "object":
        prior_proof["output"]["storageVersionId"] = "latest-head"
    elif change == "bytes":
        earlier.loc[1, "ad_close"] = 99
    elif change == "missing-row":
        earlier = earlier.iloc[1:]
    elif change == "duplicate-row":
        earlier = pd.concat([earlier.iloc[:1], earlier])

    requests = []

    def respond(request):
        assert request.url.path.endswith("/work")
        work_id = request.url.params["atomicWorkId"]
        requests.append(work_id)
        if work_id == current_binding["atomicWorkId"]:
            items = [current_proof]
        else:
            assert work_id == prior_binding["atomicWorkId"]
            assert (
                request.url.params["atomicAttemptId"]
                == prior_binding["atomicAttemptId"]
            )
            items = [] if change == "missing-proof" else [prior_proof]
        return httpx.Response(200, json={"items": items})

    reader = PostgresMetadataReader(
        "http://platform/readiness", "fixture", transport=httpx.MockTransport(respond)
    )
    frames = {"current-object": latest, "prior-object": earlier}
    port = AsyncMock(
        side_effect=lambda bucket, path, version: ParquetCodec.encode(frames[version])
    )
    registry = SimpleNamespace(
        get_port=lambda provider, kind: (
            SimpleNamespace(read_versioned_bytes=port)
            if kind is VersionedStorage
            else None
        )
    )
    storage = ParquetStorage(registry, StorageProvider.MINIO, "data")

    if change == "none":
        today, previous = await read_publication_eod(
            reader, storage, metadata, PARTITION, current, prior
        )
        assert today["ad_close"].tolist() == [102, 104, 106]
        assert previous["ad_close"].tolist() == [100, 103]
        assert requests == [
            current_binding["atomicWorkId"],
            prior_binding["atomicWorkId"],
        ]
        assert [call.args[-1] for call in port.await_args_list] == [
            "current-object",
            "prior-object",
        ]
    else:
        with pytest.raises(ManifestInvalidError):
            await read_publication_eod(
                reader, storage, metadata, PARTITION, current, prior
            )
        if change in {"policy", "same-day", "binding"}:
            assert requests == []
        if change in {"missing-proof", "wrong-attempt", "object"}:
            assert port.await_count == 1


@pytest.mark.parametrize(
    "days, version", [((), "id"), (DAYS[::-1], "id"), (DAYS, "null")]
)
def test_admitted_window_rejects_invalid_dates_or_coordinate(days, version):
    with pytest.raises(ValueError, match="Invalid admitted EOD window"):
        AdmittedEodWindow(days, version)
