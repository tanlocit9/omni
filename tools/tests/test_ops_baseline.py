import unittest

from tools.ops_baseline import summarize


def stamp(second):
    return f"2026-12-31T00:00:{second:02}Z"


def attempt(**changes):
    return {
        "executionId": "example",
        "attempt": 1,
        "service": "analyzer",
        "jobType": "INDICATORS",
        "status": "SUCCESS",
        "triggeredAt": stamp(0),
        "publishedAt": stamp(1),
        "metaJson": {
            "timing": {
                "worker": {
                    "commandReceivedAt": stamp(3),
                    "processingStartedAt": stamp(4),
                    "processingFinishedAt": stamp(8),
                },
                "platform": {
                    "terminalStatusReceivedAt": stamp(9),
                    "terminalStatusAppliedAt": stamp(10),
                },
            }
        },
        **changes,
    }


def window(*rows):
    return {"from": stamp(0), "until": stamp(30), "attempts": rows}


class OpsBaselineTest(unittest.TestCase):
    def test_publication_estimate_uses_only_eligible_snapshot_and_fresh_progress(self):
        data = dict(
            complete=True,
            publishable=4,
            waiting=100,
            futureRetry=50,
            publishedInWindow=2,
            minimumSamples=2,
            maxProgressAgeSeconds=5,
            lastPublishedAt=stamp(25),
        )

        def estimate(**changes):
            return summarize(dict(window(), outbox={**data, **changes}))["publication"]

        self.assertEqual(estimate()["drainSeconds"], 60)
        self.assertEqual(estimate()["drainAt"], "2026-12-31T00:01:30+00:00")
        self.assertEqual(estimate(publishable=2)["drainSeconds"], 30)
        for changes, state in (
            (dict(complete=False), "UNKNOWN"),
            (dict(lastPublishedAt=stamp(30)), "UNKNOWN"),
            (dict(publishedInWindow=0), "INSUFFICIENT_SAMPLE"),
            (dict(publishedInWindow=1), "INSUFFICIENT_SAMPLE"),
            (dict(lastPublishedAt=stamp(24)), "NO_RECENT_PROGRESS"),
        ):
            result = estimate(**changes)
            self.assertEqual(result["state"], state)
            self.assertIsNone(result["drainAt"])
        for changes in (dict(minimumSamples=0), dict(publishable=-1)):
            with self.assertRaises(ValueError):
                estimate(**changes)

    def test_replay_retry_and_service_isolation(self):
        first = attempt(status="FAILED")
        retry = attempt(attempt=2)
        retry["metaJson"]["timing"]["worker"]["processingFinishedAt"] = stamp(6)
        separate = attempt(executionId="other", service="ingestor", jobType="EOD")
        group, other = summarize(window(first, first, retry, separate))["groups"]
        self.assertEqual(group["outcomes"], {"FAILED": 1, "SUCCESS": 1})
        self.assertEqual(group["triggeredPerMinute"], 4)
        self.assertEqual(other["triggeredPerHour"], 120)
        durations = group["durationMs"]
        self.assertEqual(durations["queue"]["p95"], 2000)
        self.assertEqual(durations["processing"]["p50"], 2000)
        self.assertEqual(durations["processing"]["p99"], 4000)
        self.assertEqual(durations["apply"]["p95"], 1000)
        self.assertEqual(durations["endToEnd"]["p50"], 10000)

    def test_legacy_malformed_and_skewed_evidence_is_not_zero(self):
        for meta in (None, "bad", {"timing": {"worker": []}}):
            row = attempt(metaJson=meta, startedAt=stamp(0), status="BLOCKED")
            group = summarize(window(row))["groups"][0]
            for metric in group["durationMs"].values():
                self.assertEqual(metric["samples"], 0)
                self.assertIsNone(metric["p50"])
        row = attempt(publishedAt=stamp(8))
        timing = row["metaJson"]["timing"]
        timing["worker"]["processingStartedAt"] = stamp(2)
        timing["platform"]["terminalStatusAppliedAt"] = stamp(5)
        group = summarize(window(row))["groups"][0]
        self.assertTrue(
            all(not item["samples"] for item in group["durationMs"].values())
        )

    def test_rejects_conflicts_unbound_attempts_and_invalid_windows(self):
        for snapshot in (
            window(attempt(), attempt(status="ERROR")),
            window(attempt(attempt=None)),
            window(attempt(service="")),
            window(attempt(triggeredAt=stamp(30))),
            window(attempt(triggeredAt="not a timestamp")),
            window(attempt(triggeredAt="2026-12-31T00:00:01")),
            dict(window(), until=stamp(0)),
        ):
            with self.assertRaises(ValueError):
                summarize(snapshot)
        self.assertEqual(summarize(window())["groups"], [])
