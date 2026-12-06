from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class QueryState(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"


class DatasetRef(BaseModel):
    dataset: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    partition: dict[str, str] = Field(default_factory=dict)
    alias: str | None = Field(default=None, pattern=r"^[a-z_][a-z0-9_]*$")
    data_version: str | None = Field(
        default=None,
        alias="dataVersion",
        pattern=r"^sha256:[0-9a-f]{64}$",
    )

    @field_validator("partition")
    @classmethod
    def validate_partition(cls, value: dict[str, str]) -> dict[str, str]:
        for key, item in value.items():
            if not key or not item or "/" in key or "/" in item or ".." in (key, item):
                raise ValueError("partition keys and values must be path-safe")
        return dict(sorted(value.items()))

    @property
    def view_name(self) -> str:
        return self.alias or self.dataset.replace("-", "_").replace(".", "_")


class QueryRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=100_000)
    datasets: list[DatasetRef] = Field(min_length=1, max_length=20)
    parameters: dict[str, Any] = Field(default_factory=dict)
    row_limit: int | None = Field(default=None, alias="rowLimit", ge=1, le=5000)

    @model_validator(mode="after")
    def aliases_are_unique(self) -> QueryRequest:
        aliases = [item.view_name for item in self.datasets]
        if len(aliases) != len(set(aliases)):
            raise ValueError("dataset aliases must be unique")
        return self


class QueryAccepted(BaseModel):
    query_id: str = Field(alias="queryId")
    state: QueryState


class QueryStatusResponse(BaseModel):
    query_id: str = Field(alias="queryId")
    state: QueryState
    created_at: datetime = Field(alias="createdAt")
    started_at: datetime | None = Field(default=None, alias="startedAt")
    completed_at: datetime | None = Field(default=None, alias="completedAt")
    duration_ms: int | None = Field(default=None, alias="durationMs")
    row_count: int | None = Field(default=None, alias="rowCount")
    truncated: bool = False
    data_versions: dict[str, str] = Field(default_factory=dict, alias="dataVersions")
    error: str | None = None


class JsonQueryResult(BaseModel):
    query_id: str = Field(alias="queryId")
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int = Field(alias="rowCount")
    truncated: bool
    data_versions: dict[str, str] = Field(alias="dataVersions")


class DashboardFreshnessItem(BaseModel):
    dataset: str
    status: str
    generated_at: datetime | None = Field(default=None, alias="generatedAt")
    effective_data_date: str | None = Field(default=None, alias="effectiveDataDate")
    data_version: str | None = Field(default=None, alias="dataVersion")
    partition_count: int | None = Field(default=None, alias="partitionCount")


class DashboardFreshnessResponse(BaseModel):
    generated_at: datetime = Field(alias="generatedAt")
    datasets: list[DashboardFreshnessItem]


class MarketBreadthPayload(BaseModel):
    advancing: int
    declining: int
    unchanged: int
    total: int = Field(
        description="EOD rows returned, including rows without comparable prices"
    )


class MarketBreadthResponse(BaseModel):
    effective_data_date: str = Field(alias="effectiveDataDate")
    generated_at: datetime = Field(alias="generatedAt")
    data_versions: dict[str, str] = Field(alias="dataVersions")
    truncated: bool
    metrics: MarketBreadthPayload


class TopMoverRow(BaseModel):
    code: str
    close: float
    previous_close: float = Field(alias="previousClose")
    change_percent: float = Field(alias="changePercent")


class TopMoversResponse(BaseModel):
    effective_data_date: str = Field(alias="effectiveDataDate")
    generated_at: datetime = Field(alias="generatedAt")
    data_versions: dict[str, str] = Field(alias="dataVersions")
    truncated: bool
    limit: int
    gainers: list[TopMoverRow]
    losers: list[TopMoverRow]


class IchimokuSignalRow(BaseModel):
    code: str
    signal_date: str = Field(alias="signalDate")
    signal: str
    price: float
    score: int
    reason_codes: list[str] = Field(alias="reasonCodes")


class IchimokuSignalsResponse(BaseModel):
    effective_data_date: str = Field(alias="effectiveDataDate")
    generated_at: datetime = Field(alias="generatedAt")
    data_versions: dict[str, str] = Field(alias="dataVersions")
    truncated: bool
    exchange: str
    limit: int
    signals: list[IchimokuSignalRow]


class SignalHistoryRow(BaseModel):
    code: str
    signal_date: str = Field(alias="signalDate")
    signal: str
    price: float
    score: float
    reason_codes: list[str] = Field(alias="reasonCodes")
    model_version: str | None = Field(default=None, alias="modelVersion")
    components: list[dict[str, Any]] | None = None
    actual_return_t5: float | None = Field(default=None, alias="actualReturnT5")
    actual_return_t10: float | None = Field(default=None, alias="actualReturnT10")
    actual_return_t15: float | None = Field(default=None, alias="actualReturnT15")
    actual_return_t20: float | None = Field(default=None, alias="actualReturnT20")


class SignalHistoryResponse(BaseModel):
    effective_data_date: str = Field(alias="effectiveDataDate")
    generated_at: datetime = Field(alias="generatedAt")
    data_versions: dict[str, str] = Field(alias="dataVersions")
    truncated: bool
    exchange: str
    strategy: str
    available_exchanges: list[str] = Field(alias="availableExchanges")
    symbol: str | None = None
    limit: int
    history: list[SignalHistoryRow]


ResultFormat = Literal["json", "arrow"]
