# Scheduler diagnostics v1

## Current use - November 19

This is the historical frozen JobRun/path/legacy diagnostic pack. For shared
atomic requests/attempts and the Console Work Operations read adapter, use
[v2](../v2/README.md) and its separately dated source/test evidence. The v2 pack
has local verification records; that does not establish current retained SQL
compatibility, performance or live execution of either pack.

Current goal discovery/creation belongs to Platform's bounded API, not this SQL.
Use the [Console/API guide](../../../../apps/omni-console/README.md).
DAG-10 READY requires exact PostgreSQL work/attempt/version proofs and validated
bytes, not these queue snapshots. Follow the [current authority](../../../../docs/references/020-i10-postgres-only-cutover.md)
and [session-operation scope](../../../../docs/technical-debt/020-session-runtime-operations.md).
No read-only diagnostic activates reconciliation, requeues work or repairs data.

For DAG-09 shared atomic requests/attempts, use the separately prepared
[v2 SQL and offline dashboard](../v2/README.md). V2 has separately recorded local checks; they do not replace v1 historical
evidence, establish current retained compatibility or claim dataset readiness.

Owner: [DAG / DAG-05](../../../../docs/plans/DAG-dispatch-and-listings/README.md).
These SELECT-only scripts observe persisted state. They do not claim messages,
repair data, evaluate dataset READY, publish, or activate JobRun preparation.

The additive [operator read contract v1](read-model.md) is DAG-05's bounded handoff
to OPS. `run_steps.sql` returns a separately versioned `readModel` alongside
the original diagnostic fields. [PostgreSQL expectation fixtures](read-model-fixtures.json)
cover run/path/step progress, queue partitions, unknown reasons and capture clocks;
no endpoint or UI is added.

## Safe execution

Use a SELECT-only connection/role and a repeatable-read, read-only transaction.
Set `statement_timeout=5s`, `lock_timeout=500ms` and `ON_ERROR_STOP=1`. A timeout,
parse error, missing run or incomplete window is not evidence of zero backlog or
successful completion. Begin with one run or a small legacy page on a quiet system.
No retained environment is accessed by implementation tests or benchmarks.

Example with a locally configured libpq service (keep credentials out of commands,
reports and this repository):

```powershell
$env:PGOPTIONS = '-c default_transaction_read_only=on -c statement_timeout=5000 -c lock_timeout=500'
psql 'service=omni-diagnostics' -X --single-transaction --set=ON_ERROR_STOP=1 --set='run_ids=["RUN_UUID"]' --set='observed_at=2035-01-02T12:00:00Z' -c 'SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY' -f database/diagnostics/p14/v1/run_steps.sql
psql 'service=omni-diagnostics' -X --single-transaction --set=ON_ERROR_STOP=1 --set='after_id=' --set='row_limit=100' --set='observed_at=2035-01-02T12:00:00Z' -c 'SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY' -f database/diagnostics/p14/v1/legacy_outbox_inventory.sql
```

Replace RUN_UUID with an actual UUID. `observed_at` is the explicit observation
clock, used for lease/availability classification; it is not worker start time.
The transaction controls are part of the invocation, not mutations hidden in SQL.
Tests bind the same psql quoted-value placeholders using JDBC parameters inside
an actual read-only transaction. Do not concatenate unquoted SQL input.

## Query contracts and bounds

| Script                      | Parameters / output cardinality                                                                                                                    | Interpretation and limits                                                                                                                                                                                                                                                                                                                  |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| run_steps.sql               | JSON array of 1–32 distinct existing run UUIDs; one envelope with at most 1024 step rows, at most 8192 predecessor edges; explicit UTC observed_at | Missing/duplicate/oversized run windows are incomplete. Invalid JSON/UUID/time fails. Separate execution and outbox aggregates prevent message fan-out multiplying execution counts. Closed expected counts, identities, failure/unknown state, transitive predecessor waits and published-but-unfinished evidence are independent fields. |
| legacy_outbox_inventory.sql | after_id empty/UUID, row_limit clamped to 1–400, observed_at; one envelope with at most row_limit rows plus a one-row lookahead                    | UUID keyset over all delivery states. hasMore/nextCursor describe only this page; no global zero-alias claim. Rows retain message/work IDs for bounded operator investigation; raw payload and credentials are not exposed.                                                                                                                |

