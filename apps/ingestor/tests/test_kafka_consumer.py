import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from aiokafka import TopicPartition
from py_common.config import ConsumerGroup

from app.kafka_consumer import consume_loop
from app.messaging.consumer import IngestorKafkaRoutingService


@pytest.mark.anyio
@pytest.mark.parametrize("start_ack_fails", [False, True])
async def test_ingestor_confirms_worker_start_before_stock_handler(start_ack_fails):
    import json
    from uuid import uuid4

    from py_common.messaging import JobStatus

    config = SimpleNamespace(
        topic_sync_symbols="symbols",
        topic_sync_stock_prices="prices",
        topic_sync_intraday_eod="intraday",
    )
    service = IngestorKafkaRoutingService(config)
    service._producer = object()
    service._default_client = object()
    service._parquet_storage = object()
    service._immutable_publisher = object()
    events = []

    async def publish(started):
        assert started.status == JobStatus.RUNNING
        assert started.finished_at is None
        events.append("start-ack")
        if start_ack_fails:
            raise RuntimeError("start unavailable")

    async def handle(*args):
        events.append("handler")

    service._status_publisher = SimpleNamespace(publish=AsyncMock(side_effect=publish))
    raw = {
        "jobDefinitionId": str(uuid4()),
        "executionId": str(uuid4()),
        "workType": "SYMBOL",
        "workKey": "HOSE-HPG",
    }
    msg = SimpleNamespace(topic="prices", value=json.dumps(raw).encode())
    with pytest.MonkeyPatch.context() as patcher:
        handler = AsyncMock(side_effect=handle)
        patcher.setattr("app.messaging.consumer.process_stock_price_message", handler)
        if start_ack_fails:
            with pytest.raises(RuntimeError, match="start unavailable"):
                await service._route_message(msg)
            handler.assert_not_awaited()
        else:
            await service._route_message(msg)
            assert events == ["start-ack", "handler"]


def test_kafka_consumer_exports_consume_loop():
    assert callable(consume_loop)


@pytest.mark.anyio
async def test_ingestor_routing_service_dispatches_symbol_topic():
    settings = SimpleNamespace(
        topic_sync_symbols="topic-sync-symbols",
        topic_sync_stock_prices="topic-sync-stock-prices",
        topic_sync_intraday_eod="topic-sync-intraday-eod",
    )
    service = IngestorKafkaRoutingService(settings)
    service._producer = object()
    service._status_publisher = object()
    service._default_client = object()
    service._parquet_storage = object()
    service._immutable_publisher = object()
    service._settings = settings
    message = SimpleNamespace(
        topic="topic-sync-symbols",
        partition=0,
        offset=1,
        key=b"HOSE",
        value=b"{}",
    )

    with pytest.MonkeyPatch.context() as monkeypatch:
        stock_handler = AsyncMock()
        symbol_handler = AsyncMock()
        monkeypatch.setattr(
            "app.messaging.consumer.process_stock_price_message",
            stock_handler,
        )
        monkeypatch.setattr(
            "app.messaging.consumer.process_sync_symbols_message",
            symbol_handler,
        )

        await service._route_message(message)

    symbol_handler.assert_awaited_once_with(
        b"{}",
        service._producer,
        service._status_publisher,
        service._default_client,
        service._parquet_storage,
    )
    stock_handler.assert_not_awaited()


@pytest.mark.anyio
async def test_ingestor_routing_service_dispatches_stock_price_topic():
    settings = SimpleNamespace(
        topic_sync_symbols="topic-sync-symbols",
        topic_sync_stock_prices="topic-sync-stock-prices",
        topic_sync_intraday_eod="topic-sync-intraday-eod",
    )
    service = IngestorKafkaRoutingService(settings)
    service._producer = object()
    service._status_publisher = object()
    service._default_client = object()
    service._parquet_storage = object()
    service._immutable_publisher = object()
    service._settings = settings
    message = SimpleNamespace(
        topic="topic-sync-stock-prices",
        partition=0,
        offset=1,
        key=b"HOSE-FPT",
        value=b"{}",
    )

    with pytest.MonkeyPatch.context() as monkeypatch:
        stock_handler = AsyncMock()
        symbol_handler = AsyncMock()
        monkeypatch.setattr(
            "app.messaging.consumer.process_stock_price_message",
            stock_handler,
        )
        monkeypatch.setattr(
            "app.messaging.consumer.process_sync_symbols_message",
            symbol_handler,
        )

        await service._route_message(message)

    stock_handler.assert_awaited_once_with(
        b"{}",
        service._status_publisher,
        service._default_client,
        service._parquet_storage,
    )
    symbol_handler.assert_not_awaited()


