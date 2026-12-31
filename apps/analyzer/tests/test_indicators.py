from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from py_common.config import SchedulerSettings, StockDataPaths
from py_common.messaging.atomic_work import atomic_work_id
from py_common.storage.exceptions import ManifestInvalidError
from py_common.storage.manifest import ColumnMetadata, DatasetManifest
from py_common.storage.parquet import ParquetWriteResult

from app.calculations import indicators as indicator_calculations
from app.calculations.indicators import calculate_supported_indicators
from app.indicators.handler import IndicatorJobHandler
from app.indicators.kafka import IndicatorKafkaService
from app.indicators.messages import IndicatorJobMessage
from app.settings import AppSettings
from main import app


def _job_payload(**overrides):
    payload = {
        "jobDefinitionId": "job-definition-id",
        "executionId": "execution-id",
        "parentExecutionId": "parent-execution-id",
        "source": "ANALYZER",
        "workType": "SYMBOL",
        "workKey": "HOSE-HPG",
        "indicatorSource": "ad_close",
        "symbolKey": "HOSE-HPG",
        "timeframe": "1d",
        "indicators": ["MA20", "MA50", "RSI14", "MACD", "ICHIMOKU"],
        "metadata": {"source": "test"},
    }
    payload.update(overrides)
    return payload


def _eod_frame(rows: int = 60) -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=rows, freq="D")
    return pd.DataFrame(
        {
            "date": dates,
            "ad_open": range(1, rows + 1),
            "ad_high": range(2, rows + 2),
            "ad_low": range(0, rows),
            "ad_close": range(1, rows + 1),
            "nm_volume": range(100, 100 + rows),
        }
    )


def _replay_payload(business_date: date, data_version: str | None = None):
    parameters = {
        "indicatorSource": "ad_close",
        "indicators": ["ICHIMOKU", "MA20", "MA50", "MACD", "RSI14"],
        "source": "ANALYZER",
        "timeframe": "1d",
    }
    return _job_payload(
        jobType="SYNC_INDICATORS",
        businessDate=business_date.isoformat(),
        parameters=parameters,
        atomicWorkId=atomic_work_id(
            "SYNC_INDICATORS", "SYMBOL", "HOSE-HPG", business_date, parameters
        ),
        metadata={
            "approvedInputs": [
                {
                    "dataset": "eod",
                    "partition": {"exchange": "hose", "code": "hpg"},
                    "dataVersion": data_version or _eod_manifest().dataVersion,
                }
            ]
        },
    )


def _eod_manifest(
    *,
    data_version: str = f"sha256:{'a' * 64}",
    status: str = "READY",
) -> DatasetManifest:
    return DatasetManifest(
        version=1,
        dataset="eod",
        partition={"exchange": "hose", "code": "hpg"},
        status=status,
        path="canonical/eod/hose/hpg-version.parquet",
        dataVersion=data_version,
        objectCount=1,
        totalBytes=1_024,
        rowCount=60,
        columnCount=1,
        columns=[ColumnMetadata(name="date", type="TIMESTAMP", nullable=False)],
        schemaVersion=1,
        schemaHash=f"sha256:{'b' * 64}",
        generatedAt="2026-08-22T00:00:00+00:00",
    )


def _indicator_settings() -> AppSettings:
    return AppSettings(
        indicator_kafka_enabled=False,
        stock_data_paths=StockDataPaths(
            symbols_base="symbols/",
            symbols_pattern="{exchange}.parquet",
            eod_base="eod/",
            eod_pattern="{exchange}/{code}.parquet",
            indicators_base="indicators/",
            indicators_pattern="{source}/{timeframe}/{exchange}/{code}.parquet",
        ),
    )


