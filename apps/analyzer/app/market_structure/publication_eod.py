"""Load separately admitted EOD windows through PostgreSQL work readiness."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import pandas as pd
from py_common.messaging.approved_inputs import approved_input_bindings
from py_common.storage.atomic_work import cutoff_frame
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.output_readiness import PostgresMetadataReader
from py_common.storage.parquet import ParquetStorage


@dataclass(frozen=True)
class AdmittedEodWindow:
    """The trading dates and immutable object selected by cutoff admission."""

    trading_dates: tuple[date, ...]
    storage_version_id: str

    def __post_init__(self) -> None:
        if (
            not self.trading_dates
            or tuple(sorted(set(self.trading_dates))) != self.trading_dates
            or self.storage_version_id.strip() in ("", "null")
        ):
            raise ValueError("Invalid admitted EOD window")


@dataclass(frozen=True)
class EodCorrection:
    date: date
    data_version: str
    storage_version_id: str
    known_at: datetime


async def read_publication_eod(
    reader: PostgresMetadataReader,
    storage: ParquetStorage,
    metadata: dict[str, Any],
    partition: dict[str, str],
    current: AdmittedEodWindow,
    prior: AdmittedEodWindow,
    *,
    reconstruct: bool = False,
    corrections: tuple[EodCorrection, ...] = (),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read current then prior without merging two proofs for the same partition."""
    windows = (current, prior)
    role_days = [window.trading_dates[-1].isoformat() for window in windows]
    if (
        role_days[0] <= role_days[1]
        or (metadata.get("outputCompletion") or {}).get("storagePolicy") != "VERSIONED"
    ):
        raise ManifestInvalidError("Market Structure requires two versioned EOD roles")

    bindings = approved_input_bindings(metadata)
    by_day = {
        binding["businessDate"]: binding
        for binding in bindings
        if binding["dataset"] == "eod" and binding["partition"] == partition
    }
    dates_expected = (*role_days, *(item.date.isoformat() for item in corrections))
    if (
        len(set(dates_expected)) != len(dates_expected)
        or len(bindings) != len(dates_expected)
        or set(by_day) != set(dates_expected)
        or any(
            by_day[item.date.isoformat()]["dataVersion"] != item.data_version
            for item in corrections
        )
    ):
        raise ManifestInvalidError("Market Structure requires both exact EOD approvals")

    async def read_exact(day: str, storage_version_id: str) -> pd.DataFrame:
        binding = by_day[day]
        document = await reader.read_for({**metadata, "approvedInputs": [binding]})
        manifest = document.resolve("eod", partition)
        if (
            manifest is None
            or manifest.coverageDates != [day]
            or manifest.storageVersionId != storage_version_id
        ):
            raise ManifestInvalidError(
                "EOD proof differs from admitted cutoff evidence"
            )
        return await storage.read_bound_dataframe(
            "eod", manifest, binding["dataVersion"]
        )

    frames = []
    for index, (day, window) in enumerate(zip(role_days, windows, strict=True)):
        frame = await read_exact(day, window.storage_version_id)
        bounded = cutoff_frame(frame, window.trading_dates[-1], require_day=True)
        dates = pd.to_datetime(bounded["date"], errors="raise").dt.date
        required = (
            window.trading_dates[-1:]
            if reconstruct and index == 0
            else window.trading_dates
        )
        within_window = dates >= required[0]
        if tuple(sorted(dates[within_window])) != required:
            raise ManifestInvalidError("EOD rows differ from admitted trading dates")
        frames.append(bounded.loc[within_window].sort_values("date"))
    if corrections:
        prior_frame = frames[1]
        for item in corrections:
            frame = await read_exact(item.date.isoformat(), item.storage_version_id)
            corrected = frame.loc[
                pd.to_datetime(frame["date"], errors="raise").dt.date == item.date
            ]
            if len(corrected) != 1 or item.date not in prior.trading_dates[:-1]:
                raise ManifestInvalidError(
                    "Correction must identify one date in prior EOD history"
                )
            dates = pd.to_datetime(prior_frame["date"], errors="raise").dt.date
            prior_frame = pd.concat([prior_frame.loc[dates != item.date], corrected])
        frames[1] = prior_frame.sort_values("date")
    return frames[0], frames[1]