def kafka_settings():
    from py_common.config.paths import StockDataPaths

    return SimpleNamespace(
        stock_data_paths=StockDataPaths.from_config({}),
        topic_sync_symbols="topic-sync-symbols",
        topic_sync_stock_prices="topic-sync-stock-prices",
        topic_sync_intraday_eod="topic-sync-intraday-eod",
        sync_job_status_topic="statuses",
        kafka=SimpleNamespace(bootstrap_servers="unused"),
        minio=SimpleNamespace(bucket="unused"),
        default_stock_source="test",
        kafka_retry_interval_seconds=0,
        topics=SimpleNamespace(
            topic_sync_listings="topic-sync-listings",
            topic_import_listings="topic-import-listings",
        ),
    )


class Consumer:
    def __init__(self, records):
        self.records = iter(records)
        self.commit = AsyncMock()
        self.stop = AsyncMock()
        self.start = AsyncMock()
        self.getmany = AsyncMock(side_effect=AssertionError("startup must not poll"))

    def __aiter__(self):
        return self

    async def __anext__(self):
        msg = next(self.records, None)
        if msg is None:
            raise StopAsyncIteration
        return msg


@pytest.mark.anyio
async def test_startup_retains_first_batch_and_retries_client_start_failure(
    monkeypatch,
):
    service = IngestorKafkaRoutingService(kafka_settings())
    first, failed, abandoned_listings, symbols, prices, listings = (
        Consumer([]) for _ in range(6)
    )
    producer = AsyncMock()
    failed.start.side_effect = RuntimeError("broker unavailable")
    factory = "app.messaging.consumer.KafkaClientFactory."
    create_consumer = Mock(
        side_effect=[first, failed, abandoned_listings, symbols, prices, listings]
    )
    monkeypatch.setattr(factory + "create_consumer", create_consumer)
    monkeypatch.setattr(factory + "create_producer", Mock(return_value=producer))
    actual_consumers, actual_producer = await service._start_kafka_clients()
    assert (
        actual_consumers == [symbols, prices, listings] and actual_producer is producer
    )
    assert [call.args[1] for call in create_consumer.call_args_list] == [
        ["topic-sync-symbols"],
        ["topic-sync-stock-prices", "topic-sync-intraday-eod"],
        "topic-sync-listings",
    ] * 2
    assert {call.kwargs["group_id"] for call in create_consumer.call_args_list} == {
        ConsumerGroup.INGESTOR.for_topic("sync-jobs"),
        ConsumerGroup.INGESTOR.for_topic("listing-sync"),
    }
    for abandoned in (first, failed, abandoned_listings):
        abandoned.stop.assert_awaited_once()
    for consumer in (first, failed, abandoned_listings, symbols, prices, listings):
        consumer.getmany.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "topic",
    ["topic-sync-symbols", "topic-sync-stock-prices", "topic-sync-intraday-eod"],
)
@pytest.mark.parametrize("publish_fails", [False, True])
async def test_run_commits_first_record_only_after_handler_status_ack(
    monkeypatch, topic, publish_fails
):
    from py_common.messaging import JobStatusMessage, utc_now

    message = SimpleNamespace(topic=topic, partition=1, offset=7, value=b"{}")
    consumer = Consumer([message])
    producer = AsyncMock()
    service = IngestorKafkaRoutingService(kafka_settings())
    service._start_kafka_clients = AsyncMock(return_value=([consumer], producer))
    service._create_storage = AsyncMock(return_value=(object(), object()))
    monkeypatch.setattr("app.messaging.consumer.get_or_create_client", Mock())
    close = AsyncMock()
    monkeypatch.setattr("app.messaging.consumer.close_cached_clients", close)

    async def handler(*args):
        consumer.commit.assert_not_awaited()
        if publish_fails:
            raise RuntimeError("status not acknowledged")
        return JobStatusMessage(
            execution_id="00000000-0000-0000-0000-000000000001",
            work_type="GLOBAL",
            work_key="test",
            status="SUCCESS",
            started_at=utc_now(),
            finished_at=utc_now(),
        )

    for name in (
        "process_sync_symbols_message",
        "process_stock_price_message",
        "process_intraday_eod_message",
    ):
        monkeypatch.setattr("app.messaging.consumer." + name, handler)
    if publish_fails:
        with pytest.raises(RuntimeError, match="status not acknowledged"):
            await service.run()
        consumer.commit.assert_not_awaited()
    else:
        await service.run()
        consumer.commit.assert_awaited_once_with({TopicPartition(topic, 1): 8})
    consumer.getmany.assert_not_awaited()
    consumer.stop.assert_awaited_once()
    producer.stop.assert_awaited_once()
    close.assert_awaited_once()