Both scripts return `version=1`. An incomplete run envelope cannot authorize
admission. A complete envelope means the requested structural window was observed,
not that every step is SUCCESS or every dataset is READY. `progress` reflects
execution/membership and outbox BLOCKED evidence; DependencyRegistry retains
READY/exact-version authority. Unknown membership takes precedence; otherwise any
BLOCKED outbox yields FAILED_OR_BLOCKED even when all executions are SUCCESS,
and keeps required successor barriers waiting.

Run membership scans use exact run/step indexes and aggregate all associated work;
the result/parameter limits do not guarantee a fixed number of database pages.
Large fan-out can still be expensive. Review controlled query plans and buffers
before widening a sample. Do not force indexes or invent a universal latency limit.

Inventory states distinguish current identity, a validated historical alias,
malformed/non-object or jsonb-incompatible JSON, missing/invalid work ID, missing work execution, linked
run/parent/definition/payload-parent conflicts and projected unique-key collision.
Collision checks include messages outside the current page. A legacy alias is
evidence for DAG-07 investigation, not permission to rewrite it. Live lease, terminal
delivery state and row count must be reconciled under DAG-07's writer-quiescence policy.
Paging separate snapshots while writes continue is not an atomic global inventory.
Before casting TEXT payloads, both IS JSON OBJECT and
`pg_input_is_valid(payload, 'jsonb')` must pass. Syntactically valid objects with
out-of-range numeric values, Unicode NUL or unpaired surrogates are classified
INVALID_JSON_OBJECT; they cannot abort the page or prevent nextCursor continuation.

## Query plans and measurement

Run `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` only on the SELECT statement, with
the same parameters, read-only transaction and timeouts. ANALYZE executes the
query. Never apply this to UPDATE/DELETE/claim SQL on a retained environment.
Claim benchmarking belongs only in the disposable harness, where rollback and
synthetic state transitions cannot affect retained work.

Record PostgreSQL version, fixture/dataset sizes, state distribution, indexes,
environment, sample clock/window, warmups and sample count alongside planning/
execution time, actual rows/loops, buffer hits/reads and index/scan nodes. Compare
the same workload and input against the production snapshot/scoped SELECT or
documented FIFO reference. Differences are measurements, not SLA/pass thresholds.
`pg_stat_statements` is optional and is not required by this pack.

See the [metric/read-projection dictionary](metrics.md),
[measured report](benchmark-results.md) and [source-bound JSON](benchmark-results.json).
Reproduce with `nx run platform:test --args="--tests=*JobRunDispatchBenchmarkPostgresTest"`
from workspace root. The harness uses five warmups and 30 measured samples,
six synthetic workloads, test-only JDBC/pool instrumentation, actual query plans
and rollback-only claim measurement. Fake Kafka and synthetic applyStatus calls
do not measure real worker/provider processing. It is included in the full Platform
regression, never an automatically executed retained-database benchmark.

## Compatibility and recovery

Requires the existing V12/V13 schema and PostgreSQL 16 (`IS JSON OBJECT` and
`pg_input_is_valid` guard object shape and jsonb conversion). No migration, extension, role, index, metric persistence,
worker contract or runtime configuration is added. Remove the diagnostic client
session to stop using the pack; no data rollback is needed. Do not edit applied
migrations, fabricate execution SUCCESS or infer dataVersion/lineage from these
observations. Physical history deletion and compatibility retirement belong to DAG-07.

## DAG-07 cutover boundary

legacy_outbox_inventory.sql remains the read-only pre/post-cutover inventory.
It can inspect V14 historical aliases/poison rows; V15 validates the entire
population, normalizes only valid aliases and rejects malformed/unresolved or
conflicting identity and projected collisions atomically. CURRENT_IDENTITY alone
does not validate every parent/definition field. The new identity trigger blocks
recreation of poison/missing/mismatching execution IDs. Application candidate
readers resolve only the actual work FK after V15; active NULL-JobRun work remains.
Follow the [authorized deployment procedure](../../../../docs/operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07).
SQL fixtures deliberately covering old poison data target V14; normal runtime
regressions and actual post-upgrade services exercise V15 without disabling guards.
