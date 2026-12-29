"""Stage a Market Structure result against an enrolled, versioned output."""

from dataclasses import dataclass, replace
from datetime import timedelta
from hashlib import sha256

import pandas as pd
from py_common.messaging.approved_inputs import approved_input_bindings
from py_common.messaging.output_publication import active_publication
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.output_readiness import PostgresMetadataReader
from py_common.storage.output_snapshots import OutputSnapshotIdentity
from py_common.storage.parquet import ParquetStorage

from app.market_structure.calendar import CalendarDay, ListingFact
from app.market_structure.contract import FixtureManifest, ResearchCutoff
from app.market_structure.eod_adapter import _valid_bar
from app.market_structure.models import EodBar, EodVersion, Ohlc
from app.market_structure.offline_runner import OfflineFixture, run_offline
from app.market_structure.publication_eod import (
    AdmittedEodWindow,
    EodCorrection,
    read_publication_eod,
)
from app.market_structure.publication_parquet import (
    MARKET_STRUCTURE_DATASET,
    build_publication_frame,
)
from app.market_structure.publication_worker import ApprovedMarketStructureInput

_ADJUSTED_PRICES = ("ad_open", "ad_high", "ad_low", "ad_close")


@dataclass(frozen=True)
class PublicationCutoffEvidence:
    """Calendar, listing and EOD availability pinned by Platform for one cutoff."""

    cutoff: ResearchCutoff
    window: AdmittedEodWindow
    version: EodVersion
    calendar: tuple[CalendarDay, ...]
    listing_fact: ListingFact
    reconstructed: bool = False


async def stage_admitted_publication(
    reader: PostgresMetadataReader,
    storage: ParquetStorage,
    current: PublicationCutoffEvidence,
    prior: PublicationCutoffEvidence,
    *,
    corrections: tuple[EodCorrection, ...] = (),
) -> bool:
    """Read the exact admitted windows, evaluate, and stage the enrolled output."""
    publication = active_publication()
    if publication is None:
        raise ManifestInvalidError("Market Structure requires enrolled publication")
    if (
        prior.cutoff.as_of_date != current.cutoff.as_of_date - timedelta(days=1)
        or current.window.trading_dates[-1] != current.cutoff.as_of_date
        or current.listing_fact.listing is None
        or current.listing_fact.listing != prior.listing_fact.listing
        or current.reconstructed != prior.reconstructed
        or (corrections and not current.reconstructed)
        or len(corrections) > 59
    ):
        raise ManifestInvalidError(
            "Market Structure requires two cutoffs for one listing"
        )
    listing = current.listing_fact.listing
    partition = {"exchange": listing.exchange.lower(), "code": listing.code.lower()}
    frames = await read_publication_eod(
        reader,
        storage,
        publication.raw["metadata"],
        partition,
        current.window,
        prior.window,
        reconstruct=current.reconstructed,
        corrections=corrections,
    )
    prior_input = _bound_publication_run(prior, frames[1], corrections=corrections)
    return await write_publication_candidate(
        storage,
        _bound_publication_run(
            current, frames[0], prior_input if current.reconstructed else None
        ),
        prior_input,
    )


