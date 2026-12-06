"""Bounded Indicator execution with per-file ordering and Kafka batch commits."""

import asyncio
from collections.abc import Awaitable, Callable, Iterable

from aiokafka import (
    AIOKafkaConsumer,
    ConsumerRebalanceListener,
    ConsumerRecord,
    TopicPartition,
)
from py_common.kafka.processing import require_terminal_ack
from py_common.messaging import JobStatusMessage


class IndicatorAssignment(ConsumerRebalanceListener):
    def __init__(self) -> None:
        self.epoch = 0
        self.drained = asyncio.Event()
        self.drained.set()

    async def on_partitions_revoked(self, revoked):
        self.epoch += 1
        # Draining does not call the consumer, so the rebalance can await it.
        await self.drained.wait()

    def on_partitions_assigned(self, assigned):
        pass


async def consume_indicator_batches(
    consumer: AIOKafkaConsumer,
    assignment: IndicatorAssignment,
    width: int,
    output_path: Callable[[ConsumerRecord], str | None],
    handle: Callable[[ConsumerRecord], Awaitable[JobStatusMessage | None]],
) -> None:
    while True:
        epoch = assignment.epoch
        batch = await consumer.getmany(timeout_ms=250, max_records=width)
        if not batch:
            continue
        if assignment.epoch != epoch or not batch.keys() <= consumer.assignment():
            raise RuntimeError("Indicator Kafka assignment changed during fetch")

        records = [record for partition in batch.values() for record in partition]
        groups: dict[str | None, list[ConsumerRecord]] = {}
        for record in records:
            groups.setdefault(output_path(record), []).append(record)
        # Legacy/invalid commands keep sequential handling and per-record commits.
        if None in groups:
            for record in records:
                await _drain_groups(assignment, epoch, [[record]], handle)
                await consumer.commit(
                    {TopicPartition(record.topic, record.partition): record.offset + 1}
                )
            continue

        await _drain_groups(assignment, epoch, groups.values(), handle)
        # Only a fully acknowledged prefix can commit. Failure can replay
        # acknowledged siblings, but cannot skip an unfinished record.
        await consumer.commit(
            {partition: entries[-1].offset + 1 for partition, entries in batch.items()}
        )


async def _drain_groups(
    assignment: IndicatorAssignment,
    epoch: int,
    groups: Iterable[list[ConsumerRecord]],
    handle: Callable[[ConsumerRecord], Awaitable[JobStatusMessage | None]],
) -> None:
    stop_admission = asyncio.Event()

    async def process_group(group):
        try:
            for record in group:
                if stop_admission.is_set() or assignment.epoch != epoch:
                    return
                require_terminal_ack(await handle(record))
        except BaseException:
            stop_admission.set()
            raise

    assignment.drained.clear()
    work = asyncio.gather(
        *(process_group(group) for group in groups), return_exceptions=True
    )
    try:
        results = await asyncio.shield(work)
    except asyncio.CancelledError:
        stop_admission.set()
        # A MinIO SDK call may still be running in a thread. Drain already
        # admitted handlers before closing clients or restarting.
        while not work.done():
            try:
                await asyncio.shield(work)
            except asyncio.CancelledError:
                continue
        raise
    finally:
        assignment.drained.set()

    for result in results:
        if isinstance(result, BaseException):
            raise result
    if assignment.epoch != epoch:
        raise RuntimeError("Indicator Kafka assignment changed during processing")
