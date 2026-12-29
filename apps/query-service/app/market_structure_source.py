"""Read the bounded ACB pilot from immutable PostgreSQL READY proofs."""

import json
from dataclasses import replace
from datetime import date

import pandas as pd
from py_common.storage.exceptions import (
    ManifestInvalidError,
    ParquetError,
    StorageError,
)
from py_common.storage.global_metadata import (
    GlobalColumnMetadata,
    GlobalDatasetInput,
    GlobalPartitionMetadata,
)
from py_common.storage.work_rows import select_rows

from app.market_structure_contract import (
    AnalysisPin,
    ObservationState,
    ScannerEpisode,
    ScannerObservation,
    ScannerState,
    SectorChartBar,
    SectorChartResponse,
    SectorScannerResponse,
    SectorScannerRow,
)
from app.storage import DatasetCatalogService, DatasetResolver

_PARTITION = {"exchange": "hose", "code": "acb"}
_PRICES = ("open", "high", "low", "close")
_CHART_SESSIONS = 60
_MAX_EPISODE_SESSIONS = 20
_READ_FAILURES = (
    ManifestInvalidError,
    ParquetError,
    StorageError,
    TimeoutError,
    ValueError,
    TypeError,
    KeyError,
)


class PilotReadUnavailable(Exception):
    pass


def _exact_proofs(manifest: GlobalPartitionMetadata | None):
    if manifest is None or manifest.status != "READY":
        return ()
    if manifest.workScope and manifest.storageVersionId:
        return (manifest,)
    return tuple(
        replace(
            manifest,
            dataVersion=proof["dataVersion"],
            schemaHash=proof["schemaHash"],
            columns=[GlobalColumnMetadata(**column) for column in proof["columns"]],
            columnCount=len(proof["columns"]),
            rowCount=len(proof["workScope"]["rowKeys"]),
            inputs=[GlobalDatasetInput(**item) for item in proof["inputs"]],
            coverageDates=sorted(
                {row["date"] for row in proof["workScope"]["rowKeys"]}
            ),
            storageVersionId=proof["storageVersionId"],
            workScope=proof["workScope"],
            workProofs=[],
        )
        for proof in manifest.workProofs
        if proof.get("storageVersionId")
    )


def _observations(row):
    observations = json.loads(row["observations_json"])
    if not isinstance(observations, list) or any(
        not isinstance(raw, dict) for raw in observations
    ):
        raise ValueError("Expected complete published observations")
    return observations


def _observation(raw) -> ScannerObservation:
    return ScannerObservation.model_validate(
        {
            key: raw[key]
            for key in ("state", "side", "low", "high", "distance_atr", "reason")
        }
    )


def _prior_date(row, raw, day: date) -> date | None:
    raw = raw.get("previous_session_date", row.get("previous_session_date"))
    try:
        if isinstance(raw, str):
            prior = date.fromisoformat(raw)
            if prior.isoformat() != raw:
                return None
        else:
            prior = raw
        return prior if type(prior) is date and prior < day else None
    except ValueError:
        return None


def _eod_proof(proofs, version, *, day: date | None = None):
    matches = [
        proof
        for proof in proofs
        if proof.dataVersion == version
        and len(proof.coverageDates) == 1
        and (day is None or proof.coverageDates == [day.isoformat()])
        and proof.workScope["rowKeys"] == [{"date": proof.coverageDates[0]}]
    ]
    return matches[0] if len(matches) == 1 else None


def _correction_versions(raw) -> list[str]:
    if raw is None or (not isinstance(raw, str) and pd.isna(raw)):
        return []
    versions = json.loads(raw)
    if (
        not isinstance(versions, list)
        or len(versions) >= _CHART_SESSIONS
        or any(not isinstance(version, str) for version in versions)
        or len(versions) != len(set(versions))
    ):
        raise ValueError("Invalid chart correction lineage")
    return versions


