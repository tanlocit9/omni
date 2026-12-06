"""Bounded runtime probes for the private P5-I4 fixture project."""

from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path
from uuid import UUID

from compose_e2e_preflight import inspect_owned, require, run, write_json


CATALOG = """
BEGIN;
INSERT INTO job_definitions (title,source,job_type,cron_expr,is_active,schedule_enabled,config_json)
VALUES
('Fixture symbols','VND','SYNC_SYMBOLS','0 0 3 1 * *',true,false,
 '{"exchanges":["HOSE"],"includeSectorClassification":true,"dataDependencies":{"dependencyMode":"DOCUMENTATION_ONLY","dependsOnJobs":[],"dependsOnDatasets":[],"producesDatasets":["symbols","sectors"]}}'),
('Fixture EOD','VND','SYNC_STOCK_PRICE','0 0 18 * * MON-FRI',true,false,
 '{"sectorLevel":2,"sectorCodes":["BANK"],"exchanges":["HOSE"],"dataDependencies":{"dependencyMode":"DOCUMENTATION_ONLY","dependsOnJobs":["SYNC_SYMBOLS"],"dependsOnDatasets":["symbols","sectors"],"producesDatasets":["eod"]}}'),
('Fixture indicators','ANALYZER','SYNC_INDICATORS','0 45 18 * * MON-FRI',true,false,
 '{"sectorLevel":2,"sectorCodes":["BANK"],"exchanges":["HOSE"],"timeframe":"1d","indicatorSource":"ad_close","indicators":["MA20","MA50","RSI14","MACD","ICHIMOKU"],"dataDependencies":{"dependencyMode":"DOCUMENTATION_ONLY","dependsOnJobs":["SYNC_STOCK_PRICE"],"dependsOnDatasets":["eod"],"producesDatasets":["indicators"]}}');
COMMIT;
"""

HTTP_PROBE = """
import json, sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen
request = json.load(sys.stdin)
data = request.pop("body")
if data is not None:
    data = json.dumps(data).encode()
try:
    response = urlopen(Request(data=data, **request), timeout=30)
except HTTPError as error:
    response = error
with response:
    raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise RuntimeError("probe response exceeded limit")
    print(json.dumps([response.status, json.loads(raw)]))
"""


KAFKA_PROBE = """
import asyncio, json, sys
from aiokafka import AIOKafkaConsumer

expected = json.load(sys.stdin)
async def observe():
    consumer = AIOKafkaConsumer(*sorted(expected), bootstrap_servers="kafka:29092",
                                group_id=None, enable_auto_commit=False,
                                auto_offset_reset="earliest")
    observed = {}
    await consumer.start()
    try:
        async with asyncio.timeout(20):
            async for record in consumer:
                payload = json.loads(record.value)
                intent = expected[record.topic]
                if payload.get("executionId") != intent["execution_id"]:
                    continue
                key = record.key.decode() if record.key is not None else None
                assert key == intent["messageKey"], (record.topic, "incorrect broker key")
                metadata = payload.pop("metadata")
                stored = dict(intent["message"])
                original = stored.pop("metadata")
                assert payload == stored, (record.topic, "changed job envelope", payload, stored)
                assert metadata.get("approvedInputs", []) == (intent["approved"] or []), (
                    record.topic, "changed frozen input approvals", metadata.get("approvedInputs"))
                assert metadata["backfillPolicy"] == {"dataPolicy": "REFRESH", "verifyEodParquet": True}
                assert metadata["outputCompletion"]["atomicAttemptId"] == intent["atomic_attempt_id"]
                assert {k: v for k, v in metadata.items() if k not in {
                    "approvedInputs", "backfillPolicy", "outputCompletion"
                }} == {k: v for k, v in original.items() if k not in {
                    "approvedInputs", "backfillPolicy", "outputCompletion"
                }}, (record.topic, "changed worker identity or parameters")
                assert {k: v for k, v in metadata["outputCompletion"].items() if k != "storageBases"} == original["outputCompletion"]
                observed[record.topic] = {"partition": record.partition, "offset": record.offset,
                                          "key": key, "payload": {**payload, "metadata": metadata}}
                if set(observed) == set(expected):
                    break
    finally:
        await consumer.stop()
    print(json.dumps(observed))
asyncio.run(observe())
"""

