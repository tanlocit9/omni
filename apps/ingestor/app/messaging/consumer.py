from __future__ import annotations

import asyncio
import logging

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from py_common.config import ConsumerGroup
from py_common.kafka import KafkaClientFactory
from py_common.kafka.processing import consume_job_records
from py_common.messaging import JobStatusMessage, JobStatusPublisher
from py_common.messaging.lifecycle import running_status
from py_common.storage.adapters import create_minio_client
from py_common.storage.adapters.minio import MinioStorageAdapter
from py_common.storage.exceptions import StorageValidationError
from py_common.storage.immutable_publication import ImmutableDatasetPublisher
from py_common.storage.parquet import ParquetStorage
from py_common.storage.ports import ReadableStorage, WritableStorage
from py_common.storage.providers import StorageProvider
from py_common.storage.registry import StorageProviderRegistry

from app.handlers.intraday_eod import process_intraday_eod_message
from app.handlers.stock_prices import process_stock_price_message
from app.handlers.symbols import process_sync_symbols_message
from app.handlers.vsdc_listings import consume_listing_requests
from app.settings import Settings, settings
from app.stocks.base import StockClient
from app.stocks.client_factory import close_cached_clients, get_or_create_client

logger = logging.getLogger(__name__)


class IngestorKafkaRoutingService:
    """Kafka lifecycle and topic router for ingestor jobs."""

    def __init__(self, app_settings: Settings = settings) -> None:
        self._settings = app_settings
        self._consumers: list[AIOKafkaConsumer] = []
        self._listing_consumer: AIOKafkaConsumer | None = None
        self._producer: AIOKafkaProducer | None = None
        self._status_publisher: JobStatusPublisher | None = None
        self._default_client: StockClient | None = None
        self._parquet_storage: ParquetStorage | None = None
        self._immutable_publisher: ImmutableDatasetPublisher | None = None
        self._ready = False

    @property
    def is_running(self) -> bool:
        return self._ready

    async def run(self) -> None:
        logger.info(
            "Starting ingestor consume loop (topics=%s,%s statusTopic=%s "
            "bootstrap=%s bucket=%s defaultStockSource=%s)",
            self._settings.topic_sync_stock_prices,
            self._settings.topic_sync_symbols,
            self._settings.sync_job_status_topic,
            self._settings.kafka.bootstrap_servers,
            self._settings.minio.bucket,
            self._settings.default_stock_source,
        )
        try:
            self._default_client = get_or_create_client(
                self._settings.default_stock_source
            )
            self._consumers, self._producer = await self._start_kafka_clients()
            self._status_publisher = JobStatusPublisher(
                self._producer, self._settings.sync_job_status_topic, "ingestor"
            )
            (
                self._parquet_storage,
                self._immutable_publisher,
            ) = await self._create_storage()
            logger.info("Ingestor waiting for Kafka messages")
            self._ready = True
            await self._consume_jobs()
        except asyncio.CancelledError:
            logger.info("Kafka consumer loop cancelled, shutting down.")
            raise
        finally:
            await self.stop()

    async def _consume_jobs(self) -> None:
        tasks = [
            asyncio.create_task(self._consume(consumer)) for consumer in self._consumers
        ]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def stop(self) -> None:
        self._ready = False
        try:
            await self._stop_kafka_clients(self._consumers, self._producer)
        finally:
            await close_cached_clients()

    async def _consume(self, consumer: AIOKafkaConsumer) -> None:
        if consumer is self._listing_consumer:
            assert self._producer is not None
            await consume_listing_requests(
                consumer, self._producer, self._settings.topics.topic_import_listings
            )
        else:
            await consume_job_records(consumer, self._route_message)

    @staticmethod
    async def _stop_kafka_clients(
        consumers: list[AIOKafkaConsumer], producer: AIOKafkaProducer | None
    ) -> None:
        try:
            results = await asyncio.gather(
                *(consumer.stop() for consumer in consumers),
                return_exceptions=True,
            )
            for result in results:
                if isinstance(result, BaseException):
                    raise result
        finally:
            if producer is not None:
                await producer.stop()

    async def _start_kafka_clients(
        self,
    ) -> tuple[list[AIOKafkaConsumer], AIOKafkaProducer]:
        topic_subscriptions = (
            [self._settings.topic_sync_symbols],
            [
                self._settings.topic_sync_stock_prices,
                self._settings.topic_sync_intraday_eod,
            ],
        )
        group_id = ConsumerGroup.INGESTOR.for_topic("sync-jobs")
        while True:
            consumers: list[AIOKafkaConsumer] = []
            producer: AIOKafkaProducer | None = None
            try:
                for topics in topic_subscriptions:
                    consumers.append(
                        KafkaClientFactory.create_consumer(
                            self._settings.kafka, topics, group_id=group_id
                        )
                    )
                listing_consumer = KafkaClientFactory.create_consumer(
                    self._settings.kafka,
                    self._settings.topics.topic_sync_listings,
                    group_id=ConsumerGroup.INGESTOR.for_topic("listing-sync"),
                )
                consumers.append(listing_consumer)
                producer = KafkaClientFactory.create_producer(self._settings.kafka)
                for consumer in consumers:
                    await consumer.start()
                await producer.start()
                self._listing_consumer = listing_consumer
                return consumers, producer
            except (Exception, asyncio.CancelledError) as exc:
                logger.warning(
                    "Kafka not ready, retrying in %ds... (%s)",
                    self._settings.kafka_retry_interval_seconds,
                    exc,
                )
                await self._stop_kafka_clients(consumers, producer)
                if isinstance(exc, asyncio.CancelledError):
                    raise
                await asyncio.sleep(self._settings.kafka_retry_interval_seconds)

    async def _create_storage(self) -> tuple[ParquetStorage, ImmutableDatasetPublisher]:
        registry = create_storage_registry(self._settings)
        try:
            await registry.validate_all(fail_fast=True)
        except StorageValidationError as e:
            logger.critical("Storage validation failed: %s", e)
            raise
        minio_adapter = registry.get_adapter(StorageProvider.MINIO)
        await minio_adapter.ensure_bucket(self._settings.minio.bucket)
        parquet = ParquetStorage(
            registry=registry,
            provider=StorageProvider.MINIO,
            bucket=self._settings.minio.bucket,
            snapshot_paths=self._settings.stock_data_paths,
        )
        publisher = ImmutableDatasetPublisher(
            registry.get_port(StorageProvider.MINIO, ReadableStorage),
            registry.get_port(StorageProvider.MINIO, WritableStorage),
            self._settings.minio.bucket,
        )
        return parquet, publisher

    async def _route_message(self, msg) -> JobStatusMessage:
        assert self._producer is not None
        assert self._status_publisher is not None
        assert self._default_client is not None
        assert self._parquet_storage is not None
        assert self._immutable_publisher is not None

        started = running_status(msg.value)
        if started is not None:
            await self._status_publisher.publish(started)

        if msg.topic == self._settings.topic_sync_intraday_eod:
            return await process_intraday_eod_message(
                msg.value,
                self._status_publisher,
                self._immutable_publisher,
                self._parquet_storage,
            )
        if msg.topic == self._settings.topic_sync_symbols:
            return await process_sync_symbols_message(
                msg.value,
                self._producer,
                self._status_publisher,
                self._default_client,
                self._parquet_storage,
            )
        return await process_stock_price_message(
            msg.value,
            self._status_publisher,
            self._default_client,
            self._parquet_storage,
        )


def create_storage_registry(
    app_settings: Settings = settings,
) -> StorageProviderRegistry:
    minio_client = create_minio_client(app_settings.minio)
    minio_adapter = MinioStorageAdapter(minio_client)
    return StorageProviderRegistry([minio_adapter])


async def consume_loop() -> None:
    await IngestorKafkaRoutingService(settings).run()
