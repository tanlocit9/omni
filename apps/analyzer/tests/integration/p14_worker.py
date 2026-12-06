"""Actual Analyzer metadata/indicator workers over disposable Kafka and MinIO."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from py_common.config.models import KafkaSettings, MinioSettings
from py_common.messaging import atomic_work as atomic_contract
from py_common.storage.adapters import create_minio_client
from py_common.storage.adapters.minio import MinioStorageAdapter
from py_common.storage.dataset_registry import OMNI_DATASET_REGISTRY
from py_common.storage.global_metadata import GlobalMetadataReader, GlobalMetadataWriter
from py_common.storage.metadata_sync import MetadataSynchronizer
from py_common.storage.output_readiness import metadata_reader
from py_common.storage.output_reconciliation import OutputReconciler
from py_common.storage.parquet import ParquetStorage
from py_common.storage.providers import StorageProvider
from py_common.storage.registry import StorageProviderRegistry

from app.indicators.handler import IndicatorJobHandler
from app.indicators.kafka import IndicatorKafkaService
from app.indicators.messages import IndicatorJobMessage
from app.metadata.handler import MetadataSyncJobHandler
from app.metadata.kafka import MetadataSyncKafkaService
from app.settings import AppSettings
from app.signals.handler import SignalJobHandler
from app.signals.intraday_confirmation import PostgresIntradayDatasetResolver
from app.signals.kafka import SignalKafkaService


async def main():
    config = json.loads(Path(sys.argv[1]).read_text())
    if "businessDate" in config:
        day = date.fromisoformat(config["businessDate"])

        class SnapshotClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.now(tz).replace(
                    year=day.year, month=day.month, day=day.day
                )

        # Keep catalog/metadata "current snapshot" checks on the accepted fixture day.
        atomic_contract.datetime = SnapshotClock
    settings = AppSettings(
        kafka=KafkaSettings(bootstrap_servers=config["kafka"]),
        minio=MinioSettings(
            endpoint=config["minio"],
            access_key=config["accessKey"],
            secret_key=config["secretKey"],
            bucket=config["bucket"],
            secure=False,
        ),
    )
    assert settings.kafka.bootstrap_servers == config["kafka"], (
        "Kafka isolation mismatch"
    )
    assert settings.minio.endpoint == config["minio"], "MinIO isolation mismatch"
    assert settings.minio.bucket == config["bucket"], "Bucket isolation mismatch"
    if "outputReadinessUrl" in config:
        settings.output_readiness_mode = config.get("workerMetadataMode", "postgres")
        settings.output_readiness_api_url = config["outputReadinessUrl"]
        from pydantic import SecretStr

        settings.output_readiness_api_token = SecretStr(config["outputReadinessToken"])
        settings.output_readiness_reconcile_token = SecretStr(
            config["outputReadinessReconcileToken"]
        )
    adapter = MinioStorageAdapter(create_minio_client(settings.minio))
    await adapter.ensure_bucket(settings.minio.bucket)
    registry = StorageProviderRegistry([adapter])
    await registry.validate_all(fail_fast=True)
    parquet = ParquetStorage(
        registry=registry, provider=StorageProvider.MINIO, bucket=settings.minio.bucket
    )
    if "outputReadinessUrl" in config:
        reader = metadata_reader(settings, adapter, parquet=parquet)
        synchronizer = OutputReconciler(settings, reader, parquet, backfill=False)
    else:
        # Historical non-enrolled fixtures are separate from PostgreSQL-only I10.
        reader = GlobalMetadataReader(adapter, settings.minio.bucket)
        synchronizer = MetadataSynchronizer(
            readable=adapter,
            listable=adapter,
            reader=reader,
            writer=GlobalMetadataWriter(adapter, adapter, settings.minio.bucket),
            registry=OMNI_DATASET_REGISTRY,
            bucket=settings.minio.bucket,
        )
    metadata = MetadataSyncKafkaService(settings, MetadataSyncJobHandler(synchronizer))
    handler = IndicatorJobHandler(
        settings,
        parquet,
        metadata_reader(settings, adapter, parquet=parquet)
        if "outputReadinessUrl" in config
        else reader,
    )
    control = (
        Path(config["overlapControlDir"]) if "overlapControlDir" in config else None
    )
    if control:
        actual_handle = handler.handle

        async def gated_handle(payload):
            execution = payload["executionId"]
            entered = control / f"entered-{execution}.json"
            attempts = (
                json.loads(entered.read_text())["attempts"] if entered.exists() else 0
            )
            write_marker(entered, {"executionId": execution, "attempts": attempts + 1})
            while not (control / "release-indicators").exists():
                await asyncio.sleep(0.05)
            return await actual_handle(payload)

        handler.handle = gated_handle
    indicators = IndicatorKafkaService(settings, handler)
    if os.environ.get("OMNI_INDICATOR_BENCHMARK") == "1":
        from p14_indicator_benchmark import consume_cohorts

        async def benchmark_loop():
            await consume_cohorts(
                indicators, handler, Path(config["providerControlDir"])
            )

        indicators._consume_loop = benchmark_loop
    if os.environ.get("OMNI_INDICATOR_RUNTIME_PILOT") == "1":
        observe_runtime_indicators(
            indicators, handler, Path(config["providerControlDir"])
        )
    if control:
        actual_process = indicators.process_payload

        async def observed_process(payload):
            # Enrolled success publishes through the registration/completion bundle,
            # not publish_status. Observe its returned, acknowledged terminal result.
            status = await actual_process(payload)
            if status is None:
                return None
            if status.status == "SUCCESS":
                raw = (
                    json.loads(payload)
                    if isinstance(payload, (str, bytes))
                    else payload
                )
                message = IndicatorJobMessage.model_validate(raw)
                exchange, code = message.parse_symbol_key()
                path = handler._build_indicators_path(
                    message.indicator_source,
                    message.timeframe,
                    exchange.lower(),
                    code.lower(),
                )
                # Observe persisted output after the publication context closes;
                # an in-handler read would read the frozen pre-write storage base.
                frame = await parquet.read_dataframe(path)
                write_marker(
                    control / f"output-{status.execution_id}.json",
                    {
                        "rows": len(frame),
                        "inputVersions": sorted(
                            frame["eod_data_version"].dropna().unique().tolist()
                        ),
                    },
                )
            marker = control / f"ack-{status.execution_id}.json"
            attempts = (
                json.loads(marker.read_text())["attempts"] if marker.exists() else 0
            )
            write_marker(
                marker,
                {
                    "attempts": attempts + 1,
                    "status": status.status,
                    "errorMessage": status.error_message,
                },
            )
            return status

        indicators.process_payload = observed_process
    await metadata.start()
    await indicators.start()
    signals = SignalKafkaService(
        settings,
        SignalJobHandler(
            settings,
            parquet,
            metadata_reader(settings, adapter, parquet=parquet)
            if "outputReadinessUrl" in config
            else reader,
            PostgresIntradayDatasetResolver(),
        ),
    )
    await signals.start()
    try:
        # A failed consumer must fail the fixture process, not silently look alive.
        await asyncio.gather(metadata._task, indicators._task, signals._task)
    finally:
        await asyncio.gather(
            metadata.stop(), indicators.stop(), signals.stop(), return_exceptions=True
        )


def write_marker(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value))
    temporary.replace(path)


def observe_runtime_indicators(indicators, handler, control):
    original_loop = indicators._consume_loop
    original_handle = handler.handle
    pause = control / "pause-indicator-poll"
    active = 0

    async def observed_loop():
        consumer = indicators._consumer
        original_poll = consumer.getmany

        async def gated_poll(*args, **kwargs):
            if pause.exists():
                (control / "indicator-poll-paused").touch()
                while pause.exists():
                    await asyncio.sleep(0.01)
            return await original_poll(*args, **kwargs)

        consumer.getmany = gated_poll
        await original_loop()

    async def observed_handle(payload):
        nonlocal active
        if not (control / "observe-indicator-runtime").exists():
            return await original_handle(payload)
        active += 1
        slots = active
        try:
            return await original_handle(payload)
        finally:
            active -= 1
            write_marker(
                control / f"indicator-runtime-{payload['executionId']}.json",
                {"activeAtStart": slots},
            )

    indicators._consume_loop = observed_loop
    handler.handle = observed_handle


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