PARQUET_PROBE = """
import hashlib, io, json, sys
import pyarrow.parquet as pq
from minio import Minio
from app.settings import settings
from py_common.storage.manifest import calculate_schema_hash, extract_schema_from_dataframe
from py_common.storage.work_rows import select_rows, work_version

proof, close = json.load(sys.stdin)
dataset, partition, output = proof["dataset"], proof["partition_values"], proof["payload"]
path = getattr(settings.stock_data_paths, dataset)(**partition)
config = settings.minio
client = Minio(config.endpoint.removeprefix("http://"), config.access_key,
               config.secret_key, secure=False)
version = output["storageVersionId"]
response = client.get_object(config.bucket, path, version_id=version)
try:
    raw = response.read(16_777_217)
finally:
    response.close()
    response.release_conn()
assert len(raw) <= 16_777_216
assert raw[:4] == raw[-4:] == b"PAR1"
frame = pq.read_table(io.BytesIO(raw)).to_pandas()
scope = output["workScope"]
assert scope == {"atomicWorkId": proof["atomic_work_id"], "rowKeys": [{"date": proof["business_date"]}]}
rows = select_rows(dataset, frame, scope, [col["name"] for col in output["columns"]])
assert len(rows) == int(output["rowCount"]) == 1
assert output["coverageDates"] == [proof["business_date"]]
schema_hash = calculate_schema_hash(extract_schema_from_dataframe(rows))
assert schema_hash == output["schemaHash"]
assert work_version(dataset, partition, scope, rows, schema_hash,
                    output.get("inputs", [])) == proof["data_version"]
if dataset == "eod":
    assert rows.iloc[0]["ad_close"] == close
else:
    assert abs(rows.iloc[0]["ma20"] - (sum(range(161, 180)) + close) / 20) < 1e-9
print(json.dumps({"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                  "storageVersionId": version, "rowColumns": list(rows.columns),
                  "schemaHash": schema_hash, "rows": len(rows), "objectRows": len(frame)}))
"""


def wait_for(description, probe, accept, timeout=150):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = probe()
        if accept(last):
            return last
        time.sleep(2)
    raise RuntimeError(f"Timed out: {description}; last observation: {last!r}")


