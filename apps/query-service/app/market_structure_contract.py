"""Candidate MSI-29 read contract for a pinned scanner and chart."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    model_validator,
)

MARKET_STRUCTURE_CONTRACT_VERSION = "market-structure-scanner-v1"
_EXCHANGE_ZONE = ZoneInfo("Asia/Ho_Chi_Minh")
_TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,3})?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)

_DataVersion = Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]
_Symbol = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9][A-Z0-9._-]{0,19}$")]
_Price = Annotated[float, Field(strict=True, allow_inf_nan=False, gt=0)]
_Distance = Annotated[float, Field(strict=True, allow_inf_nan=False, ge=0)]


def _nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("Text cannot be blank")
    return value


_Text = Annotated[str, AfterValidator(_nonblank)]


def _wire_date(value: object) -> object:
    if (
        type(value) is date
        or isinstance(value, str)
        and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
    ):
        return value
    raise ValueError("Use an ISO YYYY-MM-DD date")


def _wire_timestamp(value: object) -> object:
    if isinstance(value, datetime):
        offset = value.utcoffset()
        if (
            offset is not None
            and not offset % timedelta(minutes=1)
            and not value.microsecond % 1000
        ):
            return value
    elif isinstance(value, str) and _TIMESTAMP.fullmatch(value):
        return value
    raise ValueError("Use an ISO timestamp with a UTC offset and millisecond precision")


_BusinessDate = Annotated[date, BeforeValidator(_wire_date)]
_CutoffTimestamp = Annotated[AwareDatetime, BeforeValidator(_wire_timestamp)]


class _ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class ScannerState(StrEnum):
    READY = "READY"
    VALID_EMPTY = "VALID_EMPTY"
    STALE = "STALE"
    MISSING_EOD = "MISSING_EOD"
    PENDING = "PENDING"
    NON_TRADING = "NON_TRADING"


class ObservationState(StrEnum):
    APPROACHING = "APPROACHING"
    TOUCHED_THIS_SESSION = "TOUCHED_THIS_SESSION"
    NEAR_ZONE = "NEAR_ZONE"
    BREAK = "BREAK"


class ZoneSide(StrEnum):
    SUPPORT = "SUPPORT"
    RESISTANCE = "RESISTANCE"


class AnalysisPin(_ContractModel):
    instrument_id: _Text = Field(alias="instrumentId")
    listing_id: _Text = Field(alias="listingId")
    business_date: _BusinessDate = Field(alias="businessDate")
    as_of_at: _CutoffTimestamp = Field(alias="asOfAt")
    analysis_data_version: _DataVersion = Field(alias="analysisDataVersion")
    eod_data_version: _DataVersion = Field(alias="eodDataVersion")

    @model_validator(mode="after")
    def cutoff_matches_business_date(self) -> AnalysisPin:
        if self.as_of_at.astimezone(_EXCHANGE_ZONE).date() != self.business_date:
            raise ValueError(
                "Analysis cutoff must be on the pinned Vietnam business date"
            )
        return self

    @field_serializer("as_of_at", when_used="json")
    def serialize_cutoff(self, value: datetime) -> str:
        return value.isoformat(
            timespec="milliseconds" if value.microsecond else "seconds"
        )


class ScannerEpisode(_ContractModel):
    started_on: _BusinessDate | None = Field(alias="startedOn")
    observed_sessions: Annotated[int, Field(strict=True, ge=1)] = Field(
        alias="observedSessions"
    )


class ScannerObservation(_ContractModel):
    state: ObservationState
    side: ZoneSide
    low: _Distance
    high: _Price
    distance_atr: _Distance | None = Field(alias="distanceAtr")
    reason: _Text
    episode: ScannerEpisode | None = None

    @model_validator(mode="after")
    def validate_zone(self) -> ScannerObservation:
        if self.high <= self.low:
            raise ValueError("Observation zone bounds must be ordered")
        if self.distance_atr is None and self.state != ObservationState.BREAK:
            raise ValueError("An observation other than BREAK requires an ATR distance")
        return self


class SectorScannerRow(_ContractModel):
    symbol: _Symbol
    state: ScannerState
    pin: AnalysisPin | None
    observation: ScannerObservation | None

    @model_validator(mode="after")
    def state_matches_evidence(self) -> SectorScannerRow:
        if (
            self.observation is not None
            and self.observation.episode is not None
            and self.observation.episode.started_on is not None
            and self.pin is not None
            and self.observation.episode.started_on > self.pin.business_date
        ):
            raise ValueError("Episode starts after the selected session")
        if self.state == ScannerState.READY:
            if self.pin is None or self.observation is None:
                raise ValueError("READY requires a pin and observation")
        elif self.state == ScannerState.VALID_EMPTY:
            if self.pin is None or self.observation is not None:
                raise ValueError("VALID_EMPTY requires a pin and no observation")
        elif self.state == ScannerState.STALE:
            if self.pin is None:
                raise ValueError("STALE requires a pin")
        elif self.pin is not None or self.observation is not None:
            raise ValueError("Unavailable rows cannot carry a pin or observation")
        return self


class SectorScannerResponse(_ContractModel):
    group_id: _Text = Field(alias="groupId")
    membership_version: _Text = Field(alias="membershipVersion")
    business_date: _BusinessDate = Field(alias="businessDate")
    rows: tuple[SectorScannerRow, ...]

    @model_validator(mode="after")
    def validate_rows(self) -> SectorScannerResponse:
        symbols: set[str] = set()
        for row in self.rows:
            if row.symbol in symbols:
                raise ValueError("Scanner symbols must be unique")
            symbols.add(row.symbol)
            if row.pin is None:
                continue
            if row.state == ScannerState.STALE:
                if row.pin.business_date >= self.business_date:
                    raise ValueError(
                        "STALE pin must precede the requested business date"
                    )
            elif row.pin.business_date != self.business_date:
                raise ValueError("READY and VALID_EMPTY require an exact business date")
        return self


class SectorChartBar(_ContractModel):
    date: _BusinessDate
    open: _Price
    high: _Price
    low: _Price
    close: _Price

    @model_validator(mode="after")
    def validate_ohlc(self) -> SectorChartBar:
        if (
            not self.low
            <= min(self.open, self.close)
            <= max(self.open, self.close)
            <= self.high
        ):
            raise ValueError("OHLC prices must agree with the high and low")
        return self


class SectorChartResponse(_ContractModel):
    pin: AnalysisPin
    price_unit: _Text = Field(alias="priceUnit")
    bars: tuple[SectorChartBar, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_bar_dates(self) -> SectorChartResponse:
        dates = tuple(bar.date for bar in self.bars)
        if dates != tuple(sorted(set(dates))) or dates[-1] != self.pin.business_date:
            raise ValueError(
                "Chart bars must have unique ordered dates through the pinned day"
            )
        return self


def validate_chart_pin(expected: AnalysisPin, chart: SectorChartResponse) -> None:
    """Reject a response that does not match the complete selection pin."""
    if chart.pin != expected:
        raise ValueError("Chart response pin does not match the selected scanner pin")