class PostgresAcbPilotSource:
    def __init__(
        self, catalog: DatasetCatalogService, resolver: DatasetResolver, timeout: float
    ):
        self._catalog = catalog
        self._resolver = resolver
        self._timeout = timeout

    async def _row(self, proof: GlobalPartitionMetadata):
        frame = await self._resolver.read_verified_frame("market-structure", proof)
        selected = select_rows("market-structure", frame, proof.workScope)
        if len(selected) != 1:
            raise PilotReadUnavailable("Expected one approved analysis row")
        row = selected.iloc[0]
        if (
            {"exchange": row["exchange"], "code": row["code"]} != _PARTITION
            or row["schema_version"] != "market-structure-publication-v1"
            or row["price_basis"] != "ADJUSTED"
        ):
            raise PilotReadUnavailable("Analysis row does not match the pilot contract")
        pin = AnalysisPin(
            instrumentId=row["instrument_id"],
            listingId=row["listing_id"],
            businessDate=pd.Timestamp(row["date"]).date(),
            asOfAt=pd.Timestamp(row["as_of_at"]).to_pydatetime(),
            analysisDataVersion=proof.dataVersion,
            eodDataVersion=row["eod_data_version"],
        )
        return row, pin

    async def read_scanner(self) -> SectorScannerResponse:
        try:
            document = await self._catalog.dashboard_document(self._timeout)
            proofs = _exact_proofs(document.resolve("market-structure", _PARTITION))
            if not proofs:
                raise PilotReadUnavailable("No versioned Market Structure result")
            day = max(p.coverageDates[-1] for p in proofs)
            newest = [p for p in proofs if p.coverageDates == [day]]
            if len(newest) != 1:
                raise PilotReadUnavailable("Ambiguous pilot listing")
            row, pin = await self._row(newest[0])
            observations = _observations(row)
            observation = None
            if observations:
                raw = observations[0]
                observation = _observation(raw).model_copy(
                    update={"episode": await self._episode(proofs, row, pin, raw)}
                )
            return SectorScannerResponse(
                groupId="system-cw-tcbs-acb-pilot",
                membershipVersion="hose-acb-v1",
                businessDate=pin.business_date,
                rows=(
                    SectorScannerRow(
                        symbol="ACB",
                        state=ScannerState.READY
                        if observation
                        else ScannerState.VALID_EMPTY,
                        pin=pin,
                        observation=observation,
                    ),
                ),
            )
        except _READ_FAILURES as error:
            raise PilotReadUnavailable("Invalid READY analysis") from error

    async def _episode(self, proofs, row, pin, raw) -> ScannerEpisode | None:
        zone_id = raw.get("zone_id")
        if not isinstance(zone_id, str) or not zone_id:
            return None
        side = raw["side"]
        instrument, listing = pin.instrument_id, pin.listing_id
        day = pin.business_date
        started = None
        sessions = 1
        for _ in range(_MAX_EPISODE_SESSIONS):
            prior_day = _prior_date(row, raw, day)
            if prior_day is None:
                break
            candidates = [
                proof
                for proof in proofs
                if proof.workScope["rowKeys"]
                == [{"listing_id": listing, "date": prior_day.isoformat()}]
            ]
            if len(candidates) != 1:
                break
            try:
                prior_row, prior_pin = await self._row(candidates[0])
                if (
                    prior_pin.instrument_id,
                    prior_pin.listing_id,
                    prior_pin.business_date,
                ) != (instrument, listing, prior_day) or row.get(
                    "prior_eod_data_version"
                ) != prior_pin.eod_data_version:
                    break
                prior_observations = _observations(prior_row)
                validated = [
                    _observation(observation) for observation in prior_observations
                ]
            except (*_READ_FAILURES, PilotReadUnavailable):
                break
            matches = [
                (previous, checked)
                for previous, checked in zip(prior_observations, validated, strict=True)
                if previous.get("zone_id") == zone_id
            ]
            if len(matches) > 1 or any(checked.side != side for _, checked in matches):
                break
            if not matches and any(
                not previous.get("zone_id") for previous in prior_observations
            ):
                break
            if not matches or matches[0][1].state == ObservationState.BREAK:
                if (
                    raw.get("toward_zone") is True
                    and raw["state"] != ObservationState.BREAK
                ):
                    started = day
                break
            if sessions >= _MAX_EPISODE_SESSIONS:
                break
            sessions += 1
            row, day, raw = prior_row, prior_day, matches[0][0]
        return ScannerEpisode(startedOn=started, observedSessions=sessions)

    async def read_chart(self, pin: AnalysisPin) -> SectorChartResponse | None:
        try:
            document = await self._catalog.dashboard_document(self._timeout)
            day = pin.business_date.isoformat()
            analyses = [
                proof
                for proof in _exact_proofs(
                    document.resolve("market-structure", _PARTITION)
                )
                if proof.dataVersion == pin.analysis_data_version
                and proof.coverageDates == [day]
            ]
            if len(analyses) != 1:
                return None
            row, accepted = await self._row(analyses[0])
            if accepted != pin:
                return None
            proofs = _exact_proofs(document.resolve("eod", _PARTITION))
            current_proof = _eod_proof(
                proofs, pin.eod_data_version, day=pin.business_date
            )
            if current_proof is None:
                return None
            current = await self._dated_eod_frame(current_proof)
            mode = row.get("eod_history_mode")
            if pd.isna(mode):
                visible = current.loc[current["date"] <= pin.business_date]
            elif mode == "PREVIOUS_SNAPSHOT":
                visible = await self._reconstruct_chart(proofs, row, pin, current)
            else:
                return None
            if visible is None:
                return None
            visible = visible.sort_values("date").tail(_CHART_SESSIONS)
            bars = tuple(
                SectorChartBar(
                    date=values[0], **dict(zip(_PRICES, values[1:], strict=True))
                )
                for values in visible[
                    ["date", *(f"ad_{key}" for key in _PRICES)]
                ].itertuples(index=False, name=None)
            )
            if (
                not bars
                or bars[-1].date != date.fromisoformat(day)
                or any(getattr(bars[-1], key) != row[key] for key in _PRICES)
            ):
                return None
            return SectorChartResponse(
                pin=pin,
                priceUnit=f"{int(row['units_per_price'])} {row['currency']}",
                bars=bars,
            )
        except _READ_FAILURES as error:
            raise PilotReadUnavailable("Invalid READY chart") from error

    async def _dated_eod_frame(self, proof: GlobalPartitionMetadata) -> pd.DataFrame:
        frame = await self._resolver.read_verified_frame("eod", proof)
        dates = pd.to_datetime(frame["date"], errors="raise").dt.date
        if dates.isna().any():
            raise ValueError("Missing date in pinned EOD snapshot")
        return frame.assign(date=dates)

    async def _reconstruct_chart(
        self, proofs, row, pin, current
    ) -> pd.DataFrame | None:
        previous_day = _prior_date(row, {}, pin.business_date)
        target = current.loc[current["date"] == pin.business_date]
        if previous_day is None or len(target) != 1:
            return None
        previous_proof = _eod_proof(
            proofs, row.get("prior_eod_data_version"), day=previous_day
        )
        if previous_proof is None:
            return None
        previous = await self._dated_eod_frame(previous_proof)
        history = previous.loc[previous["date"] <= previous_day]
        if (
            not history["date"].eq(previous_day).any()
            or history["date"].duplicated().any()
        ):
            return None

        corrected_days = set()
        corrected_rows = []
        history_days = set(history["date"])
        for version in _correction_versions(row.get("correction_eod_data_versions")):
            proof = _eod_proof(proofs, version)
            if proof is None:
                return None
            day = date.fromisoformat(proof.coverageDates[0])
            if day >= previous_day or day not in history_days or day in corrected_days:
                return None
            frame = await self._dated_eod_frame(proof)
            correction = frame.loc[frame["date"] == day]
            if len(correction) != 1:
                return None
            corrected_days.add(day)
            corrected_rows.append(correction)

        return pd.concat(
            [
                history.loc[~history["date"].isin(corrected_days)],
                *corrected_rows,
                target,
            ],
            ignore_index=True,
        )
