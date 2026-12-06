"""Controlled concurrency for the disposable Indicator fixture."""

import asyncio
import hashlib
import json
from collections import defaultdict
from itertools import count
from time import monotonic_ns

from aiokafka import TopicPartition
from py_common.messaging import JobStatus
from py_common.storage.atomic_work import day_rows
from py_common.storage.output_readiness import read_input_document

from app.indicators.messages import IndicatorJobMessage


async def consume_cohorts(service, handler, control):
    consumer = service._consumer
    assert consumer is not None
    for sequence in count(1):
        spec = control / f"indicator-cohort-{sequence}.json"
        while not spec.exists():
            await asyncio.sleep(0.01)
        config = json.loads(spec.read_text())
        expected = config["count"]
        assert 1 <= expected <= 16
        sample = {"workerMs": 0.0, "maxActive": 0, "attempts": {}, "batches": 0}
        while len(sample["attempts"]) < expected:
            pending = expected - len(sample["attempts"])
            records = []
            while len(records) < pending:
                batch = await consumer.getmany(
                    timeout_ms=250, max_records=pending - len(records)
                )
                records.extend(
                    record for partition in batch.values() for record in partition
                )
                # The dispatcher can hold a same-file command until its
                # predecessor finishes. Drain it without a cohort barrier.
                if records and not batch and config.get("failDay"):
                    break
            partial = await run_cohort(service, handler, records, config)
            sample["workerMs"] += partial["workerMs"]
            sample["maxActive"] = max(sample["maxActive"], partial["maxActive"])
            sample["attempts"].update(partial["attempts"])
            sample["batches"] += 1
        result = control / f"indicator-result-{sequence}.json"
        temporary = result.with_suffix(".tmp")
        temporary.write_text(json.dumps(sample), encoding="utf-8")
        temporary.replace(result)


async def run_cohort(service, handler, records, config):
    width = config["width"]
    assert 1 <= width <= 4
    groups = defaultdict(list)
    for record in records:
        raw = json.loads(record.value)
        message = IndicatorJobMessage.model_validate(raw)
        exchange, code = (part.lower() for part in message.parse_symbol_key())
        path = handler._build_indicators_path(
            message.indicator_source, message.timeframe, exchange, code
        )
        groups[path].append((record, raw, message, exchange, code))

    samples = {}
    available = asyncio.Semaphore(width)
    actual_handle = handler.handle

    async def observe(raw):
        sample = samples[raw["executionId"]]
        sample["startNs"] = monotonic_ns()
        try:
            if sample["day"] == config.get("failDay"):
                raise RuntimeError("fixture injected indicator failure before write")
            return await actual_handle(raw)
        finally:
            sample["endNs"] = monotonic_ns()

    async def process_group(path, entries):
        for record, raw, message, _, _ in entries:
            async with available:
                key = raw["executionId"]
                samples[key] = {"day": str(message.business_date), "path": path}
                status = await service._process_record(record)
                assert status is not None and status.execution_id == key
                assert status.status in (JobStatus.SUCCESS, JobStatus.ERROR)
                samples[key]["status"] = status.status

    handler.handle = observe
    started = monotonic_ns()
    try:
        async with asyncio.TaskGroup() as tasks:
            for path, entries in groups.items():
                tasks.create_task(process_group(path, entries))
    finally:
        handler.handle = actual_handle
    elapsed_ms = (monotonic_ns() - started) / 1_000_000

    # The isolated batch commits only after every fetched record has a terminal
    # acknowledgement. No later batch can advance a failed partition.
    offsets = {}
    for record in records:
        partition = TopicPartition(record.topic, record.partition)
        offsets[partition] = max(offsets.get(partition, 0), record.offset + 1)
    await service._consumer.commit(offsets)

    for path, entries in groups.items():
        frame = await handler._parquet_storage.read_optional_dataframe(path)
        for _, raw, message, exchange, code in entries:
            sample = samples[raw["executionId"]]
            if sample["status"] != JobStatus.SUCCESS:
                continue
            evidence = await read_input_document(
                handler._metadata_reader, message.metadata
            )
            eod = evidence.resolve("eod", {"exchange": exchange, "code": code})
            rows = day_rows(frame, message.business_date)
            assert len(rows) == 1 and rows.eod_data_version.tolist() == [
                eod.dataVersion
            ]
            sample["eodVersion"] = eod.dataVersion
            sample["versionsByDay"] = {
                str(day)[:10]: version
                for day, version in zip(frame.date, frame.eod_data_version, strict=True)
            }
            sample["rowHashesByDay"] = {
                str(day)[:10]: hashlib.sha256(
                    row.to_json(orient="records", date_format="iso").encode()
                ).hexdigest()
                for day, row in frame.groupby("date", sort=False)
            }
    events = sorted(
        (sample[key], delta)
        for sample in samples.values()
        for key, delta in (("startNs", 1), ("endNs", -1))
    )
    active = peak = 0
    for _, delta in events:
        active += delta
        peak = max(peak, active)
    return {"workerMs": elapsed_ms, "maxActive": peak, "attempts": samples}
