from __future__ import annotations

import hashlib
import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pandas as pd
import pytest
from py_common.messaging.atomic_work import atomic_work_id
from py_common.storage.exceptions import (
    ManifestInvalidError,
    StorageObjectNotFoundError,
)
from py_common.storage.parquet import ParquetWriteResult

from app.signals.evaluation_kafka import SignalEvaluationKafkaService
from app.signals.evaluator import SignalOutcomeEvaluator
from app.signals.handler import SignalJobHandler
from app.signals.intraday_confirmation import IntradayDataset, IntradayResolution
from app.signals.kafka import SignalKafkaService
from app.signals.messages import SignalEvaluationJobMessage, SignalJobMessage
from app.signals.storage import (
    SignalHistoryRepository,
    SignalOutcomeEvaluation,
    SignalTransition,
)
from app.signals.strategy import (
    CONFIRMED_TREND_EQUALS,
    CONFIRMED_TREND_EQUALS_MODEL_VERSION,
    CONFIRMED_TREND_EQUALS_V2_MODEL_VERSION,
    ICHIMOKU_V1,
    TREND_MOMENTUM_V1,
    MarketSignal,
    SignalComponent,
    SignalResult,
    calculate_confirmed_trend_equals,
    calculate_ichimoku_v1,
    calculate_trend_momentum_v1,
)


def _job_payload(**overrides):
    payload = {
        "jobDefinitionId": "job-definition-id",
        "executionId": "execution-id",
        "parentExecutionId": "parent-execution-id",
        "source": "ANALYZER",
        "workType": "SYMBOL",
        "workKey": "HOSE-HPG",
        "symbolKey": "HOSE-HPG",
        "timeframe": "1d",
        "strategy": "TREND_MOMENTUM_V1",
        "metadata": {"source": "test"},
    }
    payload.update(overrides)
    return payload


def _eod_frame() -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=60, freq="D")
    return pd.DataFrame(
        {
            "date": dates,
            "ad_close": [20.0] * 59 + [120.0],
        }
    )


def _indicator_frame() -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=60, freq="D")
    return pd.DataFrame(
        {
            "date": dates,
            "ma20": [20.0] * 59 + [105.0],
            "ma50": [20.0] * 59 + [100.0],
            "rsi14": [50.0] * 59 + [60.0],
            "macd": [0.0] * 59 + [2.0],
            "macd_signal": [0.0] * 59 + [1.0],
        }
    )


class FakeParquetStorage:
    def __init__(self, frames: dict[str, pd.DataFrame] | None = None) -> None:
        self.frames = frames or {}
        self.writes: dict[str, pd.DataFrame] = {}
        self.replacements: dict[str, pd.DataFrame] = {}
        self.fail_replace_paths: set[str] = set()

    async def read_dataframe(self, path: str) -> pd.DataFrame:
        if path not in self.frames:
            raise FileNotFoundError(path)
        return self.frames[path]

    async def read_bound_dataframe(self, dataset, manifest, approved_version):
        if manifest.dataVersion != approved_version:
            raise ManifestInvalidError(
                "Current metadata differs from approved input version"
            )
        return await self.read_dataframe(manifest.path)

    async def write_dataframe(self, path: str, frame: pd.DataFrame) -> None:
        self.writes[path] = frame
        self.frames[path] = frame

    async def replace_dataframe(
        self, path: str, frame: pd.DataFrame, **kwargs
    ) -> ParquetWriteResult:
        if path in self.fail_replace_paths:
            raise RuntimeError("replace failed")
        validate = kwargs.get("validate")
        if validate is not None:
            validate(frame)
        self.replacements[path] = frame
        self.frames[path] = frame
        payload = frame.to_json(date_format="iso").encode()
        return ParquetWriteResult(
            object_name=path,
            checksum=f"sha256:{hashlib.sha256(payload).hexdigest()}",
            total_bytes=len(payload),
        )


class FakePaths:
    def eod(self, exchange: str, code: str) -> str:
        return f"eod/{exchange.lower()}/{code.lower()}.parquet"

    def indicators(self, source: str, timeframe: str, exchange: str, code: str) -> str:
        return (
            f"indicators/{source}/{timeframe}/{exchange.lower()}/{code.lower()}.parquet"
        )

    def signal_history(
        self, strategy: str, timeframe: str, exchange: str, code: str | None = None
    ) -> str:
        return f"signals/{strategy.lower()}/{timeframe}/{exchange.lower()}.parquet"

    def signal_current(
        self, strategy: str, timeframe: str, exchange: str, code: str | None = None
    ) -> str:
        if code is None:
            return f"signals/{strategy.lower()}/{timeframe}/{exchange.lower()}.parquet"
        return (
            f"signals/{strategy.lower()}/{timeframe}/"
            f"{exchange.lower()}/{code.lower()}.parquet"
        )


class FakeSettings:
    stock_data_paths = FakePaths()
    topic_sync_signals = "topic-sync-signals"
    topic_signal_notifications = "topic-signal-notifications"
    topic_evaluate_signals = "topic-evaluate-signals"
    sync_job_status_topic = "topic-sync-job-status"

    class kafka:
        bootstrap_servers = "localhost:9092"


@pytest.mark.anyio
@pytest.mark.parametrize("enabled", [True, False])
async def test_signal_repository_snapshots_use_the_full_logical_partition(enabled):
    from py_common.storage.output_snapshots import OutputSnapshotIdentity

    class CapturingStorage(FakeParquetStorage):
        seen = None

        async def replace_dataframe(self, path, frame, **kwargs):
            self.seen = kwargs.get("snapshot_identity")
            return await super().replace_dataframe(path, frame, **kwargs)

    storage = CapturingStorage()
    repository = SignalHistoryRepository(storage, snapshots_enabled=enabled)
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    result = calculate_trend_momentum_v1(_eod_frame(), _indicator_frame())
    await repository.persist_transition(
        path, path, "HOSE-HPG", "1d", result, exchange="HOSE"
    )
    assert storage.seen == (
        OutputSnapshotIdentity(
            "signals",
            {"strategy": "trend_momentum_v1", "timeframe": "1d", "exchange": "hose"},
        )
        if enabled
        else None
    )


@pytest.mark.anyio
async def test_signal_snapshot_rejects_mixed_partitions_before_storage_mutation():
    storage = FakeParquetStorage()
    repository = SignalHistoryRepository(storage, snapshots_enabled=True)
    mixed = pd.DataFrame(
        {
            "strategy": ["a", "b"],
            "timeframe": ["1d", "1d"],
            "exchange": ["HOSE", "HOSE"],
        }
    )
    with pytest.raises(ValueError, match="one complete logical partition"):
        await repository._replace_history("signals/a/1d/hose.parquet", mixed)
    assert not storage.replacements


class FakeMetadataReader:
    async def read(self):
        return self

    def resolve(self, dataset, partition):
        if dataset == "eod":
            path = f"eod/{partition['exchange']}/{partition['code']}.parquet"
            version = f"sha256:{'a' * 64}"
        else:
            path = (
                f"indicators/{partition['source']}/{partition['timeframe']}/"
                f"{partition['exchange']}/{partition['code']}.parquet"
            )
            version = f"sha256:{'b' * 64}"
        return type(
            "Partition",
            (),
            {"status": "READY", "path": path, "dataVersion": version},
        )()


class FakeHandler:
    def __init__(self, transition=None, exc: Exception | None = None) -> None:
        self.transition = transition
        self.exc = exc

    async def handle(self, payload):
        if self.exc:
            raise self.exc
        return self.transition