@pytest.mark.anyio
async def test_storage_startup_failure_also_closes_started_kafka_clients(monkeypatch):
    service = IngestorKafkaRoutingService(kafka_settings())
    consumer, producer = Consumer([]), AsyncMock()
    service._start_kafka_clients = AsyncMock(return_value=([consumer], producer))
    service._create_storage = AsyncMock(side_effect=RuntimeError("storage unavailable"))
    monkeypatch.setattr("app.messaging.consumer.get_or_create_client", Mock())
    monkeypatch.setattr("app.messaging.consumer.close_cached_clients", AsyncMock())
    with pytest.raises(RuntimeError, match="storage unavailable"):
        await service.run()
    consumer.stop.assert_awaited_once()
    producer.stop.assert_awaited_once()


@pytest.mark.anyio
async def test_cancelled_handler_does_not_commit_and_closes_clients(monkeypatch):
    service = IngestorKafkaRoutingService(kafka_settings())
    consumer, producer = (
        Consumer([SimpleNamespace(topic="jobs", partition=0, offset=0)]),
        AsyncMock(),
    )
    service._start_kafka_clients = AsyncMock(return_value=([consumer], producer))
    service._create_storage = AsyncMock(return_value=(object(), object()))
    service._route_message = AsyncMock(side_effect=asyncio.CancelledError())
    monkeypatch.setattr("app.messaging.consumer.get_or_create_client", Mock())
    monkeypatch.setattr("app.messaging.consumer.close_cached_clients", AsyncMock())
    with pytest.raises(asyncio.CancelledError):
        await service.run()
    consumer.commit.assert_not_awaited()
    consumer.stop.assert_awaited_once()
    producer.stop.assert_awaited_once()


@pytest.mark.anyio
async def test_stop_without_started_clients_still_closes_cached_providers(monkeypatch):
    close = AsyncMock()
    monkeypatch.setattr("app.messaging.consumer.close_cached_clients", close)
    await IngestorKafkaRoutingService(kafka_settings()).stop()
    close.assert_awaited_once()


@pytest.mark.anyio
async def test_cancel_during_initial_kafka_connection_closes_all_owned_resources(
    monkeypatch,
):
    service = IngestorKafkaRoutingService(kafka_settings())
    consumer, other, listings, producer = (
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
    )
    consumer.start.side_effect = asyncio.CancelledError()
    close = AsyncMock()
    monkeypatch.setattr("app.messaging.consumer.get_or_create_client", Mock())
    monkeypatch.setattr("app.messaging.consumer.close_cached_clients", close)
    monkeypatch.setattr(
        "app.messaging.consumer.KafkaClientFactory.create_consumer",
        Mock(side_effect=[consumer, other, listings]),
    )
    monkeypatch.setattr(
        "app.messaging.consumer.KafkaClientFactory.create_producer",
        Mock(return_value=producer),
    )
    with pytest.raises(asyncio.CancelledError):
        await service.run()
    assert not service.is_running
    other.stop.assert_awaited_once()
    listings.stop.assert_awaited_once()
    consumer.stop.assert_awaited_once()
    producer.stop.assert_awaited_once()
    close.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("failure", ["consumer", "producer"])
