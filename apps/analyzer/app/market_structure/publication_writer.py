"""Stage a Market Structure result against an enrolled, versioned output."""

from py_common.messaging.approved_inputs import approved_input_bindings
from py_common.messaging.output_publication import active_publication
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.output_snapshots import OutputSnapshotIdentity
from py_common.storage.parquet import ParquetStorage

from app.market_structure.publication_parquet import (
    MARKET_STRUCTURE_DATASET,
    build_publication_frame,
)
from app.market_structure.publication_worker import ApprovedMarketStructureInput


async def write_publication_candidate(
    storage: ParquetStorage,
    current: ApprovedMarketStructureInput,
    prior: ApprovedMarketStructureInput,
) -> bool:
    """Write and read back a scoped row using the existing registration capture."""
    publication = active_publication()
    if publication is None or publication.contract.get("storagePolicy") != "VERSIONED":
        raise ManifestInvalidError(
            "Market Structure requires enrolled versioned storage"
        )

    frame = build_publication_frame(current, prior)
    if frame is None:
        return False

    raw = publication.raw
    row = frame.iloc[0]
    partition = {"exchange": row["exchange"], "code": row["code"]}
    if (
        raw["jobType"] != "PRECOMPUTE_MARKET_STRUCTURE"
        or raw["workType"] != "SYMBOL"
        or raw["workKey"].lower() != f"{partition['exchange']}-{partition['code']}"
        or raw["businessDate"] != row["date"].isoformat()
        or raw["parameters"].get("listingId") != row["listing_id"]
        or publication.contract.get("requiredOutputs")
        != [{"dataset": MARKET_STRUCTURE_DATASET, "partition": partition}]
    ):
        raise ManifestInvalidError("Market Structure row does not match enrolled work")

    previous_day = prior.run.research_input.visible_bars[-1].business_date
    bindings = approved_input_bindings(raw["metadata"])
    actual = {
        (binding["businessDate"], binding["dataVersion"])
        for binding in bindings
        if binding["dataset"] == "eod" and binding["partition"] == partition
    }
    if len(bindings) != 2 or actual != {
        (row["date"].isoformat(), row["eod_data_version"]),
        (previous_day.isoformat(), row["prior_eod_data_version"]),
    }:
        raise ManifestInvalidError(
            "Market Structure requires both exact EOD role approvals"
        )

    await storage.write_enrolled_dataframe(
        OutputSnapshotIdentity(MARKET_STRUCTURE_DATASET, partition), frame
    )
    return True