class FakeProducer:
    def __init__(self, fail_topics: set[str] | None = None) -> None:
        self.sent = []
        self.fail_topics = fail_topics or set()

    async def send_and_wait(self, topic, payload, key=None):
        if topic in self.fail_topics:
            raise RuntimeError(f"publish failed for {topic}")
        self.sent.append((topic, payload, key))
        return SimpleNamespace(topic=topic, partition=0, offset=len(self.sent) - 1)


async def _async(value):
    return value


@pytest.mark.anyio
@pytest.mark.parametrize(
    "strategy", [TREND_MOMENTUM_V1, ICHIMOKU_V1, CONFIRMED_TREND_EQUALS]
)
async def test_atomic_signal_with_stale_ready_eod_reports_error_without_outputs(
    strategy,
):
    """Reproduce the live CLI failure using a READY manifest with pre-target data."""
    day = date(2026, 10, 30)
    parameters = {"source": "ANALYZER", "timeframe": "1d", "strategy": strategy}
    raw = _job_payload(
        symbolKey="UPCOM-CLI",
        workKey="UPCOM-CLI",
        strategy=strategy,
        jobType="SYNC_SIGNALS",
        businessDate=day.isoformat(),
        parameters=parameters,
        atomicWorkId=atomic_work_id(
            "SYNC_SIGNALS", "SYMBOL", "UPCOM-CLI", day, parameters
        ),
        metadata={
            "approvedInputs": [
                {
                    "dataset": "eod",
                    "partition": {"exchange": "upcom", "code": "cli"},
                    "dataVersion": "sha256:" + "a" * 64,
                }
            ]
        },
    )
    storage = FakeParquetStorage(
        {
            "eod/upcom/cli.parquet": pd.DataFrame(
                {"date": pd.to_datetime(["2026-10-27"]), "ad_close": [10.0]}
            )
        }
    )
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader())
    service = SignalKafkaService(FakeSettings(), handler)
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(raw)

    assert status.status.value == "ERROR"
    assert "Input does not cover business date 2026-10-30" in status.error_message
    assert "INPUT_DATE_NOT_COVERED" in status.error_message
    assert status.execution_id == raw["executionId"]
    assert status.work_key == "UPCOM-CLI"
    assert storage.writes == {}
    assert storage.replacements == {}
    assert [topic for topic, _, _ in producer.sent] == ["topic-sync-job-status"]


def test_signal_job_message_validates_contract():
    message = SignalJobMessage.model_validate(
        _job_payload(strategy="trend_momentum_v1")
    )

    assert message.strategy == "TREND_MOMENTUM_V1"
    assert message.parse_symbol_key() == ("HOSE", "HPG")


@pytest.mark.parametrize(
    "payload",
    [
        _job_payload(symbolKey="HPG"),
        _job_payload(timeframe="1h"),
        _job_payload(strategy="UNKNOWN"),
    ],
)
def test_signal_job_message_rejects_invalid_contract(payload):
    with pytest.raises(ValueError):
        SignalJobMessage.model_validate(payload)


def test_calculate_trend_momentum_v1_returns_bullish_signal():
    result = calculate_trend_momentum_v1(_eod_frame(), _indicator_frame())

    assert result.signal == MarketSignal.BULLISH
    assert result.score == 5
    assert result.price == 120.0
    assert "PRICE_ABOVE_MA50" in result.reason_codes


def test_calculate_trend_momentum_v1_returns_no_decision_for_missing_ad_close():
    result = calculate_trend_momentum_v1(
        _eod_frame().drop(columns=["ad_close"]), _indicator_frame()
    )

    assert result.signal == MarketSignal.NO_DECISION
    assert "MISSING_EOD_COLUMN_AD_CLOSE" in result.reason_codes


def test_calculate_ichimoku_v1_returns_bullish_without_chikou_dependency():
    dates = pd.date_range("2026-01-01", periods=60, freq="D")
    indicators = pd.DataFrame(
        {
            "date": dates,
            "ichimoku_tenkan": [100.0] * 59 + [115.0],
            "ichimoku_kijun": [100.0] * 59 + [110.0],
            "ichimoku_span_a": [100.0] * 59 + [105.0],
            "ichimoku_span_b": [100.0] * 59 + [95.0],
        }
    )

    result = calculate_ichimoku_v1(_eod_frame(), indicators)

    assert result.strategy == ICHIMOKU_V1
    assert result.signal == MarketSignal.BULLISH
    assert result.score == 4
    assert result.reason_codes == [
        "PRICE_ABOVE_CLOUD",
        "TENKAN_ABOVE_KIJUN",
        "SPAN_A_ABOVE_SPAN_B",
        "SCORE_4",
    ]


def test_calculate_ichimoku_v1_returns_no_decision_for_missing_current_cloud():
    indicators = pd.DataFrame(
        {
            "date": [pd.Timestamp("2026-03-01")],
            "ichimoku_tenkan": [115.0],
            "ichimoku_kijun": [110.0],
            "ichimoku_span_a": [pd.NA],
            "ichimoku_span_b": [95.0],
        }
    )

    result = calculate_ichimoku_v1(_eod_frame(), indicators)

    assert result.signal == MarketSignal.NO_DECISION
    assert result.reason_codes == ["MISSING_VALUE_ICHIMOKU_SPAN_A"]


@pytest.mark.parametrize(
    ("trend_signal", "ichimoku_signal", "expected_signal", "expected_score"),
    [
        (MarketSignal.BULLISH, MarketSignal.BULLISH, MarketSignal.BULLISH, 1.0),
        (MarketSignal.BULLISH, MarketSignal.NEUTRAL, MarketSignal.BULLISH, 0.5),
        (MarketSignal.BULLISH, MarketSignal.BEARISH, MarketSignal.NEUTRAL, 0.0),
        (MarketSignal.NEUTRAL, MarketSignal.BULLISH, MarketSignal.BULLISH, 0.5),
        (MarketSignal.NEUTRAL, MarketSignal.NEUTRAL, MarketSignal.NEUTRAL, 0.0),
        (MarketSignal.NEUTRAL, MarketSignal.BEARISH, MarketSignal.BEARISH, -0.5),
        (MarketSignal.BEARISH, MarketSignal.BULLISH, MarketSignal.NEUTRAL, 0.0),
        (MarketSignal.BEARISH, MarketSignal.NEUTRAL, MarketSignal.BEARISH, -0.5),
        (MarketSignal.BEARISH, MarketSignal.BEARISH, MarketSignal.BEARISH, -1.0),
    ],
)
def test_calculate_confirmed_trend_equals_decision_matrix(
    trend_signal, ichimoku_signal, expected_signal, expected_score
):
    trend = SignalComponent(
        "HOSE-HPG",
        "1d",
        SignalResult(trend_signal, 120.0, "2026-03-01", ["TREND_REASON"], 4),
    )
    ichimoku = SignalComponent(
        "HOSE-HPG",
        "1d",
        SignalResult(
            ichimoku_signal,
            120.0,
            "2026-03-01",
            ["ICHIMOKU_REASON"],
            3,
            ICHIMOKU_V1,
        ),
    )

    result = calculate_confirmed_trend_equals(trend, ichimoku)

    assert result.strategy == CONFIRMED_TREND_EQUALS
    assert result.model_version == CONFIRMED_TREND_EQUALS_MODEL_VERSION
    assert result.signal == expected_signal
    assert result.score == expected_score
    assert result.price == 120.0
    assert result.components is not None
    assert [item["strategy"] for item in result.components] == [
        TREND_MOMENTUM_V1,
        ICHIMOKU_V1,
    ]