async def test_client_construction_failure_retries_without_polling_or_leaking(
    monkeypatch, failure
):
    service = IngestorKafkaRoutingService(kafka_settings())
    first, abandoned_prices, abandoned_listings, symbols, prices, listings = (
        Consumer([]) for _ in range(6)
    )
    producer = AsyncMock()
    factory = "app.messaging.consumer.KafkaClientFactory."
    make_consumer = Mock(
        side_effect=[RuntimeError("construct"), symbols, prices, listings]
        if failure == "consumer"
        else [first, abandoned_prices, abandoned_listings, symbols, prices, listings]
    )
    make_producer = Mock(
        side_effect=[RuntimeError("construct"), producer]
        if failure == "producer"
        else [producer]
    )
    monkeypatch.setattr(factory + "create_consumer", make_consumer)
    monkeypatch.setattr(factory + "create_producer", make_producer)
    assert await service._start_kafka_clients() == (
        [symbols, prices, listings],
        producer,
    )
    if failure == "producer":
        first.stop.assert_awaited_once()
        abandoned_prices.stop.assert_awaited_once()
        abandoned_listings.stop.assert_awaited_once()
    symbols.getmany.assert_not_awaited()
    prices.getmany.assert_not_awaited()


@pytest.mark.anyio
async def test_storage_is_validated_before_consumer_can_publish(monkeypatch):
    service = IngestorKafkaRoutingService(kafka_settings())
    registry = Mock()
    registry.validate_all = AsyncMock()
    adapter = Mock(ensure_bucket=AsyncMock())
    registry.get_adapter.return_value = adapter
    monkeypatch.setattr(
        "app.messaging.consumer.create_storage_registry", Mock(return_value=registry)
    )
    parquet, publisher = await service._create_storage()
    assert parquet is not None and publisher is not None
    registry.validate_all.assert_awaited_once_with(fail_fast=True)
    adapter.ensure_bucket.assert_awaited_once_with("unused")

    from py_common.storage.exceptions import StorageValidationError

    registry.validate_all.side_effect = StorageValidationError(
        "minio", RuntimeError("invalid storage")
    )
    adapter.ensure_bucket.reset_mock()
    with pytest.raises(StorageValidationError):
        await service._create_storage()
    adapter.ensure_bucket.assert_not_awaited()


@pytest.mark.anyio
async def test_symbols_progress_while_price_waits_and_session_failure_cancels_symbols(
    monkeypatch,
):
    from py_common.messaging import JobStatusMessage, utc_now

    settings = kafka_settings()
    symbols = Consumer(
        [
            SimpleNamespace(
                topic=settings.topic_sync_symbols, partition=0, offset=offset
            )
            for offset in (2, 3)
        ]
    )
    prices = Consumer(
        [SimpleNamespace(topic=settings.topic_sync_stock_prices, partition=0, offset=7)]
    )
    producer = AsyncMock()
    service = IngestorKafkaRoutingService(settings)
    service._start_kafka_clients = AsyncMock(return_value=([symbols, prices], producer))
    service._create_storage = AsyncMock(return_value=(object(), object()))
    monkeypatch.setattr("app.messaging.consumer.get_or_create_client", Mock())
    monkeypatch.setattr("app.messaging.consumer.close_cached_clients", AsyncMock())

    price_started = asyncio.Event()
    fail_price = asyncio.Event()
    symbols_waiting = asyncio.Event()
    symbols_cancelled = asyncio.Event()

    async def handle(record):
        if record.topic == settings.topic_sync_stock_prices:
            price_started.set()
            await fail_price.wait()
            raise RuntimeError("price completion failed")
        if record.offset == 3:
            symbols_waiting.set()
            try:
                await asyncio.Event().wait()
            finally:
                symbols_cancelled.set()
        await price_started.wait()
        symbols.commit.assert_not_awaited()
        return JobStatusMessage(
            execution_id="00000000-0000-0000-0000-000000000001",
            work_type="GLOBAL",
            work_key="test",
            status="SUCCESS",
            started_at=utc_now(),
            finished_at=utc_now(),
        )

    service._route_message = handle
    session = asyncio.create_task(service.run())
    try:
        await asyncio.wait_for(symbols_waiting.wait(), timeout=5)
        assert service.is_running
        symbols.commit.assert_awaited_once_with(
            {TopicPartition(settings.topic_sync_symbols, 0): 3}
        )
        prices.commit.assert_not_awaited()
        fail_price.set()
        with pytest.raises(RuntimeError, match="price completion failed"):
            await asyncio.wait_for(session, timeout=5)
        assert symbols_cancelled.is_set()
        symbols.commit.assert_awaited_once()
        prices.commit.assert_not_awaited()
        symbols.stop.assert_awaited_once()
        prices.stop.assert_awaited_once()
        producer.stop.assert_awaited_once()
        assert not service.is_running
    finally:
        if not session.done():
            session.cancel()
            await asyncio.gather(session, return_exceptions=True)
