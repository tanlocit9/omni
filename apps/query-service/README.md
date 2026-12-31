# Omni Query Service

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../docs/references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

## Current operation - November 19

Query Service serves the Console's private dataset, query and dashboard APIs.
Manual EOD Data Health scanning remains planned under OPS-03; it has no current
scan route in app/api.py. Use `nx run query-service:sync` and
`nx run query-service:serve -- --port 8002` from the workspace root. Root `omni:dev`
includes it with HMR; the current Docker application Compose file does not.
Configure private Platform proof API access and storage credentials server-side.

The [IND-03 implementation checkpoint](../../docs/plans/IND-indicators/design.md#first-implementation-checkpoint)
adds a process-local result cache for eligible SQL over immutable versions.
Each hit resolves current READY metadata and checks the exact stored versions
before reusing a result calculated from validated bytes. The ordinary read
path applies when immutable coordinates are unavailable. Retained runtime
performance verification is pending.

Discovery and row resolution use PostgreSQL-only registered proofs. Reads validate
logical work/date/version and the exact bytes supplied to DuckDB; missing evidence
or API/byte failure is unavailable/error, never legacy JSON fallback. Current
catalog discovery and frozen-attempt proof reads are distinct. No credentials or
physical object paths cross the public HTTP boundary.

Bounded goal creation belongs to Platform/Console, not Query Service. The planned
read-only Data Health scanner must not repair data, create backfills or publish
READY. SQLite query queue durability is implemented; the process-local scan cache
is planned;
use a persistent SQLite volume for deployed query history.

See [PostgreSQL-only scope](../../docs/references/020-i10-postgres-only-cutover.md),
[query flow](../../docs/architecture/flows/001-job-execution.md) and the
[Console guide](../omni-console/README.md). Full DAG-10 acceptance/deployment is not
established by the retained bounded read probe or historical checkpoints below.

Private, read-only server-side query boundary for Omni Console. It resolves
logical dataset references through registered PostgreSQL `READY` proofs and executes
bounded SQL with native DuckDB. Object-storage credentials and physical paths
never cross the HTTP boundary.

## Planned OPS Data Health role

[OPS](../../docs/plans/OPS-operator-trust/README.md) plans for Query Service to
execute operator-started, bounded, read-only EOD Parquet scans using the existing
logical resolver and DuckDB boundary. Planned checks cover expected-date evidence,
duplicates/conflicts, required fields, OHLCV validity, corruption, and schema mismatch,
with exact dataset/partition/`dataVersion`/file/check/time provenance. Scans do not
repair data, trigger backfill, or mutate manifests/READY.

Owner decision (2026-10-07): planned scan runs/results use a bounded Query Service process-local memory cache, independent of the existing SQLite query queue. Keys cover logical dataset/partition/dataVersion, requested scope/bounds, and rule/scanner/calendar-evidence versions. Enforce authorization, TTL, entry/byte/finding limits, in-flight deduplication and explicit refresh. Cache loss, eviction, expired IDs and service restart require a new manual scan. Initial scan deployment uses one process; no cross-process/replica continuity or durable history is promised. Do not cache incomplete scans as healthy or reuse findings after inspected objects change. See OPS for the full cache contract. Calendar/lifecycle sources still require approval or explicit narrowing; this section describes planned behavior only.

## API

### Market Structure fixture

Run `nx run query-service:serve-market-structure-fixture` from the workspace
root. This starts the synthetic Scanner and Chart endpoints on `127.0.0.1:8002`
without connecting to the retained stack. Use the fixture target in place of
the regular Query app on port 8002. The regular app reports `503` for these
endpoints until an accepted Market Structure source is configured.

`QUERY_MARKET_STRUCTURE_ACB_PILOT_ENABLED=true` attaches the HOSE ACB source to
the regular app when PostgreSQL readiness and S3 reads are configured. It
requires the existing `X-Omni-User` operator header and exact immutable analysis
and EOD proofs. Old pins unavailable in the
current catalog return `404`.

`GET /v1/market-structure/scanner` returns the shared sample roster, and
`POST /v1/market-structure/chart` takes the full returned analysis pin. Missing
exact proof or bars return `404`. Fixture responses identify their evidence
with `X-Omni-Evidence: fixture`.

The fixed dashboard also exposes `GET /v1/dashboard/ichimoku-signals` with
bounded `exchange` and `limit` parameters. It reads the canonical READY
`signals` partition for `ICHIMOKU_V1`; signal scoring and reason codes are
precomputed by Analyzer and are never reconstructed in Query Service.

`GET /v1/dashboard/signal-history` reads the canonical READY
`TREND_MOMENTUM_V1` daily history partition. Available exchanges are discovered
from matching PostgreSQL READY catalog entries and returned as `availableExchanges`; unrelated
strategies, timeframes, and non-READY partitions are excluded. When exchange is
omitted, the first available exchange in alphabetical order is selected. It also
accepts an optional exact symbol code and a row limit of at most 20. Rows are newest first
and include persisted T+5/T+10/T+15/T+20 returns when evaluation has populated
them; unavailable outcomes remain null. Signal Parquet without eligible registered PostgreSQL evidence remains
`503 unavailable`; use the approved bounded Signals flow to obtain exact work
proofs. File presence or retired JSON metadata does not grant READY.

- `GET /v1/datasets`
- `GET /v1/datasets/{dataset}/partitions`
- `POST /v1/queries`
- `GET /v1/queries/{query_id}`
- `GET /v1/queries/{query_id}/result?format=json|arrow`
- `DELETE /v1/queries/{query_id}`
- `GET /v1/dashboard/freshness`
- `GET /v1/dashboard/market-breadth?exchange=HOSE|HNX|UPCOM`
- `GET /v1/dashboard/top-movers?exchange=HOSE|HNX|UPCOM&limit=5|10|20`

Dashboard endpoints are server-owned, bounded reads. EOD market aggregation limits
partition count, total catalog scan bytes, result rows, timeout, exchange values,
and mover count. Top Movers returns independently ranked gainers and losers for
one allowlisted Top X value. Responses expose an effective data date, generation time, source
`dataVersions`, and truncation where applicable. Missing or over-bound sources
return unavailable semantics rather than zero-valued market metrics.

The service must remain private or sit behind identity-aware access. It accepts
only read-only SQL over logical aliases declared in each query request.
`POST /v1/queries` commits a `QUEUED` record to SQLite before returning `202`.
Bounded background workers use leased, token-fenced claims; expired `RUNNING`
claims are recovered after restart. Status, cancellation, and bounded terminal
result payloads therefore survive process restarts. SQLite runs in WAL mode.

Durable query settings use the standard settings environment-name conversion:

- `QUERY_DB_PATH` (default `data/query-service.sqlite3`)
- `QUERY_CLAIM_LEASE_SECONDS` (default `60`)
- `QUERY_POLL_INTERVAL_SECONDS` (default `0.25`)
- `QUERY_MAX_RESULT_BYTES` (default `16777216`)

The service rejects configurations where the claim lease does not exceed the
query timeout, preventing healthy work from being reclaimed while executing.
Results larger than the durable payload limit finish as `FAILED` rather than
creating an unbounded database record. Production deployments must place
`QUERY_DB_PATH` on a persistent volume; the current Compose files do not yet
include Query Service, so that mount must be added when the service is deployed.

`POST /v1/queries` and dashboard endpoints require the trusted upstream identity
header `X-Omni-User`; anonymous or blank identities are rejected instead of being
recorded under a shared fallback actor. The identity-aware proxy must replace,
not append, this header before forwarding traffic to the private service.

## Historical implementation checkpoints

The dated notes below preserve their original source and verification boundaries.
The current operation/contracts section above supersedes older manifest-default,
shadow authority, retired API-policy and increment-status descriptions. Historical
passes do not certify the present checkout, runtime or deployment.

[PostgreSQL is the active readiness default](../../docs/references/020-i10-postgres-only-cutover.md).
Set the private API URL/reader token. Resolution validates registered row versions
and immutable bytes without legacy JSON fallback; API outage remains an error.
The scoped retained Query/DuckDB probe passes after global JSON retirement.

Graceful shutdown waits for an already started terminal DB completion and its
audit to finish; query execution remains cancellable. This prevents cancelling
the audit after polling observes a committed terminal state. It is not durable
crash recovery. See the [DAG-10 review and source/test evidence](../../docs/references/019-i10-review-20261111.md).

DAG-10 [versioned proofs](../../docs/references/017-i10-versioned-storage.md) carry an
optional storageVersionId. Shared Parquet readers fetch and validate exact backend
versions, combine approved rows and pass the checked buffer to DuckDB. No mutable
fallback or UI/public discovery identity change is introduced.

Shadow catalog comparison uses the Query Parquet validator to compare registered
rows and input lineage against legacy files while returning manifest discovery.
See [comparison scope](../../docs/references/017-i10-versioned-storage.md#shadow-comparison-of-registered-rows).

DAG-10 scoped-data revision (2026-11-03): READY covers exact work rows in canonical
Parquet, with row-scoped versions and frozen work-proof input reads. Other days or
symbols in the same file are independent; whole-file snapshots are not required
for new enrollment. Query executes validated READY rows from the checked buffer.
Deploy matched Platform/shared Python adapters; defaults remain manifest/off.
See [current scope and gates](../../docs/references/007-p14-i10-work-identity.md).

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. Consolidated V19 and the private work lookup
are documented in the [current identity handoff](../../docs/references/007-p14-i10-work-identity.md). DAG-10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

Private PostgreSQL catalog reads enforce both item and byte limits, follow actual
returned cursors under one revision, and derive snapshot addresses from configured
logical identities. Mutable/mismatched addresses fail closed before DuckDB binding;
public catalog DTOs retain their existing shape. See the
[current paired contract tests](../../docs/references/006-p14-i10-ready-integration.md#contract-review--2026-11-03-utc7).

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../docs/references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../docs/references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.
