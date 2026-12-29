import json
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pandas as pd
import pytest
from py_common.messaging.output_publication import capture_output_publication
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.output_readiness import PostgresMetadataReader
from py_common.storage.parquet import ParquetCodec, ParquetStorage
from py_common.storage.providers import StorageProvider

from app.market_structure.models import Listing
from app.market_structure.publication_eod import AdmittedEodWindow, EodCorrection
from app.market_structure.publication_writer import (
    PublicationCutoffEvidence,
    stage_admitted_publication,
    write_publication_candidate,
)
from tests.test_ms_publication_eod import PARTITION, work_proof
from tests.test_ms_publication_worker import _bound_pair
from tests.test_ms_swing_selection import benchmark_fixture


def _command(current, prior):
    current_bar = current.run.research_input.visible_bars[-1]
    prior_bar = prior.run.research_input.visible_bars[-1]
    listing = current_bar.listing
    partition = {"exchange": listing.exchange.lower(), "code": listing.code.lower()}
    return {
        "jobType": "PRECOMPUTE_MARKET_STRUCTURE",
        "workType": "SYMBOL",
        "workKey": f"{listing.exchange}-{listing.code}",
        "businessDate": str(current_bar.business_date),
        "parameters": {"listingId": listing.listing_id},
        "metadata": {
            "outputCompletion": {
                "storagePolicy": "VERSIONED",
                "requiredOutputs": [
                    {"dataset": "market-structure", "partition": partition}
                ],
            },
            "approvedInputs": [
                {
                    "dataset": "eod",
                    "partition": partition,
                    "dataVersion": bar.version.data_version,
                    "businessDate": str(bar.business_date),
                    "atomicWorkId": "work:" + str(index) * 64,
                    "atomicAttemptId": f"00000000-0000-0000-0000-00000000000{index}",
                }
                for index, bar in enumerate((current_bar, prior_bar), 1)
            ],
        },
    }


@pytest.mark.asyncio
async def test_enrolled_writer_stages_one_exact_row_even_when_empty():
    current, prior = _bound_pair("turns", 14)
    storage = AsyncMock(spec=ParquetStorage)
    command = _command(current, prior)
    with capture_output_publication(command, False):
        assert await write_publication_candidate(storage, current, prior)
    identity, frame = storage.write_enrolled_dataframe.await_args.args
    assert identity.dataset == "market-structure"
    assert frame["observations_json"].tolist() == ["[]"]
    assert frame["listing_id"].tolist() == [command["parameters"]["listingId"]]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "mismatch", ["unenrolled", "canonical", "listing", "prior-day", "prior-version"]
)
async def test_writer_fails_before_touching_storage(mismatch):
    current, prior = _bound_pair("turns", 14)
    storage = AsyncMock(spec=ParquetStorage)
    command = _command(current, prior)
    if mismatch == "unenrolled":
        command["metadata"].pop("outputCompletion")
    elif mismatch == "canonical":
        command["metadata"]["outputCompletion"]["storagePolicy"] = "CANONICAL"
    elif mismatch == "listing":
        command["parameters"]["listingId"] = "other-listing"
    elif mismatch == "prior-day":
        command["metadata"]["approvedInputs"][1]["businessDate"] = command[
            "businessDate"
        ]
    else:
        command["metadata"]["approvedInputs"][1]["dataVersion"] = "sha256:" + "b" * 64
    with (
        capture_output_publication(command, False),
        pytest.raises(ManifestInvalidError),
    ):
        await write_publication_candidate(storage, current, prior)
    storage.write_enrolled_dataframe.assert_not_called()


