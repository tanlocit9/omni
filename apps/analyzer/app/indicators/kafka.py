from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from aiokafka import AIOKafkaConsumer, ConsumerRecord
from py_common.config import ConsumerGroup
from py_common.kafka import JobStatusKafkaService, decode_json_object_payload
from py_common.messaging import (
    JobStatus,
    JobStatusMessage,
    build_job_error_status,
    calculate_duration_ms,
    utc_now,
)
from py_common.messaging.atomic_work import carry_work_status
from py_common.messaging.output_publication import (
    capture_output_publication,
    publish_terminal_status,
)
from py_common.messaging.worker_completion import COMPLETION_PROTOCOL

from app.indicators.concurrency import IndicatorAssignment, consume_indicator_batches
from app.indicators.handler import IndicatorJobHandler
from app.indicators.messages import IndicatorJobMessage
from app.settings import AppSettings

_logger = logging.getLogger(__name__)


class IndicatorKafkaService(JobStatusKafkaService):
    """Kafka lifecycle for Analyzer indicator jobs."""

    def __init__(self, settings: AppSettings, handler: IndicatorJobHandler) -> None:
        self._settings = settings
        self._handler = handler
        self._concurrency = settings.indicator_kafka_concurrency
        self._assignment: IndicatorAssignment | None = None
        topic = settings.topic_sync_indicators
        super().__init__(
            kafka_settings=settings.kafka,
            input_topic=topic,
            status_topic=settings.sync_job_status_topic,
            group_id=ConsumerGroup.ANALYZER.for_topic(topic),
            service_name="indicator",
            task_name="indicator-kafka-consumer",
        )

    def _create_consumer(self) -> AIOKafkaConsumer:
        consumer = super()._create_consumer()
        if self._concurrency > 1:
            self._assignment = IndicatorAssignment()
            consumer.subscribe([self._input_topic], listener=self._assignment)
        return consumer

    async def _consume_loop(self) -> None:
        if self._concurrency == 1:
            await super()._consume_loop()
            return
        assert self._consumer is not None and self._assignment is not None
        await consume_indicator_batches(
            self._consumer,
            self._assignment,
            self._concurrency,
            self._versioned_output_path,
            self._process_record,
        )

    def _versioned_output_path(self, record: ConsumerRecord) -> str | None:
        try:
            raw = decode_json_object_payload(record.value, "Indicator job")
            message = IndicatorJobMessage.model_validate(raw)
            contract = message.metadata.get("outputCompletion")
            if (
                not isinstance(contract, dict)
                or contract.get("protocol") != COMPLETION_PROTOCOL
                or contract.get("storagePolicy") != "VERSIONED"
            ):
                return None
            exchange, code = message.parse_symbol_key()
            return self._handler._build_indicators_path(
                message.indicator_source,
                message.timeframe,
                exchange.lower(),
                code.lower(),
            )
        except ValueError:
            # Preserve existing terminal error and poison-record handling.
            return None

    async def process_payload(
        self,
        payload: str | bytes | dict[str, Any],
    ) -> JobStatusMessage | None:
        started_at = utc_now()
        try:
            raw = decode_json_object_payload(payload, "Indicator job")
        except Exception:
            _logger.warning(
                "Skipping malformed indicator payload without publishing status"
            )
            return None

        if not all(
            str(raw.get(field, "")).strip()
            for field in ("executionId", "workType", "workKey")
        ):
            _logger.warning(
                "Skipping indicator payload without canonical execution identity"
            )
            return None

        publication = None
        try:
            message = IndicatorJobMessage.model_validate(raw)
            with capture_output_publication(
                raw, getattr(self._settings, "output_snapshots_enabled", False) is True
            ) as publication:
                records_processed = await self._handler.handle(raw)
                await publication.publish(self._producer)
            status = self._build_status(
                message=message,
                started_at=started_at,
                finished_at=utc_now(),
                # TODO(TD-005): Define zero-output success separately from completeness.
                # Ref: docs/technical-debt/005-job-status-empty-output-semantics.md
                status=JobStatus.SUCCESS,
                records_processed=records_processed,
            )
        except Exception as exc:
            _logger.exception("Indicator job failed")
            status = build_job_error_status(
                raw=raw,
                started_at=started_at,
                finished_at=utc_now(),
                error_message=str(exc),
            )

        status = carry_work_status(status, raw)
        await publish_terminal_status(
            self._producer, self.publish_status, status, raw, publication
        )
        return status

    def _build_status(
        self,
        message: IndicatorJobMessage,
        started_at: datetime,
        finished_at: datetime,
        status: JobStatus,
        records_processed: int,
        error_message: str | None = None,
    ) -> JobStatusMessage:
        return JobStatusMessage(
            job_definition_id=message.job_definition_id,
            execution_id=message.execution_id,
            parent_execution_id=message.parent_execution_id,
            work_type=message.work_type,
            work_key=message.work_key,
            status=status,
            started_at=started_at,
            finished_at=finished_at,
            error_message=error_message,
            records_processed=records_processed,
            duration_ms=calculate_duration_ms(started_at, finished_at),
            meta_json={"recordsProcessed": records_processed},
        )
