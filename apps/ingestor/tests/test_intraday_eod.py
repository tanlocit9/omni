from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from app.handlers.intraday_eod import (
    _required_eod_value,
    _validate_parquet,
    normalize_intraday_trades,
    process_intraday_eod_message,
    reconcile_against_eod,
)
from app.messaging.messages import IntradayEodJobMessage
from app.stocks.clients.vci_intraday import VCIIntradayQuoteAdapter


@pytest.fixture
def message() -> IntradayEodJobMessage:
    return IntradayEodJobMessage.model_validate(
        {
            "jobDefinitionId": "job-1",
            "executionId": "exec-1",
            "parentExecutionId": "parent-1",
            "source": "VCI",
            "workType": "SYMBOL",
            "workKey": "HOSE-HPG",
            "symbolKey": "HOSE-HPG",
            "exchange": "HOSE",
            "tradingDate": "2026-09-09",
            "provider": "VCI",
        }
    )


def test_normalizes_redacted_vci_fixture(message: IntradayEodJobMessage) -> None:
    fixture = Path(__file__).parent / "fixtures" / "vci_intraday_normal.json"
    frame = pd.DataFrame(json.loads(fixture.read_text(encoding="utf-8")))

    normalized = normalize_intraday_trades(frame, message)

    assert normalized["provider_id"].tolist() == ["redacted-1", "redacted-2"]
    assert normalized["trade_value"].tolist() == [2660000.0, 5330000.0]
    assert str(normalized["timestamp"].dtype) == "datetime64[us, UTC]"


def test_rejects_provider_timestamp_on_different_local_date(
    message: IntradayEodJobMessage,
) -> None:
    frame = pd.DataFrame(
        [
            {
                "time": "2026-09-08T23:59:59+07:00",
                "price": 10,
                "volume": 1,
                "match_type": "LO",
                "id": "previous-day",
            }
        ]
    )

    with pytest.raises(ValueError, match="local date differs"):
        normalize_intraday_trades(frame, message)


def test_rejects_conflicting_duplicate_provider_id(
    message: IntradayEodJobMessage,
) -> None:
    frame = pd.DataFrame(
        [
            {
                "time": "2026-09-09T09:15:00+07:00",
                "price": 10,
                "volume": 1,
                "match_type": "LO",
                "id": "same",
            },
            {
                "time": "2026-09-09T09:15:00+07:00",
                "price": 11,
                "volume": 1,
                "match_type": "LO",
                "id": "same",
            },
        ]
    )

    with pytest.raises(ValueError, match="Conflicting duplicate"):
        normalize_intraday_trades(frame, message)


def test_reconciliation_ready_against_canonical_eod(
    message: IntradayEodJobMessage,
) -> None:
    normalized = pd.DataFrame(
        {
            "price": [10.0, 10.0],
            "volume": [100.0, 200.0],
            "trade_value": [1000.0, 2000.0],
        }
    )
    eod = pd.DataFrame(
        [
            {
                "date": "2026-09-09",
                "ad_close": 10.0,
                "total_volume": 300.0,
                "nm_value": 3000.0,
            }
        ]
    )

    result = reconcile_against_eod(normalized, eod, message)

    assert result.status.value == "READY"


def test_reconciliation_rejects_large_difference(
    message: IntradayEodJobMessage,
) -> None:
    normalized = pd.DataFrame(
        {
            "price": [10.0],
            "volume": [100.0],
            "trade_value": [1000.0],
        }
    )
    eod = pd.DataFrame(
        [
            {
                "date": "2026-09-09",
                "ad_close": 12.0,
                "total_volume": 300.0,
                "nm_value": 3600.0,
            }
        ]
    )

    result = reconcile_against_eod(normalized, eod, message)

    assert result.status.value == "REJECTED"


def test_reconciliation_requires_exact_eod_trading_date(
    message: IntradayEodJobMessage,
) -> None:
    normalized = pd.DataFrame({"price": [10.0], "volume": [1.0], "trade_value": [10.0]})
    eod = pd.DataFrame(
        [
            {
                "date": "2026-09-08",
                "ad_close": 10.0,
                "total_volume": 1.0,
                "nm_value": 10.0,
            }
        ]
    )

    with pytest.raises(ValueError, match="unavailable or ambiguous"):
        reconcile_against_eod(normalized, eod, message)