@pytest.mark.parametrize(
    "mutation,reason",
    [
        ("no_decision", "COMPONENT_NO_DECISION"),
        ("symbol", "COMPONENT_SYMBOL_MISMATCH"),
        ("timeframe", "COMPONENT_TIMEFRAME_MISMATCH"),
        ("date", "COMPONENT_DATE_MISMATCH"),
    ],
)
def test_calculate_confirmed_trend_equals_rejects_invalid_components(mutation, reason):
    trend = SignalComponent(
        "HOSE-HPG",
        "1d",
        SignalResult(MarketSignal.BULLISH, 120.0, "2026-03-01", [], 4),
    )
    ichimoku_result = SignalResult(
        MarketSignal.NO_DECISION if mutation == "no_decision" else MarketSignal.BULLISH,
        120.0,
        "2026-03-02" if mutation == "date" else "2026-03-01",
        [],
        3,
        ICHIMOKU_V1,
    )
    ichimoku = SignalComponent(
        "HNX-HPG" if mutation == "symbol" else "HOSE-HPG",
        "1w" if mutation == "timeframe" else "1d",
        ichimoku_result,
    )

    result = calculate_confirmed_trend_equals(trend, ichimoku)

    assert result.signal == MarketSignal.NO_DECISION
    assert result.signal_date is None
    assert reason in result.reason_codes


@pytest.mark.anyio
@pytest.mark.parametrize("legacy_score", [pytest.param(None, id="missing"), pd.NA])
async def test_signal_repository_rejects_legacy_component_without_score(legacy_score):
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    row = {
        "symbol_key": "HOSE-HPG",
        "strategy": TREND_MOMENTUM_V1,
        "timeframe": "1d",
        "signal": "BULLISH",
        "signal_date": "2026-03-01",
        "signal_price": 120.0,
        "reason_codes": ["LEGACY"],
    }
    if legacy_score is not None:
        row["score"] = legacy_score
    storage = FakeParquetStorage({path: pd.DataFrame([row])})
    repository = SignalHistoryRepository(storage)

    result = await repository.latest_result(
        path,
        "HOSE-HPG",
        "1d",
        TREND_MOMENTUM_V1,
    )

    assert result is not None
    assert result.signal == MarketSignal.NO_DECISION
    assert result.signal_date == "2026-03-01"
    assert result.reason_codes == ["LEGACY_COMPONENT_SCORE_MISSING"]


@pytest.mark.anyio
async def test_signal_state_storage_persists_baseline_without_change():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    storage = FakeParquetStorage()
    state_storage = SignalHistoryRepository(storage)
    result = calculate_trend_momentum_v1(_eod_frame(), _indicator_frame())

    transition = await state_storage.persist_transition(
        path,
        path,
        "HOSE-HPG",
        "1d",
        result,
        exchange="HOSE",
    )

    assert transition.signal_changed is False
    assert transition.previous_signal is None
    assert transition.new_signal == MarketSignal.BULLISH
    assert transition.metadata["signalChanged"] is False
    assert path in storage.replacements
    assert len(storage.replacements) == 1
    written = storage.replacements[path]
    assert written.iloc[0]["exchange"] == "HOSE"
    assert written.iloc[0]["signal_price"] == 120.0


@pytest.mark.anyio
async def test_signal_state_storage_detects_transition():
    existing = pd.DataFrame(
        [
            {
                "signal": "NEUTRAL",
                "generated_at": pd.Timestamp("2026-01-01T00:00:00Z"),
            }
        ]
    )
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    storage = FakeParquetStorage({path: existing})
    state_storage = SignalHistoryRepository(storage)
    result = calculate_trend_momentum_v1(_eod_frame(), _indicator_frame())

    transition = await state_storage.persist_transition(
        path, None, "HOSE-HPG", "1d", result
    )

    assert transition.signal_changed is True
    assert transition.previous_signal == MarketSignal.NEUTRAL
    assert transition.metadata["previousSignal"] == "NEUTRAL"
    assert transition.metadata["newSignal"] == "BULLISH"


@pytest.mark.anyio
async def test_signal_repository_upserts_history_by_signal_date():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    existing = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "NEUTRAL",
                "signal_price": 100.0,
                "signal_date": "2026-03-01",
                "score": 0,
                "reason_codes": [],
                "generated_at": pd.Timestamp("2026-03-01T00:00:00Z"),
            },
            {
                "symbol_key": "HOSE-HPG",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BEARISH",
                "signal_price": 90.0,
                "signal_date": "2026-07-28",
                "score": -4,
                "reason_codes": ["OLD"],
                "generated_at": pd.Timestamp("2026-07-28T00:00:00Z"),
            },
        ]
    )
    storage = FakeParquetStorage({path: existing})
    repository = SignalHistoryRepository(storage)
    result = SignalResult(
        signal=MarketSignal.BULLISH,
        score=4,
        reason_codes=["PRICE_ABOVE_MA50"],
        price=120.0,
        signal_date="2026-07-28",
        strategy="TREND_MOMENTUM_V1",
    )

    await repository.persist_transition(path, None, "HOSE-HPG", "1d", result)

    written = storage.replacements[path]
    assert len(written) == 2
    latest = written[written["signal_date"].astype(str) == "2026-07-28"].iloc[0]
    assert latest["signal"] == "BULLISH"
    assert latest["score"] == 4
    assert latest["signal_price"] == 120.0


@pytest.mark.anyio
async def test_signal_repository_updates_available_actual_outcomes_by_trading_day():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    history = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": ["PRICE_ABOVE_MA50"],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            }
        ]
    )
    eod = pd.DataFrame(
        {
            "date": pd.to_datetime(
                [
                    "2026-01-02",
                    "2026-01-05",
                    "2026-01-06",
                    "2026-01-07",
                    "2026-01-08",
                    "2026-01-09",
                ]
            ),
            "ad_close": [100.0, 101.0, 102.0, 103.0, 104.0, 110.0],
        }
    )
    storage = FakeParquetStorage({path: history})
    repository = SignalHistoryRepository(storage)

    async def load_eod(symbol_key: str) -> pd.DataFrame:
        return eod

    evaluation = await repository.update_outcomes(path, load_eod)

    written = storage.replacements[path]
    row = written.iloc[0]
    assert evaluation.records_scanned == 1
    assert evaluation.records_updated == 1
    assert row["actual_price_t5"] == 110.0
    assert row["actual_return_t5"] == 0.1
    assert pd.isna(row["actual_price_t10"])
    assert row["signal"] == "BULLISH"
    assert row["signal_price"] == 100.0


@pytest.mark.anyio
async def test_signal_repository_evaluates_combined_signal_outcomes():
    path = "signals/confirmed_trend_equals/1d/hose.parquet"
    history = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": CONFIRMED_TREND_EQUALS,
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 0.5,
                "reason_codes": ["EQUAL_VOTE_SCORE_0.5"],
                "model_version": CONFIRMED_TREND_EQUALS_MODEL_VERSION,
                "components": [],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            }
        ]
    )
    eod = pd.DataFrame(
        {
            "date": pd.date_range("2026-01-02", periods=6, freq="B"),
            "ad_close": [100.0, 101.0, 102.0, 103.0, 104.0, 110.0],
        }
    )
    storage = FakeParquetStorage({path: history})
    repository = SignalHistoryRepository(storage)

    evaluation = await repository.update_outcomes(path, lambda _symbol_key: _async(eod))

    assert evaluation.records_updated == 1
    row = storage.replacements[path].iloc[0]
    assert row["actual_return_t5"] == 0.1
    assert row["model_version"] == CONFIRMED_TREND_EQUALS_MODEL_VERSION


