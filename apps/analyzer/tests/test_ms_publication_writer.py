from unittest.mock import AsyncMock

import pytest
from py_common.messaging.output_publication import capture_output_publication
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.parquet import ParquetStorage

from app.market_structure.publication_writer import write_publication_candidate
from tests.test_ms_publication_worker import _bound_pair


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
