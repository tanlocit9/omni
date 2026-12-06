import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, call
from uuid import uuid4

import pytest
from aiokafka import TopicPartition
from py_common.messaging import JobStatus

from app.indicators.concurrency import IndicatorAssignment, consume_indicator_batches

PARTITION = TopicPartition("topic-sync-indicators", 0)
OTHER_PARTITION = TopicPartition("topic-sync-indicators", 1)


class EndOfFixture(Exception):
    pass


def record(offset, path):
    return SimpleNamespace(
        topic=PARTITION.topic, partition=PARTITION.partition, offset=offset, path=path
    )


def consumer_for(batch):
    return SimpleNamespace(
        getmany=AsyncMock(side_effect=[batch, EndOfFixture()]),
        assignment=lambda: set(batch),
        commit=AsyncMock(),
    )


def acknowledged():
    return SimpleNamespace(status=JobStatus.SUCCESS, execution_id=str(uuid4()))


@pytest.mark.asyncio
async def test_distinct_files_overlap_same_file_is_ordered_and_commit_waits():
    consumer = consumer_for(
        {
            PARTITION: [record(3, "HPG"), record(5, "HPG")],
            OTHER_PARTITION: [record(7, "VNM")],
        }
    )
    first_started = asyncio.Event()
    other_started = asyncio.Event()
    release = asyncio.Event()
    calls = []

    async def handle(command):
        calls.append(command.offset)
        if command.offset == 3:
            first_started.set()
            await release.wait()
        elif command.offset == 7:
            other_started.set()
        return acknowledged()

    task = asyncio.create_task(
        consume_indicator_batches(
            consumer, IndicatorAssignment(), 3, lambda command: command.path, handle
        )
    )
    try:
        await asyncio.wait_for(first_started.wait(), 2)
        await asyncio.wait_for(other_started.wait(), 2)
        assert calls == [3, 7]
        consumer.commit.assert_not_called()
    finally:
        release.set()
        with pytest.raises(EndOfFixture):
            await asyncio.wait_for(task, 2)
    assert calls == [3, 7, 5]
    consumer.commit.assert_awaited_once_with({PARTITION: 6, OTHER_PARTITION: 8})
    consumer.getmany.assert_any_await(timeout_ms=250, max_records=3)


@pytest.mark.asyncio
async def test_legacy_command_keeps_batch_in_fetch_order():
    consumer = consumer_for(
        {PARTITION: [record(3, "HPG"), record(4, None), record(5, "VNM")]}
    )
    calls = []

    async def handle(command):
        calls.append(command.offset)
        await asyncio.sleep(0)
        assert calls[-1] == command.offset
        return acknowledged()

    with pytest.raises(EndOfFixture):
        await consume_indicator_batches(
            consumer, IndicatorAssignment(), 3, lambda command: command.path, handle
        )
    assert calls == [3, 4, 5]
    assert consumer.commit.await_args_list == [
        call({PARTITION: 4}),
        call({PARTITION: 5}),
        call({PARTITION: 6}),
    ]


@pytest.mark.asyncio
async def test_discards_fetch_returned_after_revocation():
    assignment = IndicatorAssignment()
    consumer = consumer_for({PARTITION: [record(3, "HPG")]})

    async def getmany(**kwargs):
        await assignment.on_partitions_revoked({PARTITION})
        return {PARTITION: [record(3, "HPG")]}

    consumer.getmany = getmany
    handle = AsyncMock()
    with pytest.raises(RuntimeError, match="assignment changed during fetch"):
        await consume_indicator_batches(
            consumer, assignment, 2, lambda command: command.path, handle
        )
    handle.assert_not_called()
    consumer.commit.assert_not_called()


@pytest.mark.asyncio
async def test_failed_ack_drains_sibling_and_blocks_offset_advancement():
    consumer = consumer_for(
        {PARTITION: [record(3, "HPG"), record(4, "VNM"), record(5, "VNM")]}
    )
    sibling_started = asyncio.Event()
    failed = asyncio.Event()
    release = asyncio.Event()
    calls = []

    async def handle(command):
        calls.append(command.offset)
        if command.offset == 3:
            await sibling_started.wait()
            failed.set()
            return None
        sibling_started.set()
        await release.wait()
        return acknowledged()

    task = asyncio.create_task(
        consume_indicator_batches(
            consumer, IndicatorAssignment(), 3, lambda command: command.path, handle
        )
    )
    try:
        await asyncio.wait_for(failed.wait(), 2)
        assert not task.done()
        consumer.commit.assert_not_called()
    finally:
        release.set()
        with pytest.raises(ValueError, match="no acknowledged execution status"):
            await asyncio.wait_for(task, 2)
    assert calls == [3, 4]
    consumer.commit.assert_not_called()


@pytest.mark.parametrize("revoked", [False, True])
@pytest.mark.asyncio
async def test_shutdown_or_rebalance_drains_active_write_without_commit(revoked):
    consumer = consumer_for({PARTITION: [record(3, "HPG"), record(4, "HPG")]})
    assignment = IndicatorAssignment()
    writing = asyncio.Event()
    release = asyncio.Event()
    calls = []

    async def handle(command):
        calls.append(command.offset)
        writing.set()
        await release.wait()
        return acknowledged()

    task = asyncio.create_task(
        consume_indicator_batches(
            consumer, assignment, 2, lambda command: command.path, handle
        )
    )
    rebalance = None
    try:
        await asyncio.wait_for(writing.wait(), 2)
        if revoked:
            rebalance = asyncio.create_task(
                assignment.on_partitions_revoked({PARTITION})
            )
        else:
            task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
        if rebalance is not None:
            assert not rebalance.done()
        consumer.commit.assert_not_called()
    finally:
        release.set()
    if rebalance is not None:
        await asyncio.wait_for(rebalance, 2)
    error = RuntimeError if revoked else asyncio.CancelledError
    with pytest.raises(error):
        await asyncio.wait_for(task, 2)
    assert calls == [3]
    consumer.commit.assert_not_called()