@pytest.mark.anyio
async def test_signal_repository_preserves_existing_outcomes_on_idempotent_rerun():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    history = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": ["PRICE_ABOVE_MA50"],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
                "actual_price_t5": 110.0,
                "actual_return_t5": 0.1,
                "actual_updated_at": pd.Timestamp("2026-01-09T00:00:00Z"),
            }
        ]
    )
    eod = pd.DataFrame(
        {
            "date": pd.date_range("2026-01-02", periods=6, freq="B"),
            "ad_close": [100.0, 101.0, 102.0, 103.0, 104.0, 999.0],
        }
    )
    storage = FakeParquetStorage({path: history})
    repository = SignalHistoryRepository(storage)

    async def load_eod(symbol_key: str) -> pd.DataFrame:
        return eod

    evaluation = await repository.update_outcomes(path, load_eod)

    assert evaluation.records_updated == 0
    assert path not in storage.replacements


@pytest.mark.anyio
async def test_signal_repository_does_not_persist_no_decision():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    existing = pd.DataFrame(
        [
            {
                "signal": "BULLISH",
                "signal_date": "2026-07-27",
                "generated_at": pd.Timestamp("2026-07-27T00:00:00Z"),
            }
        ]
    )
    storage = FakeParquetStorage({path: existing})
    repository = SignalHistoryRepository(storage)
    result = SignalResult(
        signal=MarketSignal.NO_DECISION,
        score=0,
        reason_codes=["MISSING_EOD_COLUMN_AD_CLOSE"],
        price=None,
        signal_date="2026-07-28",
        strategy="TREND_MOMENTUM_V1",
    )

    transition = await repository.persist_transition(
        path, None, "HOSE-HPG", "1d", result
    )

    assert transition.persisted is False
    assert transition.signal_changed is False
    assert transition.previous_signal == MarketSignal.BULLISH
    assert path not in storage.replacements


@pytest.mark.anyio
async def test_signal_repository_same_day_rerun_preserves_outcomes_and_signal():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    updated_at = pd.Timestamp("2026-01-09T00:00:00Z")
    existing = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BEARISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": -4,
                "reason_codes": ["OLD"],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
                "revision": 3,
                "actual_price_t5": 110.0,
                "actual_return_t5": 0.1,
                "actual_updated_at": updated_at,
            }
        ]
    )
    storage = FakeParquetStorage({path: existing})
    repository = SignalHistoryRepository(storage)
    result = SignalResult(
        signal=MarketSignal.BULLISH,
        score=5,
        reason_codes=["PRICE_ABOVE_MA50", "MACD_BULLISH"],
        price=120.0,
        signal_date="2026-01-02",
        strategy="TREND_MOMENTUM_V1",
    )

    transition = await repository.persist_transition(
        path, None, "HOSE-HPG", "1d", result
    )

    assert transition.new_signal_date is False
    assert transition.metadata["newSignalDate"] is False
    written = storage.replacements[path]
    assert len(written) == 1
    row = written.iloc[0]
    assert row["signal"] == "BULLISH"
    assert row["score"] == 5
    assert row["signal_price"] == 120.0
    assert row["reason_codes"] == ["PRICE_ABOVE_MA50", "MACD_BULLISH"]
    assert row["actual_price_t5"] == 110.0
    assert row["actual_return_t5"] == 0.1
    assert row["actual_updated_at"] == updated_at
    assert row["revision"] == 4
    assert pd.notna(row["last_recalculated_at"])


@pytest.mark.anyio
async def test_signal_repository_new_trading_day_appends_new_row():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    existing = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": ["OLD"],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            }
        ]
    )
    storage = FakeParquetStorage({path: existing})
    repository = SignalHistoryRepository(storage)
    result = SignalResult(
        signal=MarketSignal.NEUTRAL,
        score=0,
        reason_codes=["FLAT"],
        price=101.0,
        signal_date="2026-01-05",
        strategy="TREND_MOMENTUM_V1",
    )

    transition = await repository.persist_transition(
        path, None, "HOSE-HPG", "1d", result
    )

    assert transition.new_signal_date is True
    assert transition.metadata["newSignalDate"] is True
    written = storage.replacements[path]
    assert len(written) == 2
    assert set(written["signal_date"].astype(str)) == {"2026-01-02", "2026-01-05"}


@pytest.mark.anyio
async def test_signal_handler_reads_eod_indicators_and_writes_signal_path():
    eod_path = "eod/hose/hpg.parquet"
    indicators_path = "indicators/ad_close/1d/hose/hpg.parquet"
    signals_path = "signals/trend_momentum_v1/1d/hose.parquet"
    storage = FakeParquetStorage(
        {
            eod_path: _eod_frame(),
            indicators_path: _indicator_frame(),
        }
    )
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader())

    transition = await handler.handle(_job_payload())

    assert transition.new_signal == MarketSignal.BULLISH
    assert signals_path in storage.replacements
    assert "signals/trend_momentum_v1/1d/hose/hpg.parquet" in storage.replacements
    assert len(storage.replacements) == 2


@pytest.mark.anyio
@pytest.mark.parametrize("dataset", ["eod", "indicators"])
@pytest.mark.parametrize("state", ["MISSING", "PENDING"])
async def test_signal_unready_metadata_cannot_replace_persisted_output(dataset, state):
    reader = FakeMetadataReader()
    resolve = reader.resolve
    reader.resolve = lambda name, partition: (
        (None if state == "MISSING" else SimpleNamespace(status=state))
        if name == dataset
        else resolve(name, partition)
    )
    storage = FakeParquetStorage({"eod/hose/hpg.parquet": _eod_frame()})
    with pytest.raises(ManifestInvalidError, match="READY metadata"):
        await SignalJobHandler(FakeSettings(), storage, reader).handle(_job_payload())
    assert storage.writes == {}
    assert storage.replacements == {}


@pytest.mark.anyio
async def test_ichimoku_missing_columns_produce_no_decision():
    storage = FakeParquetStorage(
        {
            "eod/hose/hpg.parquet": _eod_frame(),
            "indicators/ad_close/1d/hose/hpg.parquet": _indicator_frame(),
        }
    )
    transition = await SignalJobHandler(
        FakeSettings(), storage, FakeMetadataReader()
    ).handle(_job_payload(strategy=ICHIMOKU_V1))
    assert transition.new_signal == MarketSignal.NO_DECISION
    assert any("ICHIMOKU" in reason for reason in transition.metadata["reasonCodes"])
    assert not transition.persisted
    assert storage.replacements == {}


@pytest.mark.anyio
@pytest.mark.parametrize("eod_kind", ["missing-columns", "empty", "missing-values"])
async def test_combined_legacy_signal_without_a_usable_day_does_not_resolve_intraday(
    eod_kind,
):
    frames = {
        "missing-columns": pd.DataFrame({"other": [1]}),
        "empty": pd.DataFrame(columns=["date", "ad_close"]),
        "missing-values": pd.DataFrame({"date": [pd.NaT], "ad_close": [float("nan")]}),
    }
    storage = FakeParquetStorage({"eod/hose/hpg.parquet": frames[eod_kind]})
    resolver = SimpleNamespace(resolve=AsyncMock())
    transition = await SignalJobHandler(
        FakeSettings(), storage, FakeMetadataReader(), resolver
    ).handle(_job_payload(strategy=CONFIRMED_TREND_EQUALS))
    assert transition.new_signal == MarketSignal.NO_DECISION
    assert "MISSING_INTRADAY" in transition.metadata["reasonCodes"]
    assert not transition.persisted
    resolver.resolve.assert_not_awaited()
    assert storage.replacements == {}