@pytest.mark.asyncio
async def test_unavailable_candidate_does_not_stage_an_empty_file():
    current, prior = _bound_pair("turns", 2)
    storage = AsyncMock(spec=ParquetStorage)
    with capture_output_publication(_command(current, prior), False):
        assert not await write_publication_candidate(storage, current, prior)
    storage.write_enrolled_dataframe.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        "confirmed",
        "reconstructed",
        "corrected",
        "wrong-correction-version",
        "no-enrollment",
        "wrong-cutoff",
        "missing-calendar",
        "late-proof",
        "invalid-prices",
        "raw-only",
        "mismatched-version",
    ],
)
async def test_admitted_parquet_is_evaluated_and_staged_with_both_roles(scenario):
    fixture, _, cutoffs = benchmark_fixture("turns")
    listing = Listing("acb", "acb-hose", "HOSE", "ACB")
    metadata = {
        "outputCompletion": {
            "storagePolicy": "VERSIONED",
            "requiredOutputs": [
                {"dataset": "market-structure", "partition": PARTITION}
            ],
        },
        "approvedInputs": [],
    }
    proofs, objects = {}, {}
    cutoffs_evidence = []
    reconstruct = scenario in {"reconstructed", "corrected", "wrong-correction-version"}
    prior_frame = None
    for index, row_count in enumerate((23, 22), 1):
        bars = fixture.bars[:row_count]
        cutoff = cutoffs[row_count - 1]
        days = tuple(bar.business_date for bar in bars)
        frame = pd.DataFrame(
            {
                "date": days,
                **{
                    f"ad_{key}": [
                        getattr(bar.adjusted, key) * (1 if reconstruct else index)
                        for bar in bars
                    ]
                    for key in ("open", "high", "low", "close")
                },
            }
        )
        if row_count == 23 and scenario == "invalid-prices":
            frame.loc[0, "ad_low"] = 1000.0
        if row_count == 23 and scenario == "raw-only":
            frame = frame.rename(columns={"ad_open": "open"})
        if row_count == 23 and reconstruct:
            frame = frame.tail(1)
        if row_count == 22:
            prior_frame = frame
        object_version = f"immutable-{index}"
        binding, proof = work_proof(days[-1], frame, object_version, index)
        metadata["approvedInputs"].append(binding)
        proofs[binding["atomicWorkId"]] = proof
        objects[object_version] = ParquetCodec.encode(frame)
        fact = replace(
            fixture.listing_facts[0],
            instrument_id=listing.instrument_id,
            listing=listing,
        )
        calendar = tuple(
            replace(day, request=replace(day.request, exchange=listing.exchange))
            for day in fixture.calendar[:row_count]
        )
        version = replace(
            fixture.versions[0],
            exchange=listing.exchange,
            code=listing.code,
            data_version=binding["dataVersion"],
            covered_dates=frozenset(days),
            known_at=cutoff.as_of_at,
        )
        cutoffs_evidence.append(
            PublicationCutoffEvidence(
                cutoff,
                AdmittedEodWindow(days, object_version),
                version,
                calendar,
                fact,
                reconstructed=reconstruct,
            )
        )

    current, prior = cutoffs_evidence
    corrections = ()
    if scenario in {"corrected", "wrong-correction-version"}:
        corrected = prior_frame.iloc[[12]].copy()
        corrected["ad_close"] += 0.25
        day = corrected["date"].iloc[0]
        binding, proof = work_proof(day, corrected, "correction-pin", 3)
        metadata["approvedInputs"].append(binding)
        proofs[binding["atomicWorkId"]] = proof
        objects["correction-pin"] = ParquetCodec.encode(corrected)
        corrections = (
            EodCorrection(
                day,
                binding["dataVersion"]
                if scenario == "corrected"
                else "sha256:" + "e" * 64,
                "correction-pin",
                current.cutoff.as_of_at + timedelta(days=1),
            ),
        )
    if scenario == "wrong-cutoff":
        prior = replace(prior, cutoff=current.cutoff)
    elif scenario == "missing-calendar":
        prior = replace(prior, calendar=prior.calendar[1:])
    elif scenario == "late-proof":
        prior = replace(
            prior,
            version=replace(
                prior.version, known_at=prior.cutoff.as_of_at + timedelta(seconds=1)
            ),
        )
    elif scenario == "mismatched-version":
        prior = replace(
            prior, version=replace(prior.version, data_version="sha256:" + "e" * 64)
        )

    def respond(request):
        proof = proofs[request.url.params["atomicWorkId"]]
        assert request.url.params["atomicAttemptId"] == proof["atomicAttemptId"]
        return httpx.Response(200, json={"items": [proof]})

    reader = PostgresMetadataReader(
        "http://platform/readiness", "fixture", transport=httpx.MockTransport(respond)
    )
    port = SimpleNamespace(
        read_versioned_bytes=AsyncMock(
            side_effect=lambda bucket, path, version: objects[version]
        )
    )
    storage = ParquetStorage(
        SimpleNamespace(get_port=lambda provider, kind: port),
        StorageProvider.MINIO,
        "data",
    )
    storage.write_enrolled_dataframe = AsyncMock()
    command = {
        "jobType": "PRECOMPUTE_MARKET_STRUCTURE",
        "workType": "SYMBOL",
        "workKey": "HOSE-ACB",
        "businessDate": str(current.cutoff.as_of_date),
        "parameters": {"listingId": listing.listing_id},
        "metadata": metadata,
    }
    if scenario == "no-enrollment":
        with pytest.raises(ManifestInvalidError, match="requires enrolled publication"):
            await stage_admitted_publication(reader, storage, current, prior)
    else:
        with capture_output_publication(command, False):
            if scenario in {"confirmed", "reconstructed", "corrected"}:
                assert await stage_admitted_publication(
                    reader, storage, current, prior, corrections=corrections
                )
            else:
                with pytest.raises(ManifestInvalidError):
                    await stage_admitted_publication(
                        reader, storage, current, prior, corrections=corrections
                    )

    if scenario not in {"confirmed", "reconstructed", "corrected"}:
        storage.write_enrolled_dataframe.assert_not_awaited()
        return
    identity, frame = storage.write_enrolled_dataframe.await_args.args
    assert identity.dataset == "market-structure"
    assert frame["eod_data_version"].tolist() == [current.version.data_version]
    assert frame["prior_eod_data_version"].tolist() == [prior.version.data_version]
    assert frame["date"].tolist() == [current.cutoff.as_of_date]
    assert frame["close"].tolist() == [fixture.bars[22].adjusted.close]
    if scenario == "reconstructed":
        assert frame["eod_history_mode"].tolist() == ["PREVIOUS_SNAPSHOT"]
        assert frame["previous_session_date"].tolist() == [
            prior.window.trading_dates[-1].isoformat()
        ]
    observations = json.loads(frame["observations_json"].iloc[0])
    assert all(
        row["previous_session_date"] == prior.cutoff.as_of_date.isoformat()
        for row in observations
    )
    assert all(
        type(row["toward_zone"]) is bool
        for row in observations
        if row["state"] != "BREAK"
    )
    if corrections:
        assert json.loads(frame["correction_eod_data_versions"].iloc[0]) == [
            corrections[0].data_version
        ]
    assert [call.args[-1] for call in port.read_versioned_bytes.await_args_list] == [
        current.window.storage_version_id,
        prior.window.storage_version_id,
        *(item.storage_version_id for item in corrections),
    ]