@pytest.mark.anyio
async def test_intraday_adapter_calls_vci_provider_without_page_argument() -> None:
    provider_calls: list[dict[str, int]] = []
    factory_calls: list[dict[str, str]] = []
    expected = pd.DataFrame([{"time": "2026-09-09T09:15:00+07:00"}])

    class Provider:
        def intraday(self, **kwargs):
            provider_calls.append(kwargs)
            return expected

    class Quote:
        provider = Provider()

        def intraday(self, **kwargs):
            raise AssertionError("public vnstock facade must not be called")

    def quote_factory(**kwargs):
        factory_calls.append(kwargs)
        return Quote()

    adapter = VCIIntradayQuoteAdapter(quote_factory)

    result = await adapter.fetch_session("HPG", date(2026, 9, 9))

    assert factory_calls == [{"symbol": "HPG", "source": "VCI"}]
    assert provider_calls == [{"page_size": 30_000}]
    pd.testing.assert_frame_equal(result, expected)


@pytest.mark.anyio
async def test_intraday_adapter_rejects_response_at_row_limit() -> None:
    class Provider:
        def intraday(self, *, page_size: int) -> pd.DataFrame:
            return pd.DataFrame({"price": [10.0] * page_size})

    class Quote:
        provider = Provider()

    adapter = VCIIntradayQuoteAdapter(lambda **kwargs: Quote())

    with pytest.raises(ValueError, match="reached the 30000-row limit"):
        await adapter.fetch_session("HPG", date(2026, 9, 9))


@pytest.mark.anyio
async def test_intraday_adapter_rejects_missing_provider_api() -> None:
    adapter = VCIIntradayQuoteAdapter(lambda **kwargs: object())

    with pytest.raises(RuntimeError, match="provider intraday API is unavailable"):
        await adapter.fetch_session("HPG", date(2026, 9, 9))


def test_normalization_empty_missing_fields_and_exact_duplicate(
    message: IntradayEodJobMessage,
) -> None:
    assert normalize_intraday_trades(pd.DataFrame(), message).empty
    with pytest.raises(ValueError, match="Missing required"):
        normalize_intraday_trades(pd.DataFrame([{"time": "2026-09-09"}]), message)
    duplicate = pd.DataFrame(
        [
            {
                "time": "2026-09-09T09:15:00+07:00",
                "price": 10,
                "volume": 1,
                "match_type": "LO",
                "id": "same",
            },
            {
                "time": "2026-09-09T09:15:00+07:00",
                "price": 10,
                "volume": 1,
                "match_type": "LO",
                "id": "same",
            },
        ]
    )
    assert len(normalize_intraday_trades(duplicate, message)) == 1


def test_reconciliation_rejects_missing_ambiguous_and_incomplete_eod(
    message: IntradayEodJobMessage,
) -> None:
    normalized = pd.DataFrame({"price": [10], "volume": [1], "trade_value": [10]})
    with pytest.raises(ValueError, match="unavailable"):
        reconcile_against_eod(normalized, None, message)
    duplicate = pd.DataFrame(
        [
            {"date": "2026-09-09", "close": 10, "volume": 1, "value": 10},
            {"date": "2026-09-09", "close": 10, "volume": 1, "value": 10},
        ]
    )
    with pytest.raises(ValueError, match="ambiguous"):
        reconcile_against_eod(normalized, duplicate, message)
    with pytest.raises(ValueError, match="close unavailable"):
        _required_eod_value(pd.Series({"close": None}), ("close",), "close")


def test_parquet_validation_rejects_row_count_mismatch(
    message: IntradayEodJobMessage,
) -> None:
    normalized = normalize_intraday_trades(
        pd.DataFrame(
            [
                {
                    "time": "2026-09-09T09:15:00+07:00",
                    "price": 10,
                    "volume": 1,
                    "match_type": "LO",
                    "id": "one",
                }
            ]
        ),
        message,
    )
    from py_common.storage.parquet import ParquetCodec

    with pytest.raises(ValueError, match="row count"):
        _validate_parquet(ParquetCodec.encode(normalized), 2)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("override", "error"),
    [
        ({"provider": "VND"}, "supports HOSE"),
        ({"exchange": "HNX"}, "symbolKey exchange must match exchange"),
    ],
)
async def test_handler_rejects_unsupported_routing_and_publishes_error(
    message: IntradayEodJobMessage,
    override: dict[str, str],
    error: str,
) -> None:
    class StatusPublisher:
        published = []

        async def publish(self, status, key=None):
            self.published.append((status, key))

    class Unexpected:
        def __getattr__(self, name):
            raise AssertionError(f"unexpected dependency call: {name}")

    status_publisher = StatusPublisher()
    payload = message.model_dump(by_alias=True, mode="json") | override
    status = await process_intraday_eod_message(
        payload, status_publisher, Unexpected(), Unexpected(), Unexpected()
    )

    assert status.status.value == "ERROR"
    assert error in status.error_message
    assert status_publisher.published == [(status, "HOSE-HPG")]
