# Plan 032 — Indicators Correctness, Scale and Query

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

Status: **P15-I1 in progress, P15-I2 pending, P15-I3 verification pending**. The
[increment registry](../registry.md#increment-registry)
owns their status and dependencies. Horizontal scale is deferred under
[TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale).

## Goal

Make daily Indicators a reusable, reproducible input for independent downstream
signals and support low-latency reads without weakening exact-date READY.

## Outcome

### Current source baseline

Inspected local `main` at `403b085`. The Analyzer and Query Service paths
cited below match HEAD in the inspected worktree.

- [Analyzer handler](../../../apps/analyzer/app/indicators/handler.py) resolves READY
  EOD, validates approved input versions on the bound path, requires the exact
  business date and persists `eod_data_version`. Each invocation calculates over
  EOD history through the cutoff. [The shared write helper](../../../libs/py-common/py_common/storage/atomic_work.py)
  reads, merges and rewrites the output file for a day. This creates repeated
  work for same-symbol multi-day backfills. Historical correction propagation
  remains open under [TD-019](../../technical-debt/019-historical-recalculation-and-outcome-invalidation.md).
- [The Indicator consumer](../../../apps/analyzer/app/indicators/kafka.py) has an
  opt-in, bounded concurrency pilot. Its default width is one. Independent
  VERSIONED outputs can overlap and same-file operations are ordered within
  the worker. The [Plan 027 fixture](../WRK-worker-throughput/design.md#verification)
  measured 4.75 s versus 4.39 s at widths one and four. This is a small local
  fixture, with multi-replica safety and representative capacity still open.
- [Query manager](../../../apps/query-service/app/manager.py) resolves datasets
  before looking up an in-process result cache. [Dataset resolution](../../../apps/query-service/app/storage.py)
  can read and filter snapshot bytes on that path. The cache key uses SQL,
  parameters, row limit and view-to-version mappings. A cache-first read path
  needs complete logical dataset, scope and result-visibility identity.

Local baseline on 2026-12-09: `nx run analyzer:test --skip-nx-cache` passed
285 tests and `nx run query-service:test --skip-nx-cache` passed 70 tests.
The Query Service rerun used a workspace-local pytest base temp directory
after environment permission errors. These tests establish the existing
suite baseline. The capacity and new acceptance checks below remain pending.

### First implementation checkpoint

- P15-I1 exercises the Indicator handler through the approved EOD route.
  Fixtures check causal values against full-history replay, independently
  verify MA20, reject a missing exact session and verify date-local correction
  and lineage. The MACD warm-up fix preserves nullable numeric columns
  before 26 observations. Chikou is excluded from causal reuse.
- The existing Testcontainers Indicator benchmark passed on 2026-12-09.
  Mean goal time over two four-file samples per width was 4.70 s at width
  one, 4.42 s at width two and 4.39 s at width four. The same-file failure
  and retry preserved the earlier accepted row. This is fixture evidence.
  A separate 16-by-16 in-memory Parquet comparison measured per-handler
  p50 of 31.54 ms for independent files and 39.75 ms for the same output
  file. Registration and READY were outside that local stage measurement.
- P15-I2 has an offline candidate for 16 mature dates with one frozen EOD
  version. It matched the numeric and null results of per-date replay and
  reduced EOD reads from 16 to one. The candidate clears the chart-shifted
  Chikou at each requested cutoff. It still needs warm-up boundary checks
  and a write design preserving per-date proof. Production still computes
  and writes through existing job boundaries.
- P15-I3 implements metadata-first cache lookup for eligible queries over
  validated immutable versions. A warm hit checks all exact storage
  coordinates without downloading Parquet. Mutable readers still use the
  normal load path. The in-process cache uses the existing max-result byte
  limit as a total payload budget. Live or retained rollout and cache
  latency under representative traffic remain unverified.
- Analyzer passed 291 local tests and Query Service passed 76. Query manager,
  resolver and SQL validation each exceeded 80% line and branch coverage in
  the suite. The isolated benchmark and application tests do not establish
  production capacity.

### Implementation increments

P15-I1 and P15-I3 may run in parallel after approval. P15-I2 starts after
P15-I1 and may overlap with P15-I3. The compute increments own Analyzer and
shared storage work. P15-I3 owns Query Service and its tests and uses frozen
existing READY inputs and snapshot fixtures. Any proposed change to shared
storage or readiness contracts is reviewed separately before concurrent
implementation. The primary agent owns shared planning and integration docs.

1. **P15-I1 — Indicators replay parity and baseline.** Use pinned EOD fixtures and the current
   full-history calculation as the comparison baseline. Verify point-in-time
   behavior independently with known values, per-indicator warm-up, nulls,
   exact sessions and tolerance. Classify fixed-window versus recursive
   indicators and exercise late/corrected EOD. Measure daily many-symbol and
   backfill same-symbol many-day cohorts. Record p50/p95, rows and bytes
   read/written, compute and queue time, peak memory and time to READY.
   Retain the baseline and fixture identity for repeat comparisons.
2. **P15-I2 — Indicators same-symbol backfill efficiency.** After P15-I1, prototype bounded
   same-symbol multi-day replay with pinned inputs and reuse reads or shared
   prefix computation where parity holds. Emit exactly requested sessions
   with their own lineage and proof. Check shifted or lookahead-sensitive
   columns separately before sharing calculations across daily cutoffs.
   For recursive state, test a validated checkpoint or replay from a known
   valid boundary. Compare single-day update and grouped write on a disposable
   fixture before choosing a write format. Use TD-019 for rules on affected
   dates and stale lineage. Production historical repair requires its own
   approved change.
3. **P15-I3 — Version-aware Query Service cache.** Measure its
   own cold and warm read baseline against existing READY snapshots.
   Resolve authorized logical refs against authoritative
   READY and bind exact version, schema and proved coverage before lookup.
   For immutable, validated versions, use a byte-bounded per-instance cache
   keyed by canonical dataset and partition, view, version, effective scope,
   validated SQL, parameters, row limits and visibility scope where relevant. Cache
   only deterministic results and coalesce same-key misses. Keep a validated
   read path for mutable or otherwise unproven inputs. A latest lookup must
   resolve fresh authority. Preserve pinned reads and scope checks. A shared
   cache is a separate decision driven by observed cross-replica duplication.

## Dataset Outputs

No analytical dataset output. Preserve the existing Indicators
dataset in the baseline. Any path or layout change stemming from P15-I2
requires a separate decision, compatibility evidence and rollback.

## Metadata Outputs

Reuse PostgreSQL READY and exact EOD/Indicators lineage under
[ADR-008](../../adr/008-postgres-output-readiness.md). Keep validated Parquet
and registration before eligible READY and preserve the previous accepted
version on failure. Cache entries have no readiness authority.

## Algorithm Feature Outputs

Existing indicator numeric values and warm-up/null semantics are the
compatibility baseline. P15-I1 records algorithm/provider versions and the input
known at each eligible session. Reusable feature additions require a separate
inventory decision.

## Algorithms Unlocked

Version-bound feature reuse for Market Waves and technical entry setups.
Each evaluates independently on its own coverage requirements and can opt in
to shared Indicators features when availability and point-in-time parity are
established.

## Contract Impact

Planning only. P15-I1 uses existing Kafka/protobuf, object-storage metadata,
public APIs, data paths, ownership and environment contracts. P15-I3 proposes
internal resolver/cache changes. P15-I2 may affect job boundaries or storage
and needs owner approval and producer/consumer review before any public
contract, config or schema change.

## Field/DTO Inventory and Bounded Delivery

P15-I1 inventories existing `business_date`, `eod_data_version`, Indicator source,
timeframe and algorithm configuration, and the approved readiness proof.
P15-I3 adds candidate internal query cache identity as described above.
P15-I2 must identify any durable field or transport changes before coding
them. There is no proposed legacy schema migration in this plan.

## Repository Guidance Updates

Analyzer owns calculations, and Platform owns admission, completion and READY.
Ingestor continues supplying EOD; listings and historical EOD admission stay
under Plan 030. Query Service owns the read-path change. Console needs no
contract change for P15-I3. Shared storage/helpers may change only where tests
cover their other consumers. The Indicators flow, planning indexes and
roadmap navigate this proposal. Kafka, database, data lake, deployment,
service guides and agent rules require updates when an approved implementation
changes their current behavior.

## Verification

| Work                                                       | Evidence                                                                                                                                                                                                                          |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P15-I1/I2 — Analyzer and shared storage                    | Known-value fixtures, cutoff/replay parity, correction and overlap, identical-input idempotency, write/registration failure, exact downstream lineage. Run `nx run analyzer:test` and `nx run py-common:test`.                    |
| P15-I3 — Query Service                                     | Storage spy proves zero Parquet reads on an eligible warm hit. Exercise missing READY, changed version, distinct partition/scope, visibility, mutable bytes, concurrent miss and fallback cases. Run `nx run query-service:test`. |
| Ingestor, Console, contracts, configuration and operations | Preserve existing boundaries. If P15-I2 changes a wire, config or operational surface, add the applicable declared targets and integration cases before rollout.                                                                  |

Record actual stage measurements, coverage and source/test attribution.
Require at least 80% line and 80% branch coverage on changed critical logic.
Reconcile graph impact with direct source and producer/consumer, storage and
operations boundaries before each increment closes.

## Acceptance Criteria

- P15-I1 establishes a reproducible baseline for both workloads and makes every
  numerical or lineage difference attributable to a known input or algorithm.
- P15-I2 improves measured reads, writes or processing time on same-symbol
  backfill while satisfying parity, exact coverage and READY preservation.
- P15-I3 preserves authorization, version and scope isolation and removes
  Parquet reads on eligible warm hits.