@pytest.mark.anyio
@pytest.mark.parametrize("invalid_partition", [False, True])
async def test_combined_signal_handles_unavailable_and_invalid_exact_date_intraday(
    invalid_partition,
):
    storage = FakeParquetStorage({"eod/hose/hpg.parquet": _eod_frame()})
    dataset = (
        IntradayDataset(
            frame=pd.DataFrame({"bad_column": [1]}),
            dataset="intraday-trades",
            data_version="version",
            manifest_version=1,
            reconciliation_status="READY",
            manifest_path="manifest.json",
        )
        if invalid_partition
        else None
    )
    resolver = SimpleNamespace(
        resolve=AsyncMock(
            return_value=IntradayResolution(
                dataset, [] if invalid_partition else ["MISSING_INTRADAY"]
            )
        )
    )
    transition = await SignalJobHandler(
        FakeSettings(), storage, FakeMetadataReader(), resolver
    ).handle(_job_payload(strategy=CONFIRMED_TREND_EQUALS))
    resolver.resolve.assert_awaited_once_with(
        provider="VCI", exchange="HOSE", symbol="HPG", trading_date="2026-03-01"
    )
    assert transition.new_signal == MarketSignal.NO_DECISION
    reason = "INVALID_INTRADAY_PARTITION" if invalid_partition else "MISSING_INTRADAY"
    assert reason in transition.metadata["reasonCodes"]
    assert not transition.persisted
    assert storage.replacements == {}


@pytest.mark.anyio
async def test_signal_handler_combines_current_persisted_component_results():
    trend_path = "signals/trend_momentum_v1/1d/hose.parquet"
    ichimoku_path = "signals/ichimoku_v1/1d/hose.parquet"
    combined_path = "signals/confirmed_trend_equals/1d/hose.parquet"
    component_row = {
        "symbol_key": "HOSE-HPG",
        "exchange": "HOSE",
        "timeframe": "1d",
        "signal_date": "2026-03-01",
        "signal_price": 120.0,
        "reason_codes": ["COMPONENT_REASON"],
        "generated_at": pd.Timestamp("2026-03-01T12:00:00Z"),
    }
    storage = FakeParquetStorage(
        {
            "eod/hose/hpg.parquet": _eod_frame(),
            trend_path: pd.DataFrame(
                [
                    {
                        **component_row,
                        "strategy": TREND_MOMENTUM_V1,
                        "signal": "BULLISH",
                        "score": 5,
                    }
                ]
            ),
            ichimoku_path: pd.DataFrame(
                [
                    {
                        **component_row,
                        "strategy": ICHIMOKU_V1,
                        "signal": "NEUTRAL",
                        "score": 1,
                    }
                ]
            ),
        }
    )
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader())

    transition = await handler.handle(_job_payload(strategy=CONFIRMED_TREND_EQUALS))

    assert transition.new_signal == MarketSignal.BULLISH
    assert transition.metadata["modelVersion"] == CONFIRMED_TREND_EQUALS_MODEL_VERSION
    assert len(transition.metadata["components"]) == 2
    row = storage.replacements[combined_path].iloc[0]
    assert row["strategy"] == CONFIRMED_TREND_EQUALS
    assert row["model_version"] == CONFIRMED_TREND_EQUALS_MODEL_VERSION
    assert len(row["components"]) == 2


@pytest.mark.anyio
async def test_signal_handler_persists_exact_date_intraday_confirmation():
    trend_path = "signals/trend_momentum_v1/1d/hose.parquet"
    ichimoku_path = "signals/ichimoku_v1/1d/hose.parquet"
    combined_path = "signals/confirmed_trend_equals/1d/hose.parquet"
    component_row = {
        "symbol_key": "HOSE-HPG",
        "exchange": "HOSE",
        "timeframe": "1d",
        "signal_date": "2026-03-01",
        "signal": "BULLISH",
        "signal_price": 120.0,
        "score": 5,
        "reason_codes": ["COMPONENT_REASON"],
        "generated_at": pd.Timestamp("2026-03-01T12:00:00Z"),
    }
    storage = FakeParquetStorage(
        {
            "eod/hose/hpg.parquet": _eod_frame(),
            trend_path: pd.DataFrame(
                [{**component_row, "strategy": TREND_MOMENTUM_V1}]
            ),
            ichimoku_path: pd.DataFrame([{**component_row, "strategy": ICHIMOKU_V1}]),
        }
    )

    class RecordingIntradayResolver:
        def __init__(self) -> None:
            self.requests = []

        async def resolve(self, **request):
            self.requests.append(request)
            trades = pd.DataFrame(
                {
                    "timestamp": pd.to_datetime(
                        [
                            "2026-03-01T06:00:00Z",
                            "2026-03-01T07:00:00Z",
                            "2026-03-01T07:20:00Z",
                        ],
                        utc=True,
                    ),
                    "price": [100.0, 102.0, 104.0],
                    "volume": [10, 20, 30],
                    "trading_date": [pd.Timestamp("2026-03-01").date()] * 3,
                    "exchange": ["HOSE"] * 3,
                    "symbol": ["HPG"] * 3,
                }
            )
            return IntradayResolution(
                IntradayDataset(
                    frame=trades,
                    dataset="intraday-trades",
                    data_version="sha256:intraday-version",
                    manifest_version=1,
                    reconciliation_status="READY",
                    manifest_path="intraday/version/manifest.json",
                ),
                [],
            )

    resolver = RecordingIntradayResolver()
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader(), resolver)

    transition = await handler.handle(_job_payload(strategy=CONFIRMED_TREND_EQUALS))

    assert resolver.requests == [
        {
            "provider": "VCI",
            "exchange": "HOSE",
            "symbol": "HPG",
            "trading_date": "2026-03-01",
        }
    ]
    assert transition.new_signal == MarketSignal.BULLISH
    assert transition.metadata["modelVersion"] == (
        CONFIRMED_TREND_EQUALS_V2_MODEL_VERSION
    )
    row = storage.replacements[combined_path].iloc[0]
    assert row["model_version"] == CONFIRMED_TREND_EQUALS_V2_MODEL_VERSION
    assert row["input_versions"]["intraday"]["dataVersion"] == (
        "sha256:intraday-version"
    )
    assert row["intraday_confirmation"]["result"] == "BULLISH_CONFIRM"


@pytest.mark.anyio
async def test_signal_handler_does_not_persist_stale_combined_components():
    component_row = {
        "symbol_key": "HOSE-HPG",
        "exchange": "HOSE",
        "timeframe": "1d",
        "signal_date": "2026-02-28",
        "signal": "BULLISH",
        "signal_price": 119.0,
        "score": 4,
        "reason_codes": [],
    }
    storage = FakeParquetStorage(
        {
            "eod/hose/hpg.parquet": _eod_frame(),
            "signals/trend_momentum_v1/1d/hose.parquet": pd.DataFrame(
                [{**component_row, "strategy": TREND_MOMENTUM_V1}]
            ),
            "signals/ichimoku_v1/1d/hose.parquet": pd.DataFrame(
                [{**component_row, "strategy": ICHIMOKU_V1}]
            ),
        }
    )
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader())

    transition = await handler.handle(_job_payload(strategy=CONFIRMED_TREND_EQUALS))

    assert transition.new_signal == MarketSignal.NO_DECISION
    assert transition.persisted is False
    assert "STALE_COMPONENT_DATE" in transition.metadata["reasonCodes"]
    assert "signals/confirmed_trend_equals/1d/hose.parquet" not in storage.replacements