def exercise(
    docker, env, project, runtime: Path, resources, started_ids, sample_date: date
):
    ids = {name: info["Id"] for name, info in resources["container"].items()}
    network = resources["network"]["default"]

    def command(args, **kwargs):
        return run([*docker, *args], env, **kwargs)

    def state(name):
        return json.loads(
            command(["inspect", "--format", "{{json .State}}", ids[name]])
        )

    def stage(names, *, completion=()):
        for name in names:
            started_ids.add(ids[name])
            command(["start", ids[name]])
        for name in names:

            def probe():
                current = state(name)
                status = current["Status"]
                if status in {"dead", "exited"}:
                    require(
                        name in completion and current["ExitCode"] == 0,
                        f"{name} exited with {current['ExitCode']}",
                    )
                    return "completed"
                return current.get("Health", {}).get("Status", status)

            expected = (
                "completed"
                if name in completion
                else ("healthy" if state(name).get("Health") is not None else "running")
            )
            wait_for(f"{name} {expected}", probe, lambda result: result == expected)
        current = inspect_owned(docker, env, project)
        for name in names:
            if name in completion:
                continue
            item = current["container"][name]
            links = item["NetworkSettings"]["Networks"]
            require(
                item["Id"] == ids[name] and set(links) == {network["Name"]},
                f"network membership changed: {name}",
            )
            require(
                links[network["Name"]]["NetworkID"] == network["Id"],
                f"wrong network identity: {name}",
            )

    def sql(statement, *, catalog=False):
        if not catalog:
            statement = f"BEGIN READ ONLY; {statement}; ROLLBACK;"
        return command(
            [
                "exec",
                "-i",
                ids["postgres"],
                "psql",
                "-XAtq",
                "-v",
                "ON_ERROR_STOP=1",
                "-U",
                "fixture",
                "-d",
                "omni_fixture",
            ],
            input_text=statement,
        )

    def http(url, body=None, key=None, *, actor=None):
        headers = {"Content-Type": "application/json"}
        if actor:
            headers["X-Omni-User"] = actor
        if key:
            headers["Idempotency-Key"] = key
        request = {"url": url, "headers": headers, "body": body}
        return json.loads(
            command(
                ["exec", "-i", ids["query-service"], "python", "-c", HTTP_PROBE],
                input_text=json.dumps(request),
            )
        )

    def submit(key, body):
        status, payload = http(
            "http://console:8080/api/platform/api/v1/jobs/backfills", body, key
        )
        require(
            status in (200, 202) and payload.get("status") == "ACCEPTED",
            f"backfill {key} not accepted: HTTP {status}: {payload!r}",
        )
        UUID(payload["requestId"])
        UUID(payload["executionId"])
        write_json(runtime / f"admission-{key}.json", payload)
        return payload

    def terminal(request, expected):
        execution = str(UUID(request["executionId"]))
        state_name = wait_for(
            f"execution {execution}",
            lambda: sql(
                f"SELECT status FROM job_execution_histories WHERE id = '{execution}'"
            ),
            lambda value: value in {"SUCCESS", "FAILED", "CANCELLED"},
            timeout=210,
        )
        require(
            state_name == expected,
            f"execution {execution}: expected {expected}, got {state_name}",
        )

    def evidence(request, close, label):
        request_id = str(UUID(request["requestId"]))
        proofs = json.loads(
            sql(f"""
            SELECT COALESCE(jsonb_agg(to_jsonb(p) || jsonb_build_object(
                'upstream', a.upstream_attempt_ids, 'publishedTopic', o.topic,
                'messageKey', o.message_key, 'approved', e.meta_json->'approvedInputs',
                'message', o.payload::jsonb, 'target', m.is_target)), '[]'::jsonb)
            FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id
            JOIN job_execution_histories e ON e.id=a.execution_id
            JOIN output_work_ready_catalog p ON p.atomic_attempt_id=a.id AND p.execution_id=a.execution_id
            JOIN output_completion_statuses c ON c.execution_id=a.execution_id
            JOIN scheduler_outbox_messages o ON o.execution_id=a.execution_id AND o.status='PUBLISHED'
            WHERE m.request_id='{request_id}' AND p.dataset IN ('eod', 'indicators')
        """)
        )
        require(
            len(proofs) == 2,
            f"missing committed, published READY outputs ({len(proofs)})",
        )
        by_dataset = {p["dataset"]: p for p in proofs}
        eod, indicator = by_dataset["eod"], by_dataset["indicators"]
        require(indicator["target"] and not eod["target"], "unexpected request target")
        require(
            eod["atomic_attempt_id"] in indicator["upstream"],
            "EOD attempt not frozen into indicators",
        )
        require(
            any(
                i["dataset"] == "eod"
                and i["partition"] == eod["partition_values"]
                and i["dataVersion"] == eod["data_version"]
                for i in indicator["payload"]["inputs"]
            ),
            "indicator lineage does not match approved EOD",
        )
        approved_eod = {
            "dataset": "eod",
            "partition": eod["partition_values"],
            "dataVersion": eod["data_version"],
            "atomicWorkId": eod["atomic_work_id"],
            "businessDate": eod["business_date"],
            "atomicAttemptId": eod["atomic_attempt_id"],
        }
        require(
            indicator["approved"] == [approved_eod],
            "frozen approval does not match exact EOD proof",
        )
        write_json(runtime / f"ready-{label}.json", by_dataset)
        objects = {}
        for proof in proofs:
            dataset = proof["dataset"]
            day = sample_date.isoformat()
            message = proof["message"]
            require(
                proof["business_date"] == message["businessDate"] == day,
                f"wrong business date: {dataset}",
            )
            require(
                proof["atomic_work_id"] == message["atomicWorkId"]
                and proof["execution_id"] == message["executionId"]
                and message["symbolKey"] == "HOSE-HPG",
                f"wrong work identity: {dataset}",
            )
            partition = {"exchange": "hose", "code": "hpg"}
            parameters = {"sectorLevel": 2, "source": "VND"}
            if dataset == "indicators":
                partition |= {"timeframe": "1d", "source": "ad_close"}
                parameters |= {
                    "source": "ANALYZER",
                    "timeframe": "1d",
                    "indicatorSource": "ad_close",
                    "indicators": ["ICHIMOKU", "MA20", "MA50", "MACD", "RSI14"],
                }
            require(
                proof["partition_values"] == partition
                and message["parameters"] == parameters,
                f"wrong partition or parameters: {dataset}",
            )
            objects[dataset] = json.loads(
                command(
                    [
                        "exec",
                        "-i",
                        ids["query-service"],
                        "python",
                        "-c",
                        PARQUET_PROBE,
                    ],
                    input_text=json.dumps([proof, close]),
                )
            )
        write_json(runtime / f"parquet-{label}.json", objects)
        wanted = {proof["publishedTopic"]: proof for proof in proofs}
        require(
            set(wanted) == {"topic-sync-stock-prices", "topic-sync-indicators"},
            "unexpected job topics",
        )
        observed = json.loads(
            command(
                [
                    "exec",
                    "-i",
                    ids["ingestor"],
                    "python",
                    "-c",
                    KAFKA_PROBE,
                ],
                input_text=json.dumps(wanted),
            )
        )
        require(set(observed) == set(wanted), "missing live Kafka records")
        write_json(
            runtime / f"proof-{label}.json",
            {
                "proofs": by_dataset,
                "objects": objects,
                "brokerOffsets": observed,
            },
        )
        return by_dataset, objects

    def queries(proofs, close, label):
        eod, indicators = proofs["eod"], proofs["indicators"]
        body = {
            "sql": (
                "SELECT CAST(date AS VARCHAR) AS day, eod_data_version AS input_version, ma20 "
                f"FROM indicators WHERE CAST(date AS DATE)=DATE '{sample_date}'"
            ),
            "datasets": [
                {
                    "dataset": "indicators",
                    "partition": indicators["partition_values"],
                    "dataVersion": indicators["data_version"],
                }
            ],
            "rowLimit": 10,
        }
        for endpoint, base in (
            ("direct", "http://query-service:8000/v1"),
            ("console", "http://console:8080/api/query/v1"),
        ):
            status, accepted = http(
                f"{base}/queries",
                body,
                actor="b252fe62-80f3-4df9-9734-5dc549705a25"
                if endpoint == "direct"
                else None,
            )
            require(status == 202, f"query not accepted: {endpoint}/{status}")
            query_id = str(UUID(accepted["queryId"]))
            _, result = wait_for(
                "query completion",
                lambda: http(f"{base}/queries/{query_id}"),
                lambda value: (
                    value[0] != 200 or value[1]["state"] not in {"QUEUED", "RUNNING"}
                ),
                timeout=45,
            )
            require(
                result.get("state") == "SUCCEEDED",
                f"query failed: {endpoint}: {result!r}",
            )
            status, result = http(f"{base}/queries/{query_id}/result")
            expected = {
                "day": sample_date.isoformat(),
                "input_version": eod["data_version"],
                "ma20": (sum(range(161, 180)) + close) / 20,
            }
            require(
                status == 200
                and result["columns"] == list(expected)
                and result["rowCount"] == 1
                and result["rows"] == [expected]
                and not result["truncated"],
                f"unexpected result: {endpoint}: {result!r}",
            )
            require(
                result["dataVersions"].get("indicators") == indicators["data_version"],
                f"wrong version: {endpoint}",
            )
            write_json(runtime / f"query-{label}-{endpoint}.json", result)

    def startup():
        stage(["postgres", "kafka", "minio", "minio-init"], completion={"minio-init"})
        stage(["platform"])
        require(
            sql("SELECT count(*) FROM job_definitions") == "0",
            "stock catalog not empty",
        )
        for table in (
            "job_execution_histories",
            "scheduler_outbox_messages",
            "output_work_ready",
            "output_registrations",
            "symbols",
        ):
            require(
                sql(f"SELECT count(*) FROM {table}") == "0",
                f"initial state not empty: {table}",
            )
        sql(CATALOG, catalog=True)
        require(
            sql(
                "SELECT count(*) FILTER (WHERE is_active AND NOT schedule_enabled) || ':' || count(*) FROM job_definitions"
            )
            == "3:3",
            "fixture schedules not disabled",
        )
        stage(["ingestor", "analyzer", "query-service"])
        stage(["console"])
        status, _ = http("http://console:8080/api/query/v1/datasets")
        require(status == 200, f"same-origin Query catalog: HTTP {status}")
        status, _ = http(
            "http://platform:8080/api/v1/jobs/backfills",
            {"goal": "SYNC_SYMBOLS", "exchange": "HOSE"},
            "missing-actor",
        )
        require(
            status in {400, 401, 403},
            f"admission without actor unexpectedly returned HTTP {status}",
        )
        require(
            sql("SELECT count(*) FROM atomic_work_requests") == "0",
            "unauthorized request left state",
        )
        write_json(
            runtime / "startup.json",
            {
                "network": network["Id"],
                "containers": ids,
                "active_fixture_definitions": 3,
                "enabled_schedules": 0,
            },
        )

    try:
        startup()
        symbols = submit("symbols", {"goal": "SYNC_SYMBOLS", "exchange": "HOSE"})
        terminal(symbols, "SUCCESS")
        require(
            sql(
                "SELECT count(*) FROM symbols WHERE is_active AND code='HPG' AND exchange='HOSE' AND meta_json->>'sectorLv2Code'='BANK'"
            )
            == "1",
            "provider symbol classification not persisted",
        )
        body = {
            "goal": "SYNC_INDICATORS",
            "dateFrom": sample_date.isoformat(),
            "dateTo": sample_date.isoformat(),
            "symbolKey": "HOSE-HPG",
            "sectorCodes": ["BANK"],
            "sectorLevel": 2,
            "dataPolicy": "REFRESH",
        }
        happy = submit("initial", body)
        terminal(happy, "SUCCESS")
        require(
            submit("initial", body) == happy,
            "same-key replay changed admission identity",
        )
        first, objects = evidence(happy, 180, "initial")
        queries(first, 180, "initial")
        control = runtime / "control"
        (control / "fail-stock").touch()
        failure = submit("fault", body)
        terminal(failure, "FAILED")
        failure_id = str(UUID(failure["requestId"]))
        fault = sql(f"""SELECT e.status || '|' || e.error FROM atomic_work_request_members m
            JOIN atomic_work_attempts a ON a.id=m.attempt_id
            JOIN job_execution_histories e ON e.id=a.execution_id
            JOIN job_definitions d ON d.id=e.job_id
            WHERE m.request_id='{failure_id}' AND d.job_type='SYNC_STOCK_PRICE'""")
        require(
            fault == "FAILED|Fixture provider ReadTimeout before any canonical write",
            f"unexpected EOD fault: {fault!r}",
        )
        write_json(runtime / "fault.json", {"requestId": failure_id, "observed": fault})
        require(
            sql(f"""SELECT count(*) FROM atomic_work_request_members m
            JOIN output_registrations r ON r.atomic_attempt_id=m.attempt_id
            WHERE m.request_id='{failure_id}'""")
            == "0",
            "failed refresh registered output",
        )
        require(
            submit("fault", body) == failure,
            "failed admission was not re-used on replay",
        )
        require(
            evidence(happy, 180, "after-fault") == (first, objects),
            "failed refresh changed accepted proof or bytes",
        )
        queries(first, 180, "after-fault")
        (control / "fail-stock").unlink()
        (control / "second-generation").touch()
        retry = submit("recovery", body)
        terminal(retry, "SUCCESS")
        refreshed, _ = evidence(retry, 999, "recovery")
        for dataset in first:
            require(
                refreshed[dataset]["atomic_work_id"]
                == first[dataset]["atomic_work_id"],
                "recovery changed work identity",
            )
            require(
                refreshed[dataset]["atomic_attempt_id"]
                != first[dataset]["atomic_attempt_id"],
                "recovery reused a prior attempt",
            )
            require(
                refreshed[dataset]["data_version"] != first[dataset]["data_version"],
                "recovery failed to advance row version",
            )
        queries(refreshed, 999, "recovery")
        print(
            "Fixture admission, broker, READY, Parquet, query and recovery assertions passed",
            flush=True,
        )
    except Exception:
        diagnostics = {}
        for name, cid in ids.items():
            if cid in started_ids:
                current = state(name)
                diagnostics[name] = {
                    "status": current["Status"],
                    "exit_code": current["ExitCode"],
                    "health": current.get("Health", {}).get("Status"),
                }
                lines = command(["logs", "--tail", "40", cid], merge_stderr=True)
                lines = re.sub(r"[a-f0-9]{32,}", "<redacted>", lines)
                (runtime / f"{name}-diagnostics.log").write_text(
                    lines, encoding="utf-8"
                )
        write_json(runtime / "runtime-status.json", diagnostics)
        raise