def _bound_publication_run(
    evidence: PublicationCutoffEvidence,
    frame: pd.DataFrame,
    previous: ApprovedMarketStructureInput | None = None,
    *,
    corrections: tuple[EodCorrection, ...] = (),
) -> ApprovedMarketStructureInput:
    cutoff, version, fact = evidence.cutoff, evidence.version, evidence.listing_fact
    listing = fact.listing
    calendar = evidence.calendar
    first_day = evidence.window.trading_dates[0]
    expected_days = tuple(
        first_day + timedelta(days=i)
        for i in range((cutoff.as_of_date - first_day).days + 1)
    )
    if (
        listing is None
        or (version.exchange, version.code) != (listing.exchange, listing.code)
        or version.covered_dates != frozenset(evidence.window.trading_dates)
        or not cutoff.includes(cutoff.as_of_date, version.known_at)
        or not fact.starts_on <= first_day <= cutoff.as_of_date < fact.ends_before
        or not cutoff.includes(first_day, fact.known_at)
        or not calendar
        or tuple(day.request.business_date for day in calendar) != expected_days
        or tuple(
            day.request.business_date
            for day in calendar
            if day.expected_eod_at is not None
        )
        != evidence.window.trading_dates
        or any(
            day.request.exchange != listing.exchange
            or not cutoff.includes(day.request.business_date, day.known_at)
            or (
                day.expected_eod_at is not None
                and day.expected_eod_at > cutoff.as_of_at
            )
            for day in calendar
        )
    ):
        raise ManifestInvalidError(
            "Market Structure cutoff evidence does not cover the admitted window"
        )
    if not {"date", *_ADJUSTED_PRICES} <= set(frame.columns):
        raise ManifestInvalidError("Market Structure requires adjusted EOD OHLC")

    dates = pd.to_datetime(frame["date"], errors="raise").dt.date
    if previous is not None:
        if tuple(dates) != (cutoff.as_of_date,):
            raise ManifestInvalidError(
                "Reconstruction requires one exact current EOD row"
            )
        version = replace(version, covered_dates=frozenset({cutoff.as_of_date}))
    per_day_version = {
        item.date: replace(
            version,
            data_version=item.data_version,
            covered_dates=frozenset({item.date}),
            # Reconstructed research aligns evidence to the labeled cutoff. The
            # immutable command retains the later, actual READY receipt.
            known_at=min(item.known_at, cutoff.as_of_at),
        )
        for item in corrections
    }
    if corrections:
        version = replace(
            version, covered_dates=version.covered_dates - frozenset(per_day_version)
        )
    try:
        prices = frame[list(_ADJUSTED_PRICES)].to_numpy(
            dtype=float, na_value=float("nan")
        )
        bars = tuple(
            EodBar(listing, day, pinned, pinned.known_at, Ohlc(*bar_prices))
            for day, bar_prices in zip(dates, prices.tolist(), strict=True)
            for pinned in (per_day_version.get(day, version),)
        )
    except (TypeError, ValueError) as error:
        raise ManifestInvalidError(
            "Market Structure requires numeric adjusted EOD OHLC"
        ) from error
    if not all(_valid_bar(bar) for bar in bars):
        raise ManifestInvalidError("Market Structure requires valid adjusted EOD OHLC")
    versions = (version, *per_day_version.values())
    if previous is not None:
        history = tuple(
            bar
            for bar in previous.run.research_input.visible_bars
            if bar.business_date >= first_day
        )
        if (
            tuple(bar.business_date for bar in history)
            != evidence.window.trading_dates[:-1]
        ):
            raise ManifestInvalidError(
                "Previous EOD proof does not cover reconstructed history"
            )
        bars = (*history, *bars)
        versions += tuple(
            approved
            for approved in previous.approved_eod_versions
            if any(bar.version == approved for bar in history)
        )
    fixture = OfflineFixture(
        listing.instrument_id,
        tuple(day.request for day in calendar),
        calendar,
        (fact,),
        versions,
        bars,
    )
    manifest = FixtureManifest(
        listing.instrument_id,
        version.data_version,
        calendar[0].revision,
        fact.revision,
        sha256(fixture.canonical_bytes()).hexdigest(),
    )
    run = run_offline(
        fixture,
        manifest,
        cutoff,
        allow_disjoint_versions=previous is not None or bool(corrections),
    )
    if (
        tuple(bar.business_date for bar in run.research_input.visible_bars)
        != evidence.window.trading_dates
    ):
        raise ManifestInvalidError(
            "Market Structure requires valid adjusted bars for the admitted dates"
        )
    return ApprovedMarketStructureInput(run, versions)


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
    expected = {
        (row["date"].isoformat(), row["eod_data_version"]),
        (previous_day.isoformat(), row["prior_eod_data_version"]),
        *(
            (bar.business_date.isoformat(), bar.version.data_version)
            for bar in prior.run.research_input.visible_bars
            if bar.version != prior.approved_eod_versions[0]
        ),
    }
    if len(bindings) != len(expected) or actual != expected:
        raise ManifestInvalidError(
            "Market Structure requires both exact EOD role approvals"
        )

    await storage.write_enrolled_dataframe(
        OutputSnapshotIdentity(MARKET_STRUCTURE_DATASET, partition), frame
    )
    return True