@pytest.mark.anyio
async def test_signal_handler_skips_missing_indicator_prerequisite(caplog):
    indicators_path = "indicators/ad_close/1d/hnx/one.parquet"

    class MissingIndicatorStorage(FakeParquetStorage):
        async def read_dataframe(self, path: str) -> pd.DataFrame:
            if path == indicators_path:
                raise StorageObjectNotFoundError("stock-data", path)
            return await super().read_dataframe(path)

    storage = MissingIndicatorStorage({"eod/hnx/one.parquet": _eod_frame()})
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader())

    with caplog.at_level("WARNING", logger="app.signals.handler"):
        transition = await handler.handle(_job_payload(symbolKey="HNX-ONE"))

    assert transition.new_signal == MarketSignal.NO_DECISION
    assert transition.persisted is False
    assert transition.metadata["reasonCodes"] == ["MISSING_INDICATOR_OBJECT"]
    assert "Skipping signal calculation" in caplog.text
    assert "symbolKey=HNX-ONE" in caplog.text
    assert "bucket=stock-data" in caplog.text
    assert f"objectName={indicators_path}" in caplog.text
    assert not storage.replacements


@pytest.mark.anyio
async def test_signal_handler_multiple_symbols_share_one_exchange_history_file():
    storage = FakeParquetStorage(
        {
            "eod/hose/acb.parquet": _eod_frame(),
            "indicators/ad_close/1d/hose/acb.parquet": _indicator_frame(),
            "eod/hose/mbb.parquet": _eod_frame(),
            "indicators/ad_close/1d/hose/mbb.parquet": _indicator_frame(),
        }
    )
    handler = SignalJobHandler(FakeSettings(), storage, FakeMetadataReader())

    await handler.handle(_job_payload(symbolKey="HOSE-ACB"))
    await handler.handle(_job_payload(symbolKey="HOSE-MBB"))

    history_path = "signals/trend_momentum_v1/1d/hose.parquet"
    assert history_path in storage.replacements
    written = storage.replacements[history_path]
    assert set(written["symbol_key"]) == {"HOSE-ACB", "HOSE-MBB"}
    assert all(
        not path.endswith("hose/acb.parquet")
        for path in storage.replacements
        if path == history_path
    )
    assert all(
        not path.endswith("hose/mbb.parquet")
        for path in storage.replacements
        if path == history_path
    )


@pytest.mark.anyio
async def test_signal_evaluator_reads_same_shared_path_used_by_persistence():
    history_path = "signals/trend_momentum_v1/1d/hose.parquet"
    storage = FakeParquetStorage(
        {
            history_path: pd.DataFrame(
                [
                    {
                        "symbol_key": "HOSE-ACB",
                        "exchange": "HOSE",
                        "strategy": "TREND_MOMENTUM_V1",
                        "timeframe": "1d",
                        "signal": "BULLISH",
                        "signal_price": 100.0,
                        "signal_date": "2026-01-02",
                        "score": 4,
                        "reason_codes": ["PRICE_ABOVE_MA50"],
                        "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
                    }
                ]
            ),
            "eod/hose/acb.parquet": pd.DataFrame(
                {
                    "date": pd.date_range("2026-01-05", periods=5, freq="B"),
                    "ad_close": [101.0, 102.0, 103.0, 104.0, 105.0],
                }
            ),
        }
    )
    evaluator = SignalOutcomeEvaluator(FakeSettings(), storage)

    await evaluator.evaluate(
        {
            "jobDefinitionId": "job-definition-id",
            "executionId": "execution-id",
            "source": "ANALYZER",
            "workType": "EXCHANGE",
            "workKey": "HOSE",
            "exchange": "HOSE",
            "timeframe": "1d",
            "strategy": "TREND_MOMENTUM_V1",
        }
    )

    assert history_path in storage.replacements
    assert "signals/trend_momentum_v1/1d/hose/acb.parquet" not in storage.replacements


@pytest.mark.anyio
async def test_signal_repository_t_windows_use_strict_future_trading_sessions():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    history = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": ["PRICE_ABOVE_MA50"],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            }
        ]
    )
    dates = pd.date_range("2026-01-05", periods=20, freq="B")
    eod = pd.DataFrame({"date": dates, "ad_close": [100 + i for i in range(1, 21)]})
    storage = FakeParquetStorage({path: history})
    repository = SignalHistoryRepository(storage)

    async def load_eod(symbol_key: str) -> pd.DataFrame:
        return eod

    await repository.update_outcomes(path, load_eod)

    row = storage.replacements[path].iloc[0]
    assert row["actual_price_t5"] == 105.0
    assert row["actual_price_t10"] == 110.0
    assert row["actual_price_t15"] == 115.0
    assert row["actual_price_t20"] == 120.0


@pytest.mark.anyio
async def test_signal_repository_normalizes_duplicate_eod_dates_keep_last():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    history = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-03",
                "score": 4,
                "reason_codes": ["PRICE_ABOVE_MA50"],
                "generated_at": pd.Timestamp("2026-01-03T00:00:00Z"),
            }
        ]
    )
    eod = pd.DataFrame(
        {
            "date": [
                "bad-date",
                "2026-01-05",
                "2026-01-05",
                "2026-01-06",
                "2026-01-07",
                "2026-01-08",
                "2026-01-09",
                "2026-01-12",
            ],
            "ad_close": [999.0, 101.0, 111.0, 102.0, 103.0, None, 105.0, 106.0],
        }
    )
    storage = FakeParquetStorage({path: history})
    repository = SignalHistoryRepository(storage)

    async def load_eod(symbol_key: str) -> pd.DataFrame:
        return eod

    await repository.update_outcomes(path, load_eod)

    assert storage.replacements[path].iloc[0]["actual_price_t5"] == 106.0


@pytest.mark.anyio
async def test_signal_repository_missing_eod_one_symbol_does_not_fail_batch():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    history = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-ACB",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": [],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            },
            {
                "symbol_key": "HOSE-MBB",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 200.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": [],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            },
        ]
    )
    storage = FakeParquetStorage({path: history})
    repository = SignalHistoryRepository(storage)

    async def load_eod(symbol_key: str) -> pd.DataFrame:
        if symbol_key == "HOSE-ACB":
            raise FileNotFoundError(symbol_key)
        return pd.DataFrame(
            {
                "date": pd.date_range("2026-01-05", periods=5, freq="B"),
                "ad_close": [201.0, 202.0, 203.0, 204.0, 210.0],
            }
        )

    evaluation = await repository.update_outcomes(path, load_eod)

    assert evaluation.records_scanned == 2
    assert evaluation.records_updated == 1
    assert evaluation.metadata["missingEodCount"] == 1
    assert evaluation.metadata["missingEodSymbols"] == ["HOSE-ACB"]
    written = storage.replacements[path]
    acb = written[written["symbol_key"] == "HOSE-ACB"].iloc[0]
    mbb = written[written["symbol_key"] == "HOSE-MBB"].iloc[0]
    assert pd.isna(acb["actual_price_t5"])
    assert mbb["actual_price_t5"] == 210.0


@pytest.mark.anyio
async def test_signal_repository_safe_replacement_preserves_old_file_on_failure():
    path = "signals/trend_momentum_v1/1d/hose.parquet"
    existing = pd.DataFrame(
        [
            {
                "symbol_key": "HOSE-HPG",
                "exchange": "HOSE",
                "strategy": "TREND_MOMENTUM_V1",
                "timeframe": "1d",
                "signal": "BULLISH",
                "signal_price": 100.0,
                "signal_date": "2026-01-02",
                "score": 4,
                "reason_codes": [],
                "generated_at": pd.Timestamp("2026-01-02T00:00:00Z"),
            }
        ]
    )
    storage = FakeParquetStorage({path: existing.copy()})
    storage.fail_replace_paths.add(path)
    repository = SignalHistoryRepository(storage)
    result = SignalResult(
        signal=MarketSignal.BEARISH,
        score=-4,
        reason_codes=["REVERSAL"],
        price=90.0,
        signal_date="2026-01-02",
        strategy="TREND_MOMENTUM_V1",
    )

    with pytest.raises(RuntimeError):
        await repository.persist_transition(path, None, "HOSE-HPG", "1d", result)

    assert storage.frames[path].equals(existing)
    assert path not in storage.replacements