def _indicator_handler(
    manifest: DatasetManifest | None = None,
) -> tuple[IndicatorJobHandler, AsyncMock, AsyncMock]:
    parquet_storage = AsyncMock()
    parquet_storage.read_dataframe.return_value = _eod_frame()
    parquet_storage.write_dataframe.return_value = ParquetWriteResult(
        object_name="indicators/ad_close/1d/hose/hpg.parquet",
        checksum=f"sha256:{'c' * 64}",
        total_bytes=2_048,
    )
    metadata_reader = AsyncMock()
    metadata_reader.read.return_value = SimpleNamespace(
        resolve=lambda dataset, partition: manifest or _eod_manifest()
    )
    handler = IndicatorJobHandler(
        _indicator_settings(), parquet_storage, metadata_reader
    )
    return handler, parquet_storage, metadata_reader


def test_indicator_job_message_validates_supported_indicator_subset():
    message = IndicatorJobMessage.model_validate(
        _job_payload(indicators=["ma20", "macd"])
    )

    assert message.timeframe == "1d"
    assert message.indicators == ["MA20", "MACD"]
    assert message.parse_symbol_key() == ("HOSE", "HPG")


@pytest.mark.anyio
@pytest.mark.parametrize("enabled", [True, False])
async def test_indicator_worker_passes_snapshot_identity_only_when_enabled(enabled):
    from py_common.storage.output_snapshots import OutputSnapshotIdentity

    handler, parquet, _ = _indicator_handler()
    handler._settings.output_snapshots_enabled = enabled
    await handler.handle(_job_payload())
    options = parquet.write_dataframe.await_args.kwargs
    assert options == (
        {
            "snapshot_identity": OutputSnapshotIdentity(
                "indicators",
                {
                    "source": "ad_close",
                    "timeframe": "1d",
                    "exchange": "hose",
                    "code": "hpg",
                },
            )
        }
        if enabled
        else {}
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"timeframe": "1h"},
        {"indicators": []},
        {"indicators": ["MA20", "UNKNOWN"]},
    ],
)
def test_indicator_job_message_rejects_unsupported_contracts(overrides):
    with pytest.raises(ValueError):
        IndicatorJobMessage.model_validate(_job_payload(**overrides))


def test_indicator_job_message_rejects_malformed_symbol_key():
    message = IndicatorJobMessage.model_validate(_job_payload(symbolKey="HPG"))

    with pytest.raises(ValueError, match="symbolKey"):
        message.parse_symbol_key()


