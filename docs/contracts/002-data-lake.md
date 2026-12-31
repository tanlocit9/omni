# Data Lake

DAG-10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

November 18: [TD-020](../technical-debt/020-session-runtime-operations.md) defers
continuous fleet-wide rollout/recovery qualification and 12-hour reconciliation
activation for session-based use. Per-affected-partition proof/byte validation and
immutable write safety remain mandatory; pinning does not enroll historical rows.
Older descriptions of the periodic schedule are future scope under that debt.

November 16: [legacy global JSON discovery is retired for active readers](../references/020-i10-postgres-only-cutover.md).
PostgreSQL defaults retain exact work/attempt/version and Parquet-byte validation.
The local \_metadata/metadata.json key has a recoverable delete marker; no Parquet,
immutable version or registration was deleted. Unregistered history is not READY.
Historical manifest-authority descriptions below do not override this decision.

Frozen worker proofs select their exact atomicAttemptId after a newer work refresh;
V26 retains only actual immutable VERSIONED READY promotions for that historical
lookup. Work/date/version checks and exact Parquet version validation still apply.
No path, writer owner or mutable CANONICAL history guarantee changes. See
[frozen attempt reads](../references/017-i10-versioned-storage.md#frozen-attempts-across-refresh).

New DAG-10 commands retain Parquet write/read-back and exact-version validation, then
send [one completion with status and registration](../references/018-i10-worker-completion.md).
This changes the completion transport, not dataset ownership, paths or row-version rules.

Current DAG-10 opt-in: [immutable backend versions and frozen merge bases](../references/017-i10-versioned-storage.md)
preserve logical paths and row-scoped identity. Versioned workers read back their PUT
version and approved readers never use mutable fallback. Existing files require a
fenced physical pin; runtime never enables versioning or deletes retained versions.
Use `REFRESH` to fetch provider EOD again and recalculate downstream, or
`PREFER_EXISTING` to prefer covered EOD from the accepted base. The November 5 wording below is historical.

Indicators backfill (2026-11-05) preserves existing paths and merge keys. Force
checks exact EOD day rows, reuses them when present, and recalculates Indicators;
registration/SUCCESS still precede scoped READY. It never refreshes the canonical
discovery JSON directly. See [semantics and writer window](../references/009-indicators-backfill.md).

Owner scoped-data amendment (2026-11-03): READY covers exact registered work rows
already present in canonical Parquet, not the whole file. Additive workScope and
row-based versions preserve unrelated days/symbols; new enrollment does not require
whole-file snapshots. Frozen approvals remain provenance, separate from perpetual
freshness. See the current identity handoff for compatibility and cutover gates.

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. The DAG-10 migration sequence and the private work lookup
are documented in the [current identity handoff](../references/007-p14-i10-work-identity.md). DAG-10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

## Private PostgreSQL snapshot reads

The private readiness API has 200-item / 4 MiB byte-bounded pages; readers advance
by `nextOffset` (actual returned count), never the requested limit. Revision stays
fixed across the catalog read. Python derives the snapshot path from the configured
logical dataset/partition/dataVersion and rejects mutable or mismatched addresses
before binding queries. Exact bytes/schema/lineage validation remains required. Confirmed-signal
snapshots require both persisted component references on every row; incomplete
historical provenance cannot be backfilled as READY. Legacy manifest compatibility
does not waive this strict snapshot gate.
See [paired contract and current evidence](../references/006-p14-i10-ready-integration.md#contract-review--2026-11-03-utc7).

## DAG-10 immutable output snapshots — owner approved 2026-11-02

Existing EOD/indicator/signal workers can additionally publish immutable byte
snapshots with OUTPUT_SNAPSHOTS_ENABLED=false by default. Shared configured route:
`_output-snapshots/{dataset}/{partition_hash}/{data_version}.parquet`. partition_hash
is SHA-256 of the normalized partition JSON (sorted keys, compact separators);
data_version is the SHA-256 hex suffix of the canonical dataset dataVersion.
Canonical version hashing still uses the trusted original logical object identity,
its checksum/schema and persisted lineage, not the new physical snapshot filename.
No physical paths are added to Kafka business messages.

Snapshot publication validates encoded/read-back bytes before the canonical write;
existing conflicting snapshot bytes fail closed. Version reads recheck identity,
bytes/checksum/length/schema/lineage. All conforming same-version writers publish
identical bytes; no S3 Object Lock/WORM or external-writer exclusion is claimed.
At this historical checkpoint, JSON remained authoritative. The November 16
PostgreSQL-only amendment superseded that reader behavior.
This API creates no READY/latest pointer and no recovery journal, automatic repair
or GC. Lost ACK can leave an orphan and a reported failure. Additional durable
worker recovery is explicitly deferred by the owner. Sector/intraday publication
protocols are unchanged. Fresh local verification and remaining gates are recorded
in the current handoff below; the earlier source-only checkpoint is historical.

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

See [ADR-008](../adr/008-postgres-output-readiness.md) for current PostgreSQL
readiness, validated bytes and the deferred reconciliation schedule.
See [DAG-10 scope and acceptance](../plans/DAG-dispatch-and-listings/design.md#dag-10--output-metadata-registration-and-execution-watchdog).

Sector Transition as-of correction (locally verified; activation remains separately gated): outcomes work day
D scans historical prediction origins T < D and appends only mature, missing rows.
The dataset keeps evaluation_date=T and resolved_date<=D; paths/keys/columns stay.
Analysis prediction/decision/probability identities and evaluated outcomes are
immutable on sequential replay: conflicts reject, zero new rows cause no write.
These application checks are not distributed writer exclusion or object-level
transactions. See [behavior/rollout boundary](../plans/DAG-dispatch-and-listings/design.md#sector-transition-outcomes-as-of-correction--2026-10-30).

EOD-to-indicator repair (2026-10-30): `ParquetStorage.read_bound_dataframe`
recomputes the canonical dataset version from the same byte buffer it decodes,
using the manifest schema/lineage and object checksum. Stale metadata or a changed
mutable object cannot be relabelled as the approved input. This protects the
indicator read path; it does not add all-writer exclusion, immutable historical
versions or equivalent guarantees for other consumers. Paths/owners are unchanged.

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

Planned DAG handoff — 2026-10-29: DAG-08/DAG-09 work identity does not change physical partition paths or dataset ownership. Future writer output writeKey is separate from atomic work and intentId; dated work/dedup does not solve approved-version binding or mutable metadata/bytes races.
This note changes no implementation, configuration, preparation flag or existing
runtime contract. See [current scope](../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

Omni stores market and analytical datasets as Parquet files in the `stock-data` bucket on MinIO/S3-compatible object storage.

Canonical path patterns live in [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml). This document explains dataset ownership and producer/consumer relationships.

Canonical EOD and indicator Parquet paths are mutable: their current writers
replace objects at those paths. A metadata `dataVersion` fingerprint is not itself
an addressable historical snapshot. Platform's admission-time approved versions do
not currently pin the indicator worker's read. The
[shared-ancestor integration](../operations/004-job-run-admission-rollout.md#shared-ancestor-integration--2026-10-27)
reproduces successful execution with a newer input after another run updates the
same partition. READY/current metadata and scheduler fencing do not close this
cross-run snapshot-safety gap; default-flow activation remains blocked.

## Dataset Map

```mermaid
flowchart TD
  Provider["External data providers"]
  Ingestor["Ingestor"]
  Analyzer["Analyzer"]
  Symbols["symbols/{exchange}.parquet"]
  EOD["eod/{exchange}/{code}.parquet"]
  Intraday["intraday/trades/provider={provider}/exchange={exchange}/trading_date={date}/symbol={symbol}/trades.parquet"]
  RealtimeTicks["realtime/ticks/source={source}/exchange={exchange}/trading_date={date}/symbol={symbol}/archive_version={version}/part={part}.parquet"]
  Indicators["indicators/{source}/{timeframe}/{exchange}/{code}.parquet"]
  Signals["signals/{strategy}/{timeframe}/{exchange}.parquet"]
  SymbolFeatures["features/symbol/{timeframe}/{exchange}/{code}.parquet"]
  SectorFeatures["features/sector/{timeframe}/lv{sector_level}/{sector_code}.parquet"]
  Backtests["backtests/sector-rotation/{strategy}/{timeframe}/lv{sector_level}.parquet"]
  TransitionPredictions["research/sector-transition/predictions/{strategy}/{timeframe}/lv{sector_level}.parquet"]
  TransitionDecisions["research/sector-transition/decisions/{strategy}/{timeframe}/lv{sector_level}.parquet"]
  TransitionProbabilities["research/sector-transition/probabilities/{strategy}/{timeframe}/lv{sector_level}.parquet"]
  TransitionOutcomes["research/sector-transition/outcomes/{strategy}/{timeframe}/lv{sector_level}.parquet"]

  Provider --> Ingestor
  Ingestor --> Symbols
  Ingestor --> EOD
  Ingestor --> Intraday
  Ingestor -. "future; no writer yet" .-> RealtimeTicks
  EOD --> Analyzer
  Symbols --> Analyzer
  Analyzer --> Indicators
  EOD --> Indicators
  Indicators --> Signals
  EOD --> Signals
  EOD --> SymbolFeatures
  Symbols --> SymbolFeatures
  SymbolFeatures --> SectorFeatures
  SectorFeatures --> Backtests
  SectorFeatures --> TransitionPredictions
  SectorFeatures --> TransitionDecisions
  SectorFeatures --> TransitionProbabilities
  TransitionPredictions --> TransitionOutcomes
  SectorFeatures --> TransitionOutcomes
```

## Path Rules

- Exchange names and ticker codes are lowercased in paths.
- Folder names use kebab-case.
- Temporal partitioning is dataset-specific; INTRA-01 intraday trades use the approved
  `trading_date=YYYY-MM-DD/symbol={symbol}` partition and never an incidental run
  identifier. Symbol-level ownership follows EOD: each logical symbol partition has
  an independent readiness pointer.
- Files are overwritten or merged in place depending on dataset strategy.
- Kafka messages must not include bucket names or object names for routing.
- Path construction should use shared path builders backed by [`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml).

## Global Dataset Metadata

Platform PostgreSQL is the active discovery and readiness authority under
[ADR-008](../adr/008-postgres-output-readiness.md). Discovery exposes logical
datasets and partitions with approved versions, schema, statistics and coverage
from registered evidence. Work readiness uses exact work identity, attempt,
registered row scope and frozen input lineage. Physical Parquet coordinates stay
server-side.

### Publication Semantics

Producers write and validate Parquet. Platform commits eligible PostgreSQL READY
after validating completion and declared output evidence. Failed, unpromoted or
missing work does not advance the accepted pointer. Versioned reads check the
exact object coordinate and scoped rows. Active SYNC_METADATA validates
registered PostgreSQL outputs against exact Parquet bytes.

Symbol and sector feature discovery uses the trusted logical paths and exact
coverage dates where registered. Older feature files without authoritative input
version columns cannot establish exact upstream lineage.

### Historical JSON publication

The retired discovery registry used the single object `_metadata/metadata.json`
and supported full, dataset and exact-partition rebuilds. [META](../archive/plans/META-global-dataset-metadata/README.md)
records that design. Legacy Intraday JSON READY artifacts do not supply
PostgreSQL proof for Signals confirmation, which reports
`MISSING_POSTGRES_INTRADAY_PROOF` when proof is absent.

### Data Versioning

`dataVersion` is a deterministic SHA-256 fingerprint of the dataset, normalized
logical partition, schema hash, exact object checksums, and canonically sorted
lineage inputs. `generatedAt` is excluded, so identical persisted content retains
the same identity across retries. Derived Parquet stores authoritative upstream
version columns so synchronization never invents lineage.

### Consumer Resolution

Platform checks PostgreSQL readiness for admission. Workers use the authenticated
private work lookup for exact approved inputs. Query Service uses the private
catalog and work proofs to validate accepted bytes and select registered rows
before querying. Missing proof, unavailable readiness API or a byte/version
mismatch fails or waits at the relevant boundary. Console receives logical
identities and browser-safe metadata. See the
[PostgreSQL-only reader contract](../references/020-i10-postgres-only-cutover.md)
and [READY-to-Query flow](../architecture/flows/007-p14-end-to-end.md#ready-to-query-service-and-console).

## Datasets

### symbols

November 18: collect all provider pages, upsert full row attributes by
(exchange, code), retain absent historical rows/non-null fields, persist and
read back before publishing symbol/sector batches. Failed/inconsistent page
collection publishes nothing; failed Parquet read-back publishes nothing.
Provider absence is not evidence of delisting or removal from Platform membership.
Previously missing rows cannot be reconstructed from a partial provider response.

| Field           | Value                                                                                           |
| --------------- | ----------------------------------------------------------------------------------------------- |
| Config key      | `symbols`                                                                                       |
| Path            | `symbols/{exchange}.parquet`                                                                    |
| Producer        | Ingestor                                                                                        |
| Consumer        | Analyzer, Platform via upsert events                                                            |
| Schema/key      | Exchange-level symbol metadata. Stable keys should include exchange and symbol code.            |
| Update strategy | Upsert all fetched pages, read back persisted rows, then publish non-destructive upsert events. |
| Ownership       | Ingestor owns Parquet production; Platform owns database projection.                            |

### eod

| Field           | Value                                                                                                                                                      |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `eod`                                                                                                                                                      |
| Path            | `eod/{exchange}/{code}.parquet`                                                                                                                            |
| Producer        | Ingestor                                                                                                                                                   |
| Consumer        | Analyzer indicator, signal, and sector-wave jobs; Enrolled workers resolve exact-date EOD work, attempt/version and scoped rows through PostgreSQL proofs. |
| Schema/key      | One symbol per file, keyed by trading date/timeframe data columns.                                                                                         |
| Update strategy | Merge incremental provider rows with existing Parquet and deduplicate by date.                                                                             |
| Ownership       | Ingestor owns EOD Parquet files.                                                                                                                           |

### intraday-trades

| Field           | Value                                                                                                                    |
| --------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Config key      | `intraday-trades`                                                                                                        |
| Logical path    | `intraday/trades/provider={provider}/exchange={exchange}/trading_date={trading_date}/symbol={symbol}/trades.parquet`     |
| Producer        | Ingestor `SYNC_INTRADAY_EOD` handler                                                                                     |
| Consumer        | Analyzer `CONFIRMED_TREND_EQUALS_V2_INTRADAY`; deferred INTRA-02 bars/features; offline research                         |
| Schema/key      | One symbol partition; deterministic UTC timestamp then provider-ID ordering.                                             |
| Update strategy | Write immutable data, read back/validate, write immutable version manifest, then replace symbol-level `READY.json` last. |
| Ownership       | Ingestor owns normalized VCI trades; shared builders own physical path construction/publication semantics.               |

INTRA-01 supports VCI across HOSE, HNX, and UPCOM and the latest completed configured
session only. Following EOD ownership, the logical partition identity is
`(provider, exchange, trading_date, symbol)`. Each symbol partition therefore owns an
independent immutable version history and `READY.json`; publication for one symbol
cannot move another symbol's pointer. Exact duplicate provider IDs collapse;
conflicting IDs, mixed/out-of-session timestamps, cursor ambiguity, unavailable
symbols, reconciliation rejection, or any publication failure prevent replacement of
that symbol's READY pointer. Prior immutable versions and the prior pointer remain
valid. These INTRA JSON publication artifacts are retained; active SYNC_METADATA no
longer publishes global discovery JSON. The historical V2 resolver read the exact
provider/exchange/date/symbol READY pointer and immutable version manifest and
accepted reconciliation READY or WARNING. Active Signals startup excludes that
resolver until intraday has PostgreSQL registration support; no symbol/date or
legacy JSON substitution is allowed.

New immutable manifests include a digest of the manifest bytes in their key.
Equal Parquet bytes retain the same data version and data object, while
manifests with different execution provenance have distinct object keys.
Readers follow `READY.json.manifestPath` for both existing and new manifests.
The mutable READY pointer remains scoped to the logical partition. Publishing
to the same partition concurrently requires coordination at that pointer.

Objects published under the earlier shared provider/exchange/date READY layout are not
valid V2 inputs. They must be republished into symbol-level partitions; consumers do
not infer a symbol from a shared date-level pointer and do not provide a compatibility
fallback.

### realtime-tick-archive

| Field           | Value                                                                                                                                                  |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Config key      | `realtime-tick-archive`                                                                                                                                |
| Logical path    | `realtime/ticks/source={source}/exchange={exchange}/trading_date={trading_date}/symbol={symbol}/archive_version={archive_version}/part={part}.parquet` |
| Producer        | No runtime producer; TICK-03 exposes an injected shared publication callable only                                                                      |
| Consumer        | Shared finite compaction, one-minute bars, and completed-session reconciliation; no live consumer                                                      |
| Schema/key      | Canonical strict rows with exact decimal strings, UTC microsecond timestamps, and `eventId` identity                                                   |
| Update strategy | Bounded content-addressed immutable micro-batches; version manifest before partition `READY.json`; never per-tick writes                               |
| Ownership       | Shared code owns deterministic representation/publication behavior; application runtime ownership is blocked in TICK-04                                |

TICK-03 accepts finite canonical ticks and injected storage ports. Reordered inputs and
exact duplicates produce the same ordered rows and bytes. Publication validates the
persisted part through `ImmutableDatasetPublisher`, writes the immutable version and
manifest before READY, and preserves the prior pointer on pre-READY failure. Compaction
rejects absent, empty, mixed-identity, or conflicting parts and collapses exact
`eventId` duplicates. One-minute bars use UTC event time and completed-session
reconciliation requires exact source/exchange/symbol/date against INTRA-01 normalized
trades. No service invokes these callables, and no provider completeness, correction,
ordering, Kafka, or WebSocket semantics are implied. There is no fallback path, alias,
dual read, per-tick write, or historical rewrite.

### indicators

| Field           | Value                                                                                                                                                                                  |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `indicators`                                                                                                                                                                           |
| Path            | `indicators/{source}/{timeframe}/{exchange}/{code}.parquet`                                                                                                                            |
| Producer        | Analyzer indicator jobs                                                                                                                                                                |
| Consumer        | Analyzer signal jobs and analytical consumers                                                                                                                                          |
| Schema/key      | One symbol, source, and timeframe per file. Keys should include date and indicator columns.                                                                                            |
| Update strategy | Recompute/write from the exact EOD READY version, then publish READY last with one matching EOD entry in `inputs[]`; missing, invalid, or non-READY EOD metadata prevents publication. |
| Ownership       | Analyzer owns indicator outputs.                                                                                                                                                       |

### signals

| Field           | Value                                                                                                                                                                                                                            |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `signals` and compatibility alias `signal-current`                                                                                                                                                                               |
| Path            | `signals/{strategy}/{timeframe}/{exchange}.parquet`                                                                                                                                                                              |
| Producer        | Analyzer signal jobs                                                                                                                                                                                                             |
| Consumer        | Analyzer evaluation jobs, Platform notifications/status consumers, analytical consumers                                                                                                                                          |
| Schema/key      | Strategy/timeframe/exchange-level signal history. Versioned combined rows and DAG-10 row scopes include symbol, signal date, and model_version identity. Omitted model_version in a scope matches only legacy/null-version rows. |
| Update strategy | Upsert matching model-version rows while preserving historical V1 rows; latest state is derived from history.                                                                                                                    |
| Ownership       | Analyzer owns signal calculation and Parquet history; Platform owns notification delivery and operational status.                                                                                                                |

### market-structure

The MSI local publication contract reserves
`features/market-structure/{exchange}/{code}.parquet`. Analyzer owns the output.
The lowercase symbol partition can contain multiple listings across time. Each
registered work owns exactly one `(listing_id, date)` row and can replace only
that row. The current and prior EOD versions and cutoffs are persisted separately.
An eligible empty evaluation carries adjusted OHLC and an empty observation array.

The writer requires an enrolled immutable base and validates the uploaded
version before creating registration evidence. Platform must accept PostgreSQL
proof before READY. The runtime admission and reader milestones are tracked in
[MSI](../plans/MSI-market-structure/design.md#msi-3033-versioned-publication-contract).

### symbol-features

| Field           | Value                                                                                                               |
| --------------- | ------------------------------------------------------------------------------------------------------------------- |
| Config key      | `symbol-features`                                                                                                   |
| Path            | `features/symbol/{timeframe}/{exchange}/{code}.parquet`                                                             |
| Producer        | Analyzer sector-wave symbol-feature jobs                                                                            |
| Consumer        | Analyzer sector aggregation jobs                                                                                    |
| Schema/key      | Symbol-level features by date/timeframe. Includes momentum/return/breadth input columns used by sector aggregation. |
| Update strategy | Precompute per symbol from EOD and metadata inputs.                                                                 |
| Ownership       | Analyzer owns feature generation.                                                                                   |

### sector-features

| Field           | Value                                                                                                                             |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `sector-features`                                                                                                                 |
| Path            | `features/sector/{timeframe}/lv{sector_level}/{sector_code}.parquet`                                                              |
| Producer        | Analyzer sector-wave sector-feature jobs                                                                                          |
| Consumer        | Analyzer ranking/backtest jobs and analytical consumers                                                                           |
| Schema/key      | Sector-level aggregate rows by date/timeframe/sector.                                                                             |
| Update strategy | Aggregate symbol features into sector metrics such as breadth, coverage, contributors, contribution share, and relative strength. |
| Ownership       | Analyzer owns sector aggregation.                                                                                                 |

### sector-rotation-backtests

| Field           | Value                                                                                          |
| --------------- | ---------------------------------------------------------------------------------------------- |
| Config key      | `sector-rotation-backtests`                                                                    |
| Path            | `backtests/sector-rotation/{strategy}/{timeframe}/lv{sector_level}.parquet`                    |
| Producer        | Analyzer sector-rotation backtest jobs                                                         |
| Consumer        | Analytical API/reporting consumers                                                             |
| Schema/key      | Strategy/timeframe/sector-level backtest results keyed by evaluation date and holding horizon. |
| Update strategy | Recompute strategy outputs from sector-feature datasets and forward returns.                   |
| Ownership       | Analyzer owns backtest outputs.                                                                |

### sector-transition-predictions

| Field           | Value                                                                                                                                                                                                                                           |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `sector-transition-predictions`                                                                                                                                                                                                                 |
| Path            | `research/sector-transition/predictions/{strategy}/{timeframe}/lv{sector_level}.parquet`                                                                                                                                                        |
| Producer        | Analyzer Sector Transition analysis jobs                                                                                                                                                                                                        |
| Consumer        | Analyzer outcome-evaluation jobs and internal research consumers                                                                                                                                                                                |
| Schema/key      | Focused T-anchored prediction rows keyed by `evaluation_date`, `strategy`, `timeframe`, `sector_level`, `from_sector`, `to_sector`, and `horizon_sessions`; rows also carry trading-session `target_date`, `sample_count`, and `model_version`. |
| Update strategy | Append missing prediction identities; identical replay is a no-op and conflicting stored values are rejected. Outcomes never rewrite predictions.                                                                                               |
| Ownership       | Analyzer owns research prediction outputs.                                                                                                                                                                                                      |

### sector-transition-decisions

| Field           | Value                                                                                                                                                                                                                        |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `sector-transition-decisions`                                                                                                                                                                                                |
| Path            | `research/sector-transition/decisions/{strategy}/{timeframe}/lv{sector_level}.parquet`                                                                                                                                       |
| Producer        | Analyzer Sector Transition analysis jobs                                                                                                                                                                                     |
| Consumer        | Internal/private research review only unless product/legal approves exposure.                                                                                                                                                |
| Schema/key      | Private focused decision rows keyed by `evaluation_date`, `strategy`, `timeframe`, `sector_level`, `from_sector`, `to_sector`, and `horizon_sessions`; decisions include score, confidence, sample count, and model version. |
| Update strategy | Append immutable research decision identities; reject conflicts and keep visibility as `PRIVATE_INTERNAL`.                                                                                                                   |
| Ownership       | Analyzer owns private research decision outputs.                                                                                                                                                                             |

### sector-transition-probabilities

| Field           | Value                                                                                                                                                                                                                                                       |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `sector-transition-probabilities`                                                                                                                                                                                                                           |
| Path            | `research/sector-transition/probabilities/{strategy}/{timeframe}/lv{sector_level}.parquet`                                                                                                                                                                  |
| Producer        | Analyzer Sector Transition analysis jobs                                                                                                                                                                                                                    |
| Consumer        | Internal research diagnostics and model evaluation.                                                                                                                                                                                                         |
| Schema/key      | Full-universe transition probability rows keyed by `evaluation_date`, `strategy`, `timeframe`, `sector_level`, `from_sector`, `to_sector`, and `horizon_sessions`; rows include `target_date`, `probability`, `sample_count`, and `model_version`.          |
| Update strategy | Append immutable probability estimates derived only from data knowable at or before ANALYZE `evaluationDate` T; self-transitions remain normal candidates and per-`from_sector`/horizon probabilities should sum to approximately `1.0` when samples exist. |
| Ownership       | Analyzer owns research probability outputs.                                                                                                                                                                                                                 |

### sector-transition-outcomes

| Field           | Value                                                                                                                                                                                                                                                                           |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Config key      | `sector-transition-outcomes`                                                                                                                                                                                                                                                    |
| Path            | `research/sector-transition/outcomes/{strategy}/{timeframe}/lv{sector_level}.parquet`                                                                                                                                                                                           |
| Producer        | Analyzer Sector Transition outcome-evaluation jobs                                                                                                                                                                                                                              |
| Consumer        | Internal model evaluation, backtesting, and diagnostics.                                                                                                                                                                                                                        |
| Schema/key      | Realized focused outcome rows keyed by original prediction identity (`evaluation_date`, `strategy`, `timeframe`, `sector_level`, `from_sector`, `to_sector`, `horizon_sessions`) with `resolved_date` carrying the realized horizon date (not a separate uniqueness dimension). |
| Update strategy | Append only missing outcomes from origins T < scan day D once their horizon matures by D; preserve saved facts and reject conflicting updates.                                                                                                                                  |
| Ownership       | Analyzer owns outcome-evaluation outputs.                                                                                                                                                                                                                                       |

## Canonical Parquet date and timestamp types

All implemented analytical producers share the contract in
`py_common.storage.date_contracts`; producer-local dtype inference is not an
authoritative schema contract.

| Meaning                  | Semantic columns                                                                                              | Arrow/Parquet           | DuckDB and readiness metadata      |
| ------------------------ | ------------------------------------------------------------------------------------------------------------- | ----------------------- | ---------------------------------- |
| Business or trading date | `date`, `signal_date`, `evaluation_date`, `target_date`, `resolved_date`, `generated_from_date`               | `date32`                | `DATE`                             |
| Event instant            | `generated_at`, `calculated_at`, `updated_at`, `last_recalculated_at`, `actual_updated_at`, `*_calculated_at` | `timestamp[us, tz=UTC]` | `TIMESTAMPTZ` / `TIMESTAMP_US_UTC` |

The shared decoder normalizes legacy strings and timestamp-backed business dates
before Analyzer joins. Query Service uses readiness schema metadata to cast legacy
physical values into the same DuckDB types. Field names remain semantic.

Existing READY objects are migrated only through a versioned sibling rewrite.
For PostgreSQL-backed work, read back and validate the candidate bytes before
committing eligible READY. Failure leaves the previous READY object and pointer valid; wildcard
and multi-object partitions require a dataset-owner-specific rewrite. See
[Normalize Parquet Date Contracts](../plans/DATA-dataset-readiness/references/parquet-date-normalization-increment.md).

## Future Expansion Paths

[`configs/shared/s3-paths.yaml`](../../configs/shared/s3-paths.yaml) also reserves path keys for future datasets, including the provider-independent realtime tick archive, financials, fundamentals, corporate actions, ownership, news, macro, derivatives, warrants, and ETF data. A configured path is not evidence that a producer, consumer, or runtime capability exists.

## Ownership Summary

| Dataset family             | Producer | Primary consumers                                           |
| -------------------------- | -------- | ----------------------------------------------------------- |
| Reference market data      | Ingestor | Platform, Analyzer                                          |
| EOD prices                 | Ingestor | Analyzer                                                    |
| Indicators                 | Analyzer | Analyzer signal/evaluation jobs                             |
| Signals                    | Analyzer | Analyzer evaluation jobs, Platform notification/status path |
| Sector wave features       | Analyzer | Analyzer sector ranking/backtesting                         |
| Backtests                  | Analyzer | Analytical/reporting consumers                              |
| Sector Transition research | Analyzer | Internal research, diagnostics, and outcome evaluation      |
