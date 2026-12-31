"""Summarize an offline, already reconciled execution snapshot. No service access."""

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from math import ceil
from pathlib import Path


def instant(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.utcoffset() == timedelta(0) else None


def distribution(samples):
    ordered = sorted(samples)
    return {
        "samples": len(ordered),
        **{
            f"p{p}": ordered[ceil(len(ordered) * p / 100) - 1] if ordered else None
            for p in (50, 95, 99)
        },
    }


def fields(value):
    return value if isinstance(value, dict) else {}


def publication_estimate(snapshot, start, end):
    """Require a reconciled outbox summary, never infer eligibility from attempts."""
    data = snapshot["outbox"]
    pending = data["publishable"]
    count = data["publishedInWindow"]
    minimum = data["minimumSamples"]
    freshness = data["maxProgressAgeSeconds"]
    if any(type(v) is not int or v < 0 for v in (pending, count, minimum, freshness)):
        raise ValueError("Invalid outbox counts or thresholds")
    if not minimum or not freshness:
        raise ValueError("Positive sample and progress thresholds required")
    elapsed = (end - start).total_seconds()
    last = instant(data.get("lastPublishedAt"))
    result = {
        "publishable": pending,
        "samples": count,
        "windowSeconds": elapsed,
        "publishedPerMinute": count * 60 / elapsed,
        "snapshotAt": end.isoformat(),
        "drainSeconds": None,
        "drainAt": None,
    }
    if data.get("complete") is not True:
        result["state"] = "UNKNOWN"
    elif count < minimum:
        result["state"] = "INSUFFICIENT_SAMPLE"
    elif not last or not start <= last < end:
        result["state"] = "UNKNOWN"
    elif (end - last).total_seconds() > freshness:
        result["state"] = "NO_RECENT_PROGRESS"
    else:
        seconds = pending * elapsed / count
        result.update(
            state="ESTIMATE",
            drainSeconds=seconds,
            drainAt=(end + timedelta(seconds=seconds)).isoformat(),
        )
    return result


def summarize(snapshot):
    start, end = instant(snapshot["from"]), instant(snapshot["until"])
    if not start or not end or start >= end:
        raise ValueError("Expected a positive UTC observation window")
    seen = {}
    groups = defaultdict(list)
    for row in snapshot["attempts"]:
        key = row["executionId"], row["attempt"]
        if (
            not isinstance(key[0], str)
            or not key[0].strip()
            or type(key[1]) is not int
            or key[1] < 0
        ):
            raise ValueError("Missing attempt identity")
        if any(
            not isinstance(row.get(k), str) or not row[k].strip()
            for k in ("service", "jobType")
        ):
            raise ValueError("Missing service or job type")
        if key in seen:
            if seen[key] != row:
                raise ValueError("Conflicting evidence for one attempt")
            continue
        seen[key] = row
        triggered = instant(row.get("triggeredAt"))
        if not triggered or not start <= triggered < end:
            raise ValueError("Attempt outside the selected trigger window")
        groups[row["service"], row["jobType"]].append(row)

    def metrics(rows):
        outcomes = Counter()
        samples = {key: [] for key in ("queue", "processing", "apply", "endToEnd")}
        for row in rows:
            timing = fields(fields(row.get("metaJson")).get("timing"))
            worker = fields(timing.get("worker"))
            platform = fields(timing.get("platform"))
            trigger = instant(row["triggeredAt"])
            published = instant(row.get("publishedAt"))
            received = instant(worker.get("commandReceivedAt"))
            began = instant(worker.get("processingStartedAt"))
            finished = instant(worker.get("processingFinishedAt"))
            accepted = instant(platform.get("terminalStatusReceivedAt"))
            applied = instant(platform.get("terminalStatusAppliedAt"))
            outcome = row.get("status")
            terminal = outcome in ("SUCCESS", "FAILED", "ERROR")
            outcomes[
                outcome
                if terminal or outcome in ("RUNNING", "PENDING", "BLOCKED")
                else "UNKNOWN"
            ] += 1
            timeline = [
                t for t in (trigger, received, began, finished, accepted, applied) if t
            ]
            if timeline != sorted(timeline):
                continue
            for name, left, right in (
                ("queue", published, received),
                ("processing", began, finished),
                ("apply", accepted, applied if terminal else None),
                ("endToEnd", trigger, applied if terminal else None),
            ):
                if left and right and trigger <= left <= right < end:
                    samples[name].append((right - left).total_seconds() * 1000)
        per_minute = len(rows) * 60 / (end - start).total_seconds()
        return {
            "attempts": len(rows),
            "outcomes": dict(outcomes),
            "triggeredPerMinute": per_minute,
            "triggeredPerHour": per_minute * 60,
            "durationMs": {k: distribution(v) for k, v in samples.items()},
        }

    report = {
        "from": snapshot["from"],
        "until": snapshot["until"],
        "resourceContext": snapshot.get("resourceContext"),
        "groups": [
            {"service": service, "jobType": job, **metrics(rows)}
            for (service, job), rows in sorted(groups.items())
        ],
    }
    if "outbox" in snapshot:
        report["publication"] = publication_estimate(snapshot, start, end)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.snapshot.read_text("utf-8"))), indent=2))