def test_calculate_supported_indicators_returns_requested_indicator_columns():
    result = calculate_supported_indicators(
        _eod_frame(),
        "ad_close",
        ["MA20", "MACD"],
        SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
    )

    assert list(result.columns) == [
        "date",
        "ma20",
        "ma20_calculated_at",
        "macd",
        "macd_signal",
        "macd_hist",
        "macd_calculated_at",
    ]
    assert len(result) == 60
    assert str(result["ma20_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert str(result["macd_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert result["ma20"].iloc[18] != result["ma20"].iloc[18]
    assert result["ma20"].iloc[19] == pytest.approx(10.5)
    assert "ma50" not in result.columns
    assert "rsi14" not in result.columns


def test_calculate_supported_indicators_returns_full_series_columns():
    result = calculate_supported_indicators(
        _eod_frame(),
        "ad_close",
        ["MA20", "MA50", "RSI14", "MACD", "ICHIMOKU"],
        SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
    )

    assert list(result.columns) == [
        "date",
        "ma20",
        "ma20_calculated_at",
        "ma50",
        "ma50_calculated_at",
        "rsi14",
        "rsi14_calculated_at",
        "macd",
        "macd_signal",
        "macd_hist",
        "macd_calculated_at",
        "ichimoku_tenkan",
        "ichimoku_kijun",
        "ichimoku_span_a",
        "ichimoku_span_b",
        "ichimoku_chikou",
        "ichimoku_calculated_at",
    ]
    assert len(result) == 60
    assert str(result["ma20_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert str(result["ma50_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert str(result["rsi14_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert str(result["macd_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert str(result["ichimoku_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert result["ma20_calculated_at"].equals(result["ma50_calculated_at"])
    assert result["ma20_calculated_at"].equals(result["rsi14_calculated_at"])
    assert result["ma20_calculated_at"].equals(result["macd_calculated_at"])
    assert result["ma20_calculated_at"].equals(result["ichimoku_calculated_at"])
    assert result["ma20"].iloc[18] != result["ma20"].iloc[18]
    assert result["ma20"].iloc[19] == pytest.approx(10.5)
    assert result["ma50"].iloc[49] == pytest.approx(25.5)
    assert result["ichimoku_tenkan"].iloc[7] != result["ichimoku_tenkan"].iloc[7]
    assert result["ichimoku_tenkan"].iloc[8] == pytest.approx(5.0)


@pytest.mark.parametrize("rows, macd_values", [(25, 0), (26, 1)])
def test_macd_warmup_preserves_output_shape(rows, macd_values):
    result = calculate_supported_indicators(
        _eod_frame(rows), "ad_close", ["MACD"], _indicator_settings().scheduler
    )

    assert len(result) == rows
    assert result["macd"].notna().sum() == macd_values
    assert result["macd_signal"].isna().all()
    assert result["macd_hist"].isna().all()


@pytest.mark.anyio
@pytest.mark.parametrize("cutoff", [54, 85])
async def test_indicator_day_replay_matches_causal_columns_of_full_history(cutoff):
    handler, storage, _ = _indicator_handler()
    frame = _eod_frame(120)
    frame["date"] = pd.bdate_range("2026-01-01", periods=len(frame))
    frame["ad_close"] += (frame.index % 7) * 3
    dates = frame["date"]
    business_date = dates.iloc[cutoff].date()
    storage.read_bound_dataframe.return_value = frame
    storage.read_optional_dataframe.return_value = None
    payload = _replay_payload(business_date)

    assert await handler.handle(payload) == 1
    written_frame = storage.write_dataframe.await_args.args[1]
    row = written_frame.iloc[0]
    full = calculate_supported_indicators(
        frame,
        payload["indicatorSource"],
        payload["indicators"],
        _indicator_settings().scheduler,
    ).iloc[cutoff]

    assert pd.Timestamp(row["date"]).date() == business_date
    assert row["eod_data_version"] == _eod_manifest().dataVersion
    expected_ma20 = frame["ad_close"].iloc[cutoff - 19 : cutoff + 1].mean()
    assert row["ma20"] == pytest.approx(expected_ma20)
    for column in (
        "ma20",
        "ma50",
        "rsi14",
        "macd",
        "macd_signal",
        "macd_hist",
        "ichimoku_tenkan",
        "ichimoku_kijun",
        "ichimoku_span_a",
        "ichimoku_span_b",
    ):
        if pd.isna(full[column]):
            assert pd.isna(row[column])
        else:
            assert row[column] == pytest.approx(full[column], rel=1e-12, abs=1e-12)
    # The chart-shifted Chikou is unavailable at the cutoff. Reading its
    # full-history value here would allow a backfill to see a future close.
    assert pd.isna(row["ichimoku_chikou"])
    assert full["ichimoku_chikou"] == frame["ad_close"].iloc[cutoff + 26]


@pytest.mark.parametrize(
    "rows", [13, 14, 15, 19, 20, 25, 26, 33, 34, 49, 50, 51, 52, 77, 78]
)
def test_replay_warmup_on_unit_slope(rows):
    row = calculate_supported_indicators(
        _eod_frame(rows),
        "ad_close",
        _job_payload()["indicators"],
        _indicator_settings().scheduler,
    ).iloc[-1]
    # Linear prices make the EMA spread constant and every daily gain positive.
    # Ichimoku requires a 52-row input before the library returns any lines.
    expected = {
        "ma20": (20, rows - 9.5),
        "ma50": (50, rows - 24.5),
        # The pinned RMA seeds at index 13, skipping the initial null diff.
        "rsi14": (14, 100),
        "macd": (26, 7),
        "macd_signal": (34, 7),
        "macd_hist": (34, 0),
        "ichimoku_tenkan": (52, rows - 4),
        "ichimoku_kijun": (52, rows - 12.5),
        "ichimoku_span_a": (52, rows - 26 - 8.25),
        "ichimoku_span_b": (78, rows - 26 - 25.5),
    }
    for column, (first, value) in expected.items():
        if rows < first:
            assert pd.isna(row[column]), column
        else:
            assert row[column] == pytest.approx(value, abs=1e-12), column
    assert pd.isna(row["ichimoku_chikou"])


@pytest.mark.parametrize("same_symbol", [False, True])
def test_pinned_parquet_replay_cohorts(same_symbol):
    """Compare independent daily files and repeated rewrites on disposable bytes."""
    from hashlib import sha256
    from time import perf_counter

    from py_common.storage.atomic_work import cutoff_frame, day_rows
    from py_common.storage.parquet import ParquetCodec

    scheduler = _indicator_settings().scheduler
    indicators = _job_payload()["indicators"]
    cutoffs = [13, 14, 19, 20, 25, 26, 33, 34, 49, 50, 51, 52, 77, 78, 91, 120]
    inputs = {}
    outputs = {}
    times = []
    compute = []
    read_bytes = written_bytes = written_rows = read_rows = 0
    sessions = pd.bdate_range("2026-01-01", periods=120)
    for index in range(1 if same_symbol else len(cutoffs)):
        data = _eod_frame(120)
        data["date"] = sessions
        for column in ["ad_open", "ad_high", "ad_low", "ad_close"]:
            data[column] += (data.index % 7) * 3 + index
        inputs[index] = ParquetCodec.encode(data)
    versions = {
        key: "sha256:" + sha256(payload).hexdigest() for key, payload in inputs.items()
    }
    for index, cutoff in enumerate(cutoffs):
        key = 0 if same_symbol else index
        start = perf_counter()
        frame = ParquetCodec.decode(inputs[key])
        read_rows += len(frame)
        read_bytes += len(inputs[key])
        day = sessions[cutoff - 1 if same_symbol else -1].date()
        prefix = cutoff_frame(frame, day, require_day=True)
        before = perf_counter()
        result = calculate_supported_indicators(
            prefix, "ad_close", indicators, scheduler
        )
        compute.append((perf_counter() - before) * 1000)
        row = day_rows(result, day)
        row["eod_data_version"] = versions[key]
        if key in outputs:
            read_bytes += len(outputs[key])
            history = ParquetCodec.decode(outputs[key])
            read_rows += len(history)
            row = pd.concat([history, row], ignore_index=True)
        outputs[key] = ParquetCodec.encode(row)
        written_bytes += len(outputs[key])
        written_rows += len(row)
        times.append((perf_counter() - start) * 1000)
    print(
        f"Replay {same_symbol=} {read_bytes=} {written_bytes=}",
        f"{read_rows=} {written_rows=}",
        "elapsed/compute p50,p95 ms",
        [pd.Series(v).quantile([0.5, 0.95]).tolist() for v in (times, compute)],
    )
    if not same_symbol:
        assert len(outputs) == len(cutoffs)
        assert written_rows == len(cutoffs)
        return

    # Offline prototype only. Full history reveals future Chikou and exposes
    # Ichimoku before the minimum input length of the point-in-time library.
    full = calculate_supported_indicators(
        ParquetCodec.decode(inputs[0]), "ad_close", indicators, scheduler
    )
    grouped = full.iloc[[n - 1 for n in cutoffs]].reset_index(drop=True)
    grouped["eod_data_version"] = versions[0]
    grouped["ichimoku_chikou"] = float("nan")
    cloud = [c for c in grouped if c.startswith("ichimoku_") and not c.endswith("_at")]
    grouped.loc[[n < 52 for n in cutoffs], cloud] = float("nan")
    encoded = ParquetCodec.encode(grouped)
    print(f"Grouped read={len(inputs[0])} written={len(encoded)} rows={len(grouped)}")
    assert len(encoded) < written_bytes
    baseline = ParquetCodec.decode(outputs[0])
    candidate = ParquetCodec.decode(encoded)
    assert candidate["date"].tolist() == baseline["date"].tolist()
    assert candidate["eod_data_version"].equals(baseline["eod_data_version"])
    for column in candidate.columns:
        if column not in {"date", "eod_data_version"} and not column.endswith("_at"):
            pd.testing.assert_series_equal(
                candidate[column].astype(float),
                baseline[column].astype(float),
                rtol=1e-12,
                atol=1e-12,
            )


@pytest.mark.anyio
async def test_indicator_replay_rejects_missing_exact_business_date():
    handler, storage, _ = _indicator_handler()
    frame = _eod_frame()
    frame["date"] = pd.bdate_range("2026-01-01", periods=len(frame))
    business_date = frame["date"].iloc[40].date()
    storage.read_bound_dataframe.return_value = frame.drop(index=40)

    with pytest.raises(ValueError, match="INPUT_DATE_NOT_COVERED"):
        await handler.handle(_replay_payload(business_date))

    storage.write_dataframe.assert_not_awaited()


@pytest.mark.anyio
async def test_indicator_replay_only_replaces_the_requested_day_after_eod_correction():
    original_version = _eod_manifest().dataVersion
    corrected_version = f"sha256:{'d' * 64}"
    handler, storage, reader = _indicator_handler()
    frame = _eod_frame(65)
    frame["date"] = pd.bdate_range("2026-01-01", periods=len(frame))
    day = frame["date"].iloc[59].date()
    next_day = frame["date"].iloc[60].date()
    storage.read_bound_dataframe.return_value = frame
    storage.read_optional_dataframe.return_value = None

    await handler.handle(_replay_payload(day))
    initial = storage.write_dataframe.await_args.args[1]
    storage.read_optional_dataframe.return_value = initial
    await handler.handle(_replay_payload(next_day))
    initial = storage.write_dataframe.await_args.args[1]
    storage.read_optional_dataframe.return_value = initial
    await handler.handle(_replay_payload(day))
    repeat = storage.write_dataframe.await_args.args[1]

    columns = ["date", "ma20", "macd", "eod_data_version"]
    pd.testing.assert_frame_equal(
        repeat[columns].reset_index(drop=True), initial[columns].reset_index(drop=True)
    )

    corrected = frame.copy()
    corrected.loc[56, "ad_close"] += 20
    reader.read.return_value = SimpleNamespace(
        resolve=lambda *_: _eod_manifest(data_version=corrected_version)
    )
    storage.read_bound_dataframe.return_value = corrected
    storage.read_optional_dataframe.return_value = repeat
    await handler.handle(_replay_payload(day, corrected_version))
    replay = storage.write_dataframe.await_args.args[1].reset_index(drop=True)

    assert replay["date"].dt.date.tolist() == [day, next_day]
    assert replay["eod_data_version"].tolist() == [corrected_version, original_version]
    assert replay.loc[0, "ma20"] == pytest.approx(initial.iloc[0]["ma20"] + 1)
    assert replay.loc[0, "macd"] != pytest.approx(initial.iloc[0]["macd"])
    pd.testing.assert_series_equal(replay.iloc[1], initial.iloc[1], check_names=False)


@pytest.mark.anyio
async def test_indicator_handler_resolves_global_metadata_and_persists_lineage():
    eod_version = f"sha256:{'d' * 64}"
    handler, parquet_storage, metadata_reader = _indicator_handler(
        _eod_manifest(data_version=eod_version)
    )

    records = await handler.handle(_job_payload())

    assert records == 60
    metadata_reader.read.assert_awaited_once()
    parquet_storage.read_dataframe.assert_awaited_once_with(
        "canonical/eod/hose/hpg-version.parquet"
    )
    written_path, written_frame = parquet_storage.write_dataframe.await_args.args
    assert written_path == "indicators/ad_close/1d/hose/hpg.parquet"
    assert len(written_frame) == 60
    assert set(written_frame["eod_data_version"]) == {eod_version}


@pytest.mark.anyio
async def test_indicator_handler_missing_global_partition_prevents_write():
    handler, parquet_storage, metadata_reader = _indicator_handler()
    metadata_reader.read.return_value = SimpleNamespace(resolve=lambda *_args: None)

    with pytest.raises(ManifestInvalidError, match="must be READY"):
        await handler.handle(_job_payload())

    parquet_storage.read_dataframe.assert_not_awaited()
    parquet_storage.write_dataframe.assert_not_awaited()


@pytest.mark.anyio
async def test_indicator_handler_metadata_read_failure_prevents_write():
    handler, parquet_storage, metadata_reader = _indicator_handler()
    metadata_reader.read.side_effect = ManifestInvalidError(
        "Invalid global metadata JSON"
    )

    with pytest.raises(ManifestInvalidError, match="Invalid global metadata JSON"):
        await handler.handle(_job_payload())

    parquet_storage.write_dataframe.assert_not_awaited()


@pytest.mark.anyio
async def test_indicator_handler_changed_eod_version_changes_persisted_lineage():
    versions = []
    for character in ("d", "e"):
        handler, parquet_storage, _ = _indicator_handler(
            _eod_manifest(data_version=f"sha256:{character * 64}")
        )
        await handler.handle(_job_payload())
        versions.append(
            parquet_storage.write_dataframe.await_args.args[1]["eod_data_version"].iloc[
                0
            ]
        )

    assert versions[0] != versions[1]


@pytest.mark.anyio
async def test_indicator_legacy_path_adapter_preserves_source_and_input_lineage():
    handler, storage, _ = _indicator_handler()

    class LegacyPaths:
        indicators_base = "indicators/"

        def indicators(self, timeframe, exchange, code):
            return f"indicators/{timeframe}/{exchange}/{code}.parquet"

        def _normalize_path_part(self, value, field):
            return value.strip().lower()

    handler._settings = SimpleNamespace(
        stock_data_paths=LegacyPaths(), scheduler=SchedulerSettings()
    )
    assert await handler.handle(_job_payload()) == 60
    path, frame = storage.write_dataframe.await_args.args
    assert path == "indicators/ad_close/1d/hose/hpg.parquet"
    assert set(frame["eod_data_version"]) == {_eod_manifest().dataVersion}


@pytest.mark.anyio
async def test_indicator_path_configuration_error_is_not_retried_as_legacy():
    handler, storage, _ = _indicator_handler()
    paths = SimpleNamespace(indicators=AsyncMock())

    def invalid_path(*args):
        raise TypeError("invalid indicator path configuration")

    paths.indicators = invalid_path
    handler._settings = SimpleNamespace(stock_data_paths=paths)
    with pytest.raises(TypeError, match="invalid indicator path configuration"):
        await handler.handle(_job_payload())
    storage.read_dataframe.assert_not_awaited()
    storage.read_bound_dataframe.assert_not_awaited()
    storage.write_dataframe.assert_not_awaited()


def test_calculate_ichimoku_keeps_shape_and_omni_schema_for_short_series():
    result = calculate_supported_indicators(
        _eod_frame(rows=40),
        "ad_close",
        ["ICHIMOKU"],
        SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
    )

    assert list(result.columns) == [
        "date",
        "ichimoku_tenkan",
        "ichimoku_kijun",
        "ichimoku_span_a",
        "ichimoku_span_b",
        "ichimoku_chikou",
        "ichimoku_calculated_at",
    ]
    assert len(result) == 40
    assert result["ichimoku_span_b"].isna().all()
    assert str(result["ichimoku_calculated_at"].dt.tz) == "Asia/Ho_Chi_Minh"


def test_calculate_ichimoku_sorts_and_deduplicates_by_date():
    frame = pd.concat([_eod_frame(rows=60).iloc[::-1], _eod_frame(rows=1)])

    result = calculate_supported_indicators(
        frame,
        "ad_close",
        ["ICHIMOKU"],
        SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
    )

    assert len(result) == 60
    assert result["date"].is_monotonic_increasing
    assert result["date"].is_unique


def test_calculate_ichimoku_requires_ohlc_columns():
    frame = _eod_frame().drop(columns=["ad_high"])

    with pytest.raises(ValueError, match="ad_high"):
        calculate_supported_indicators(
            frame,
            "ad_close",
            ["ICHIMOKU"],
            SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
        )


def test_calculate_ichimoku_shift_matches_pandas_ta_visible_output():
    result = calculate_supported_indicators(
        _eod_frame(rows=80),
        "ad_close",
        ["ICHIMOKU"],
        SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
    )

    assert len(result) == 80
    assert result["ichimoku_span_a"].iloc[77] == pytest.approx(43.75)
    assert result["ichimoku_span_b"].iloc[77] == pytest.approx(26.5)
    assert result["ichimoku_chikou"].iloc[0] == pytest.approx(27.0)
    assert result["ichimoku_chikou"].iloc[53] == pytest.approx(80.0)
    assert result["ichimoku_chikou"].iloc[54:].isna().all()


def test_calculate_supported_indicators_requires_scheduler():
    with pytest.raises(ValueError, match="Scheduler settings are required"):
        calculate_supported_indicators(
            _eod_frame(),
            "ad_close",
            ["MA20"],
        )


def test_calculate_ichimoku_validates_library_output_columns(monkeypatch):
    def fake_ichimoku(*args, **kwargs):
        return pd.DataFrame({"ISA_9": [1.0] * 60}), pd.DataFrame()

    monkeypatch.setattr(indicator_calculations.ta, "ichimoku", fake_ichimoku)

    with pytest.raises(ValueError) as exc_info:
        calculate_supported_indicators(
            _eod_frame(),
            "ad_close",
            ["ICHIMOKU"],
            SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
        )

    message = str(exc_info.value)
    for column in ["ICS_26", "IKS_26", "ISB_26", "ITS_9"]:
        assert column in message


def test_calculate_ichimoku_ignores_future_cloud(monkeypatch):
    visible = pd.DataFrame(
        {
            "ISA_9": [1.0] * 60,
            "ISB_26": [2.0] * 60,
            "ITS_9": [3.0] * 60,
            "IKS_26": [4.0] * 60,
            "ICS_26": [5.0] * 60,
        }
    )
    future_cloud = pd.DataFrame({"ISA_9": [999.0] * 26, "ISB_26": [999.0] * 26})

    def fake_ichimoku(*args, **kwargs):
        return visible, future_cloud

    monkeypatch.setattr(indicator_calculations.ta, "ichimoku", fake_ichimoku)

    result = calculate_supported_indicators(
        _eod_frame(),
        "ad_close",
        ["ICHIMOKU"],
        SchedulerSettings(zone="Asia/Ho_Chi_Minh"),
    )

    assert len(result) == 60
    assert result["ichimoku_span_a"].eq(1.0).all()
    assert result["ichimoku_span_b"].eq(2.0).all()
    assert 999.0 not in result["ichimoku_span_a"].to_list()
    assert 999.0 not in result["ichimoku_span_b"].to_list()


def test_sync_indicators_api_processes_payload_directly():
    handler = AsyncMock()
    handler.handle.return_value = 60
    client = TestClient(app, raise_server_exceptions=False)
    client.app.state.indicator_handler = handler

    response = client.post("/v1/indicators/sync", json=_job_payload())

    assert response.status_code == 200
    assert response.json() == {
        "accepted": True,
        "symbolKey": "HOSE-HPG",
        "indicatorSource": "ad_close",
        "timeframe": "1d",
        "recordsProcessed": 60,
    }
    handler.handle.assert_awaited_once_with(_job_payload())


def test_sync_indicators_api_rejects_invalid_payload():
    handler = AsyncMock()
    client = TestClient(app, raise_server_exceptions=False)
    client.app.state.indicator_handler = handler

    response = client.post(
        "/v1/indicators/sync",
        json=_job_payload(indicators=["UNKNOWN"]),
    )

    assert response.status_code == 422
    handler.handle.assert_not_awaited()


@pytest.mark.anyio
async def test_indicator_kafka_service_publishes_success_status():
    settings = AppSettings(indicator_kafka_enabled=False)
    handler = AsyncMock()
    handler.handle.return_value = 60
    service = IndicatorKafkaService(settings, handler)
    producer = AsyncMock()
    service._producer = producer

    status = await service.process_payload(_job_payload())

    assert status.status == "SUCCESS"
    assert status.records_processed == 60
    producer.send_and_wait.assert_awaited_once()
    topic, value = producer.send_and_wait.await_args.args
    assert topic == "topic-sync-job-status"
    assert b'"recordsProcessed":60' in value


@pytest.mark.anyio
async def test_indicator_kafka_service_skips_invalid_json_without_status():
    settings = AppSettings(indicator_kafka_enabled=False)
    handler = AsyncMock()
    service = IndicatorKafkaService(settings, handler)
    producer = AsyncMock()
    service._producer = producer

    status = await service.process_payload("not-json")

    assert status is None
    producer.send_and_wait.assert_not_awaited()


@pytest.mark.parametrize(
    ("contract", "expected"),
    [
        (None, None),
        ({"protocol": "WORKER_COMPLETION_V1", "storagePolicy": "CANONICAL"}, None),
        ({"protocol": "legacy", "storagePolicy": "VERSIONED"}, None),
        (
            {"protocol": "WORKER_COMPLETION_V1", "storagePolicy": "VERSIONED"},
            "indicators/ad_close/1d/hose/hpg.parquet",
        ),
    ],
)
def test_indicator_parallel_route_only_uses_versioned_completion(contract, expected):
    handler, _, _ = _indicator_handler()
    service = IndicatorKafkaService(AppSettings(indicator_kafka_concurrency=2), handler)
    raw = _job_payload()
    if contract is not None:
        raw["metadata"] = {"outputCompletion": contract}
    assert service._versioned_output_path(SimpleNamespace(value=raw)) == expected
    malformed = SimpleNamespace(value=b"invalid-json")
    assert service._versioned_output_path(malformed) is None


@pytest.mark.parametrize("width", [1, 2])
@pytest.mark.anyio
async def test_indicator_worker_selects_loop_and_registers_rebalance_listener(
    width, monkeypatch
):
    from py_common.kafka import JobStatusKafkaService

    consumer = Mock()
    default_loop = AsyncMock()
    parallel_loop = AsyncMock()
    create_consumer = Mock(return_value=consumer)
    monkeypatch.setattr(JobStatusKafkaService, "_create_consumer", create_consumer)
    monkeypatch.setattr(JobStatusKafkaService, "_consume_loop", default_loop)
    monkeypatch.setattr("app.indicators.kafka.consume_indicator_batches", parallel_loop)
    settings = AppSettings(indicator_kafka_concurrency=width)
    service = IndicatorKafkaService(settings, Mock())
    service._consumer = service._create_consumer()
    await service._consume_loop()
    if width == 1:
        default_loop.assert_awaited_once()
        parallel_loop.assert_not_called()
        consumer.subscribe.assert_not_called()
    else:
        default_loop.assert_not_called()
        consumer.subscribe.assert_called_once_with(
            [service._input_topic], listener=service._assignment
        )
        parallel_loop.assert_awaited_once_with(
            consumer,
            service._assignment,
            2,
            service._versioned_output_path,
            service._process_record,
        )