@pytest.mark.anyio
async def test_signal_evaluation_kafka_status_uses_scanned_as_processed():
    service = SignalEvaluationKafkaService(FakeSettings(), evaluator=None)
    evaluation = SignalOutcomeEvaluation(
        records_scanned=7,
        records_updated=3,
        metadata={"recordsScanned": 7, "recordsUpdated": 3},
    )
    message = SignalEvaluationJobMessage.model_validate(
        {
            "jobDefinitionId": "job-definition-id",
            "executionId": "execution-id",
            "source": "ANALYZER",
            "workType": "EXCHANGE",
            "workKey": "HOSE",
            "exchange": "HOSE",
            "timeframe": "1d",
            "strategy": "TREND_MOMENTUM_V1",
        }
    )

    status = service._build_status(
        message,
        pd.Timestamp.now(),
        pd.Timestamp.now(),
        evaluation,
    )

    assert status.records_processed == 7
    assert status.meta_json["recordsProcessed"] == 7
    assert status.meta_json["recordsScanned"] == 7
    assert status.meta_json["recordsUpdated"] == 3


@pytest.mark.anyio
async def test_signal_kafka_service_publishes_success_with_transition_metadata():
    transition = SignalTransition(
        signal_changed=True,
        previous_signal=MarketSignal.NEUTRAL,
        new_signal=MarketSignal.BULLISH,
        state_frame=pd.DataFrame(),
        metadata={
            **SignalResult(
                signal=MarketSignal.BULLISH,
                score=4,
                reason_codes=["PRICE_ABOVE_MA50", "MACD_BULLISH"],
                price=28000.0,
                signal_date="2026-07-28",
                strategy="TREND_MOMENTUM_V1",
            ).to_metadata(),
            "signalChanged": True,
            "previousSignal": "NEUTRAL",
            "timeframe": "1d",
        },
    )
    service = SignalKafkaService(FakeSettings(), FakeHandler(transition=transition))
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(_job_payload())

    assert status is not None
    assert status.status.value == "SUCCESS"
    assert status.execution_id == "execution-id"
    assert status.parent_execution_id == "parent-execution-id"
    assert status.work_type == "SYMBOL"
    assert status.work_key == "HOSE-HPG"
    assert status.records_processed == 1
    assert status.meta_json == {
        "newSignal": "BULLISH",
        "price": 28000.0,
        "signalDate": "2026-07-28",
        "reasonCodes": ["PRICE_ABOVE_MA50", "MACD_BULLISH"],
        "score": 4,
        "strategy": "TREND_MOMENTUM_V1",
        "signalChanged": True,
        "previousSignal": "NEUTRAL",
        "timeframe": "1d",
        "recordsProcessed": 1,
    }
    assert producer.sent
    status_topic, _, _ = producer.sent[0]
    assert status_topic == "topic-sync-job-status"


@pytest.mark.anyio
async def test_signal_kafka_service_publishes_notification_for_changed_signal():
    transition = SignalTransition(
        signal_changed=True,
        previous_signal=MarketSignal.NEUTRAL,
        new_signal=MarketSignal.BULLISH,
        state_frame=pd.DataFrame(),
        metadata={
            **SignalResult(
                signal=MarketSignal.BULLISH,
                score=4,
                reason_codes=["PRICE_ABOVE_MA50", "MACD_BULLISH"],
                price=28000.0,
                signal_date="2026-07-28",
                strategy="TREND_MOMENTUM_V1",
            ).to_metadata(),
            "signalChanged": True,
            "previousSignal": "NEUTRAL",
            "timeframe": "1d",
        },
    )
    service = SignalKafkaService(FakeSettings(), FakeHandler(transition=transition))
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(_job_payload())

    assert status is not None
    assert [sent[0] for sent in producer.sent] == [
        "topic-sync-job-status",
        "topic-signal-notifications",
    ]
    notification_topic, notification_payload, notification_key = producer.sent[1]
    notification = json.loads(notification_payload.decode("utf-8"))
    assert notification_topic == "topic-signal-notifications"
    assert notification_key == b"HOSE-HPG"
    assert notification == {
        "type": "SIGNAL_CHANGED",
        "jobDefinitionId": "job-definition-id",
        "executionId": "execution-id",
        "parentExecutionId": "parent-execution-id",
        "source": "ANALYZER",
        "symbolKey": "HOSE-HPG",
        "timeframe": "1d",
        "strategy": "TREND_MOMENTUM_V1",
        "previousSignal": "NEUTRAL",
        "newSignal": "BULLISH",
        "price": 28000.0,
        "signalDate": "2026-07-28",
        "reasonCodes": ["PRICE_ABOVE_MA50", "MACD_BULLISH"],
        "score": 4,
        "signalChanged": True,
        "newSignalDate": False,
        "createdAt": notification["createdAt"],
        "metadata": {
            "newSignal": "BULLISH",
            "price": 28000.0,
            "signalDate": "2026-07-28",
            "reasonCodes": ["PRICE_ABOVE_MA50", "MACD_BULLISH"],
            "score": 4,
            "strategy": "TREND_MOMENTUM_V1",
            "signalChanged": True,
            "previousSignal": "NEUTRAL",
            "timeframe": "1d",
        },
    }


@pytest.mark.anyio
async def test_signal_kafka_service_keeps_status_when_notification_publish_fails():
    transition = SignalTransition(
        signal_changed=True,
        previous_signal=MarketSignal.NEUTRAL,
        new_signal=MarketSignal.BULLISH,
        state_frame=pd.DataFrame(),
        metadata={
            **SignalResult(
                signal=MarketSignal.BULLISH,
                score=4,
                reason_codes=["PRICE_ABOVE_MA50"],
                price=28000.0,
                signal_date="2026-07-28",
                strategy="TREND_MOMENTUM_V1",
            ).to_metadata(),
            "signalChanged": True,
            "previousSignal": "NEUTRAL",
            "timeframe": "1d",
        },
    )
    service = SignalKafkaService(FakeSettings(), FakeHandler(transition=transition))
    producer = FakeProducer(fail_topics={"topic-signal-notifications"})
    service._producer = producer

    status = await service.process_payload(_job_payload())

    assert status is not None
    assert status.status.value == "SUCCESS"
    assert [sent[0] for sent in producer.sent] == ["topic-sync-job-status"]


@pytest.mark.anyio
async def test_signal_kafka_service_skips_notification_when_signal_unchanged():
    transition = SignalTransition(
        signal_changed=False,
        previous_signal=MarketSignal.BULLISH,
        new_signal=MarketSignal.BULLISH,
        state_frame=pd.DataFrame(),
        metadata={
            **SignalResult(
                signal=MarketSignal.BULLISH,
                score=4,
                reason_codes=["PRICE_ABOVE_MA50", "MACD_BULLISH"],
                price=28000.0,
                signal_date="2026-07-28",
                strategy="TREND_MOMENTUM_V1",
            ).to_metadata(),
            "signalChanged": False,
            "previousSignal": "BULLISH",
            "timeframe": "1d",
        },
    )
    service = SignalKafkaService(FakeSettings(), FakeHandler(transition=transition))
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(_job_payload())

    assert status is not None
    assert [sent[0] for sent in producer.sent] == ["topic-sync-job-status"]


