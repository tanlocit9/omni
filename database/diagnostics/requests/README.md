# Request latency comparison

Run each SELECT in a read-only PostgreSQL 14+ session. Keep exports outside Git.

1. [Active duration](01-active-duration.sql) examines the newest 30 requests. Set target_id to pin a request. Coverage counts usable intervals. A gap can include offline time, queueing or incomplete evidence.
2. [Execution quality](02-execution-quality.sql) splits missing or invalid timestamps from unfinished members. Valid timestamps alone do not establish worker activity.
3. [Timeline](03-execution-timeline.sql) measures the path to publish, worker start and final closure. Replace both UTC bounds with the acceptance window of the run. Deduplicate execution_id across requests for worker metrics. Group by request_id and select the last worker finish for closure. Publish is recorded after ACK and may slightly trail receipt.
4. [Contention](04-output-contention.sql) uses the same UTC bounds. Count distinct writers per logical output. The retained reason identifies observed waiting, not the number or duration of retries.

## Baseline and experiment

The original November 20 window contains 21 requests and 339 distinct executions.
253 of 336 EOD/Indicators writers recorded OUTPUT_WRITE_WAITING across 42 outputs.
Median request elapsed was 333.59 seconds. Every last finisher was an Indicators writer with this reason.
This is a historical sample, not a controlled comparison.

Use isolated copies of the same starting dataset and frozen inputs. Run the same BANKS symbols, dates,
submission spacing, worker capacity and dispatch cadence on base and head. Avoid proof reuse between trials.
Collect all four exports per run. Compare median and p95 elapsed, coverage, last-finisher before_publish,
publish-to-worker, closure delay, DB CPU and admission query time. Capture READY commit and next dispatch
timestamps separately to measure handoff. Require identical canonical rows, daily proofs and monotone heads.
Reject faster runs with missing dates, duplicate logical effects, starvation or regression under failure/replay.
No provider calls or production replays are part of these SQL scripts.
