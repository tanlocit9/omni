from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from aiokafka import AIOKafkaConsumer, ConsumerRecord, TopicPartition

from py_common.messaging import JobStatus, JobStatusMessage

_logger = logging.getLogger(__name__)


def require_terminal_ack(status: JobStatusMessage | None) -> None:
    if status is None or not (status.execution_id or "").strip():
        raise ValueError("Command has no acknowledged execution status")
    if status.status == JobStatus.RUNNING:
        raise ValueError("Command has no acknowledged terminal status")
    # Platform parses execution IDs as UUIDs.
    UUID(status.execution_id)


async def consume_job_records(
    consumer: AIOKafkaConsumer,
    handle_record: Callable[[ConsumerRecord], Awaitable[JobStatusMessage | None]],
) -> None:
    """Commit each command only after its handler acknowledges terminal status.

    Handlers must await output and status publication before returning. Any
    exception, cancellation or missing execution identity stops this loop without
    advancing past the record. Recovery uses the last committed offset; duplicate
    processing after an output/status ack but before commit remains possible.
    """
    async for record in consumer:
        try:
            status = await handle_record(record)
            require_terminal_ack(status)
            await consumer.commit(
                {TopicPartition(record.topic, record.partition): record.offset + 1}
            )
        except Exception:
            _logger.exception(
                "Command consumption stopped without advancing past failed record "
                "topic=%s partition=%s offset=%s; restart/recovery required",
                record.topic,
                record.partition,
                record.offset,
            )
            raise