@pytest.mark.anyio
async def test_signal_kafka_service_publishes_new_daily_confirmed_result():
    transition = SignalTransition(
        signal_changed=False,
        previous_signal=MarketSignal.BULLISH,
        new_signal=MarketSignal.BULLISH,
        state_frame=pd.DataFrame(),
        metadata={
            **SignalResult(
                signal=MarketSignal.BULLISH,
                score=1,
                reason_codes=["COMPONENTS_AGREE_BULLISH"],
                price=28000.0,
                signal_date="2026-07-29",
                strategy=CONFIRMED_TREND_EQUALS,
            ).to_metadata(),
            "signalChanged": False,
            "newSignalDate": True,
            "previousSignal": "BULLISH",
            "timeframe": "1d",
        },
        new_signal_date=True,
    )
    service = SignalKafkaService(FakeSettings(), FakeHandler(transition=transition))
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(
        _job_payload(strategy=CONFIRMED_TREND_EQUALS)
    )

    assert status is not None
    assert [sent[0] for sent in producer.sent] == [
        "topic-sync-job-status",
        "topic-signal-notifications",
    ]
    notification = json.loads(producer.sent[1][1].decode("utf-8"))
    assert notification["signalChanged"] is False
    assert notification["newSignalDate"] is True


@pytest.mark.anyio
async def test_signal_kafka_service_skips_same_day_confirmed_rerun():
    transition = SignalTransition(
        signal_changed=False,
        previous_signal=MarketSignal.BULLISH,
        new_signal=MarketSignal.BULLISH,
        state_frame=pd.DataFrame(),
        metadata={
            **SignalResult(
                signal=MarketSignal.BULLISH,
                score=1,
                reason_codes=["COMPONENTS_AGREE_BULLISH"],
                price=28000.0,
                signal_date="2026-07-29",
                strategy=CONFIRMED_TREND_EQUALS,
            ).to_metadata(),
            "signalChanged": False,
            "newSignalDate": False,
            "previousSignal": "BULLISH",
            "timeframe": "1d",
        },
        new_signal_date=False,
    )
    service = SignalKafkaService(FakeSettings(), FakeHandler(transition=transition))
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(
        _job_payload(strategy=CONFIRMED_TREND_EQUALS)
    )

    assert status is not None
    assert [sent[0] for sent in producer.sent] == ["topic-sync-job-status"]


@pytest.mark.anyio
async def test_signal_kafka_service_skips_malformed_payload_without_status():
    service = SignalKafkaService(FakeSettings(), FakeHandler())
    service._producer = FakeProducer()

    status = await service.process_payload("not-json")

    assert status is None
    assert service._producer.sent == []


@pytest.mark.anyio
async def test_signal_kafka_service_skips_payload_without_execution_id():
    service = SignalKafkaService(FakeSettings(), FakeHandler())
    service._producer = FakeProducer()

    status = await service.process_payload(_job_payload(executionId=""))

    assert status is None
    assert service._producer.sent == []


@pytest.mark.anyio
async def test_signal_kafka_service_publishes_error_status_for_invalid_payload():
    service = SignalKafkaService(FakeSettings(), FakeHandler())
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(_job_payload(symbolKey="HPG"))

    assert status is not None
    assert status.status.value == "ERROR"
    assert status.execution_id == "execution-id"
    assert status.work_type == "SYMBOL"
    assert status.work_key == "HOSE-HPG"
    assert status.records_processed == 0
    assert status.meta_json["recordsProcessed"] == 0
    assert status.meta_json["errorMessage"] == status.error_message
    assert status.meta_json["timeframe"] == "1d"
    assert status.meta_json["strategy"] == "TREND_MOMENTUM_V1"
    assert status.error_message
    assert producer.sent


@pytest.mark.anyio
async def test_signal_kafka_service_publishes_error_status_for_valid_execution_id():
    service = SignalKafkaService(FakeSettings(), FakeHandler(exc=RuntimeError("boom")))
    producer = FakeProducer()
    service._producer = producer

    status = await service.process_payload(_job_payload())

    assert status is not None
    assert status.status.value == "ERROR"
    assert status.execution_id == "execution-id"
    assert producer.sent


@pytest.mark.anyio
@pytest.mark.parametrize(
    "case", ["work", "postgres", "no-reader", "missing-partition", "manifest-mismatch"]
)
async def test_outcome_loader_uses_frozen_work_readiness_and_cutoff(case):
    from py_common.storage.output_readiness import PostgresMetadataReader

    day = date(2026, 11, 2)
    settings = FakeSettings()
    settings.output_readiness_mode = (
        "manifest" if case in {"work", "manifest-mismatch"} else "postgres"
    )
    storage = AsyncMock()
    frame = pd.DataFrame(
        {"date": [date(2026, 10, 30), day, date(2026, 11, 3)], "ad_close": [1, 2, 999]}
    )
    storage.read_bound_dataframe.return_value = frame
    parameters = {
        "source": "ANALYZER",
        "timeframe": "1d",
        "strategy": "TREND_MOMENTUM_V1",
    }
    payload = {
        "jobDefinitionId": "definition",
        "executionId": "execution",
        "source": "ANALYZER",
        "jobType": "EVALUATE_SIGNALS",
        "workType": "EXCHANGE",
        "workKey": "HOSE",
        "exchange": "HOSE",
        "timeframe": "1d",
        "strategy": "TREND_MOMENTUM_V1",
        "businessDate": day.isoformat(),
        "parameters": parameters,
        "atomicWorkId": atomic_work_id(
            "EVALUATE_SIGNALS", "EXCHANGE", "HOSE", day, parameters
        ),
    }
    proof = SimpleNamespace(
        path="canonical-eod", status="READY", dataVersion="sha256:" + "a" * 64
    )
    signal_proof = SimpleNamespace(
        path="signals/trend_momentum_v1/1d/hose.parquet",
        status="READY",
        dataVersion="sha256:" + "b" * 64,
    )
    document = SimpleNamespace(
        resolve=lambda dataset, _partition: (
            None
            if case == "missing-partition"
            else signal_proof
            if dataset == "signals"
            else proof
        )
    )
    reader = (
        None
        if case == "no-reader"
        else SimpleNamespace(read=AsyncMock(return_value=document))
    )
    if case == "work":
        payload["metadata"] = {"outputCompletion": {}, "approvedInputs": []}
        reader = PostgresMetadataReader(
            "http://platform/api/v1/jobs/output-readiness", "test"
        )
        reader.read = AsyncMock(
            side_effect=AssertionError("Latest partition must not be used")
        )
        reader.read_for = AsyncMock(return_value=document)
    if case == "manifest-mismatch":
        payload["metadata"] = {"outputCompletion": {}}
    evaluator = SignalOutcomeEvaluator(settings, storage, reader)

    async def evaluate_history(path, loader, **kwargs):
        selected = await loader("HOSE-HPG")
        assert selected["ad_close"].tolist() == [1, 2]
        return SignalOutcomeEvaluation(1, 0, {})

    evaluator._history_repository.update_outcomes = AsyncMock(
        side_effect=evaluate_history
    )
    if case in {"no-reader", "missing-partition", "manifest-mismatch"}:
        with pytest.raises((ValueError, ManifestInvalidError)):
            await evaluator.evaluate(payload)
        storage.read_bound_dataframe.assert_not_awaited()
    else:
        await evaluator.evaluate(payload)
        storage.read_bound_dataframe.assert_awaited_once_with(
            "eod", proof, proof.dataVersion
        )
        storage.read_dataframe.assert_not_awaited()
