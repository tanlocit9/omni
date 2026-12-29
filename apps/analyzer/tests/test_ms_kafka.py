import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pandas as pd
import pytest
from py_common.messaging import JobStatus
from py_common.messaging.atomic_work import atomic_work_id
from py_common.messaging.output_publication import active_publication
from py_common.storage.output_snapshots import OutputSnapshotIdentity

from app.market_structure import kafka
from app.settings import AppSettings


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("eligible", "reconstructed", "invalid"),
    [
        (True, False, None),
        (False, False, None),
        (True, True, None),
        (False, True, None),
        (False, True, "missing-receipt"),
        (False, False, "mismatched-receipt"),
        (False, True, "mixed-modes"),
        (False, True, "oversized-calendar"),
    ],
)
async def test_admitted_market_structure_command_sends_one_terminal_completion(
    monkeypatch, eligible, reconstructed, invalid
):
    current = date(2026, 12, 25)
    prior = date(2026, 12, 24)
    partition = {"exchange": "hose", "code": "acb"}
    versions = ("sha256:" + "a" * 64, "sha256:" + "b" * 64)
    job = "PRECOMPUTE_MARKET_STRUCTURE"
    parameters = {"listingId": "acb-hose"}

    def cutoff(day, version):
        analytical_at = f"{day}T10:00:00Z"
        known_at = analytical_at if reconstructed else f"{day}T09:00:00Z"
        evidence = {
            "asOfAt": analytical_at,
            "storageVersionId": f"object-{day}",
            "dataVersion": version,
            "knownAt": known_at,
            "adjustmentVintage": "fixture",
            "currency": "VND",
            "unitsPerPrice": 1000,
            "calendarRevision": "calendar-v1",
            "calendar": [
                {
                    "date": str(day),
                    "knownAt": "2026-01-01T00:00:00Z",
                    "expectedEodAt": known_at,
                }
            ],
        }
        if reconstructed:
            evidence.update(
                availabilityMode="RECONSTRUCTED", observedAt="2026-12-27T09:00:00Z"
            )
        return evidence

    payload = {
        "jobType": job,
        "jobDefinitionId": str(uuid4()),
        "executionId": str(uuid4()),
        "parentExecutionId": str(uuid4()),
        "workType": "SYMBOL",
        "workKey": "HOSE-ACB",
        "businessDate": str(current),
        "parameters": parameters,
        "atomicWorkId": atomic_work_id(job, "SYMBOL", "HOSE-ACB", current, parameters),
        "metadata": {
            "outputCompletion": {
                "protocol": "WORKER_COMPLETION_V1",
                "storagePolicy": "VERSIONED",
                "eventId": str(uuid4()),
                "atomicAttemptId": str(uuid4()),
                "registrationId": str(uuid4()),
                "requiredOutputs": [
                    {"dataset": "market-structure", "partition": partition}
                ],
            },
            "approvedInputs": [
                {"dataset": "eod", "partition": partition, "dataVersion": version}
                for version in versions
            ],
            "marketStructureCutoffs": {
                "listing": {
                    "instrumentId": "acb",
                    "listingId": "acb-hose",
                    "exchange": "HOSE",
                    "code": "ACB",
                    "startsOn": "2026-01-01",
                    "endsBefore": "2027-01-01",
                    "revision": "listing-v1",
                    "knownAt": "2026-01-01T00:00:00Z",
                    "evidenceId": "fixture",
                },
                "current": cutoff(current, versions[0]),
                "prior": cutoff(prior, versions[1]),
            },
        },
    }
    cutoffs = payload["metadata"]["marketStructureCutoffs"]
    if invalid == "missing-receipt":
        cutoffs["current"].pop("observedAt")
    elif invalid == "mismatched-receipt":
        cutoffs["current"]["observedAt"] = "2026-12-27T09:00:00Z"
    elif invalid == "mixed-modes":
        cutoffs["prior"]["availabilityMode"] = "AS_OBSERVED"
        cutoffs["prior"]["observedAt"] = cutoffs["prior"]["knownAt"]
    elif invalid == "oversized-calendar":
        cutoffs["current"]["calendar"][0]["date"] = "2024-12-25"

    entered_stage = False

    async def stage(reader, storage, current_input, prior_input):
        nonlocal entered_stage
        entered_stage = True
        assert (current_input.cutoff.as_of_date, prior_input.cutoff.as_of_date) == (
            current,
            prior,
        )
        assert (
            current_input.version.data_version,
            prior_input.version.data_version,
        ) == versions
        if not eligible:
            return False
        capture = active_publication()
        output = capture.prepare(
            OutputSnapshotIdentity("market-structure", partition),
            None,
            pd.DataFrame(
                [
                    {
                        "listing_id": "acb-hose",
                        "date": current,
                        "eod_data_version": versions[0],
                        "prior_eod_data_version": versions[1],
                    }
                ]
            ),
        )
        capture.confirm(
            output.model_copy(update={"storage_version_id": "versioned-output"})
        )
        return True

    monkeypatch.setattr(kafka, "stage_admitted_publication", stage)
    service = kafka.MarketStructureKafkaService(AppSettings(), None, None)
    sent = AsyncMock()
    service._producer = SimpleNamespace(send_and_wait=sent)
    result = await service.process_payload(payload)
    assert entered_stage == (invalid is None)
    assert result.status == (JobStatus.SUCCESS if eligible else JobStatus.ERROR)
    sent.assert_awaited_once()
    topic, message = sent.await_args.args
    completion = json.loads(message)
    assert topic == "topic-register-output-metadata-v1"
    assert completion["kind"] == "WORKER_COMPLETION_V1"
    assert (completion["registration"] is not None) == eligible
