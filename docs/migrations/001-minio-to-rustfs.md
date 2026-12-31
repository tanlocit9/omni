# MIG-001 — MinIO to RustFS

- Status: proposed
- Owner / operator: Omni owner; operator to be confirmed
- Source: existing Omni MinIO and PostgreSQL retained environment(s); exact inventory pending
- Target: RustFS 1.1.0 candidate; image digest and topology pending qualification
- Related: [Plan 007](../plans/DEP-portable-deployment/README.md),
  [ADR-003](../adr/003-parquet-analytical-storage.md),
  [ADR-008](../adr/008-postgres-output-readiness.md),
  [I10 versioned storage](../references/017-i10-versioned-storage.md)
- Schedule / implementation increments: unassigned; no retained operation authorized

## Context and Motivation

MinIO Community upstream is archived; RustFS offers an actively maintained
Apache-2.0 S3-compatible alternative. RustFS published 1.0 GA in September 2026
and 1.1.0 in December 2026. See [MinIO upstream](https://github.com/minio/minio),
[RustFS releases](https://github.com/rustfs/rustfs/releases) and
[S3 compatibility matrix](https://docs.rustfs.com/en/reference/s3-compatibility).
Evaluate maintainability and actual Omni workloads, not language choice or
vendor benchmark claims. Retaining a pinned MinIO build is the interim
alternative. No RustFS acceptance, provider change or performance advantage is
asserted. Writer Service, horizontal worker scaling and storage layout redesign
are out of scope.

## Source State

Static main baseline: 2f6fd99d4117224411433231decbed40c059532c.
[Infrastructure Compose](../../docker-compose.infra.yaml) uses a MinIO image,
named volume, S3/console listeners, AWS CLI bucket initialization and versioning
on stock-data. Inspect exact deployed digest, storage mode, credentials/policies,
object/version/delete-marker inventory, encryption, retention/lifecycle,
capacity and available backups before rehearsal.

[Shared adapter](../../libs/py-common/py_common/storage/adapters/minio.py)
uses MinIO SDK for reads, writes, listing, copy, delete and exact versioned reads.
Versioned PUT requires enabled non-excluded bucket versioning and returns a
non-null backend version ID; exact GET verifies its response version ID.
The [PostgreSQL-only authority](../references/020-i10-postgres-only-cutover.md)
pins physical storage coordinates through current/historical READY evidence and
frozen bases. Query also validates exact versions before serving data. A
latest-object copy may break old version references even when content matches.

## Target State

RustFS behind the existing S3 endpoint contract, same logical bucket/key
layout, Parquet encoding and SDK where compatible. Versioning enabled before
writes; separate persistent volume and scoped credentials. Preserve every
retained reference and all agreed object/version history. MinIO remains
available until owner-approved cutover and observation are complete.

## Scope and Impact

| Surface                  | Planned impact and ownership                                                                                                             |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Platform                 | Verify accepted heads, registrations, frozen bases, historical attempts and private readiness API; no new READY authority                |
| Ingestor / Analyzer      | Existing shared adapter; verify exact read/merge/write/retry and publication without changed algorithms                                  |
| Query Service            | Verify SDK stat/GET version, approved row validation, DuckDB S3 range reads and queued query recovery                                    |
| Console                  | No UI change expected; verify existing backfill/query workflow through services                                                          |
| py-common                | Keep existing MinIO SDK initially; any incompatibility fix belongs in a separately approved implementation increment                     |
| Kafka/protobuf           | No field/topic or routing change intended; drain and reconcile pending work and completion events                                        |
| PostgreSQL               | Keep logical proof/attempt identity and history unchanged; coordinate preservation preferred; any mapping design requires owner decision |
| Storage                  | Preserve canonical keys, exact bytes, immutable versions, policies, delete markers and retained history                                  |
| Configuration/operations | Candidate image/digest, volume permissions, healthcheck, credentials, bucket init, monitoring and backups; no defaults changed here      |
| Tests                    | Add isolated S3/provider compatibility and E2E coverage in implementation work; no tests executed by this plan                           |

No analytical dataset, algorithm feature, public API, Kafka schema, active JSON
readiness, or storage path changes are proposed. No vendor enum rename is
required. Update deployment/service/data documentation for the actual supported
provider only after capability/rollout decisions; the canonical authority stays
unchanged. Guidance and indexes link the migration now.

## Prerequisites

1. Owner assigns and approves implementation scope: optional isolated RustFS
   Compose profile, compatibility suite, benchmark and migration rehearsal.
2. Qualify a pinned release image/digest against the actual SDK versions and
   storage topology. Compare latency, throughput, CPU, peak/idle RAM and disk on
   identical workloads and durability settings. Set acceptable thresholds before
   declaring readiness. Single-node/single-disk has no redundancy.
3. Inventory every referenced (bucket, key, version ID) including historical
   promoted READY, current heads, frozen bases, pending work and retained query
   references. Include unregistered objects and nonlatest versions in storage
   inventory; do not infer provenance. Determine encryption/IAM compatibility.
4. Owner confirms retention, downtime, RPO/RTO, capacity for distinct source,
   target and backups, environment/window, operator and recovery authority.
   Target RPO for accepted retained evidence at cutover is zero data/proof loss;
   recovery time/downtime limits remain unapproved.
5. Take and restore a paired PostgreSQL/object-storage backup in isolation;
   preserve relevant Kafka/SQLite state and configuration. Verify read-only
   inventory and source image digest before rehearsal.

## Compatibility and Invariants

- Test bucket create/check, location, versioning status, PUT result version ID,
  exact-version GET/HEAD, list/pagination, copy, delete markers, multipart,
  range reads, access errors, missing version, TLS/credentials and restart.
- Compare SHA-256, length, schema, rows, logical dataVersion, work/attempt identity,
  generation, upstream lineage and exact-version response for all referenced
  versions; never substitute mutable latest or JSON fallback.
- Preserve READY-last, last accepted proof on failure, stale-writer fences,
  replay and no duplicate/lost row semantics. Storage HA does not solve
  concurrent read/merge/write ownership.
- Preserve source bucket and immutable history; no automatic GC, retagging or
  historical registration rewriting. A missing proof or physical version is a
  blocker, not a reason to bypass validation.

## Migration Strategy

Prefer an isolated version-preserving transfer only if exact original IDs and
bytes are verified on RustFS. Compare:

- Offline clone of the stopped MinIO volume onto a separate disposable volume:
  investigate supported format/metadata compatibility; never mount the retained
  source volume in RustFS or infer support from successful startup.
- API replication or explicit version-aware transfer: verify version identity,
  history, metadata, delete markers and encryption support. A normal S3 copy or
  [on-demand migration](https://docs.rustfs.com/en/administration/data/bucket/on-demand-migration)
  alone does not establish version preservation.
- If IDs cannot be preserved, stop. Design a separately reviewed physical
  coordinate resolver/mapping or migration protocol with provenance, complete
  reference coverage, immutable-history preservation and rollback; do not patch
  existing registration/history directly. Existing baseline pinning does not
  replace already-versioned heads or historical references.

Select method only after disposable rehearsal; no dual-write rollout. Make the
transfer repeatable with checkpoints and integrity inventory; do not reuse source
credentials beyond scoped access.

## Execution and Cutover

Proposed operator sequence, not an approved executable runbook:

1. In a separately approved window quiesce schedules and admission, drain outbox,
   Kafka commands/completions, active/uncertain writers and queries; resolve
   unfinished ownership without deleting backlog. Verify no source mutations.
2. Record paired backups and restore evidence, exact inventories/versions,
   heads, proof counts, terminal history and digests, Kafka offsets and config.
3. Transfer into a fresh RustFS volume using the qualified method, keep source
   stopped or read-only, verify all references and object inventory.
4. Stop on any validation drift. With explicit cutover authorization, switch
   matched services to the new endpoint with business dispatch disabled.
5. Validate readiness/API and accepted bytes read-only, then approved bounded
   writes/backfill and query with fresh test work; verify historical version
   reads, late-write safety, no unintended READY promotion and reconciliation.
6. Observe agreed metrics, verify rollback/recovery capability, resume only
   owner-authorized activity. Record exact changes and results.

## Verification Gates

| Gate                      | Required acceptance                                                                                                                                                                         | Evidence |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| G1 provider compatibility | Real pinned RustFS; all required S3/SDK/data-path/error/version APIs pass                                                                                                                   | not run  |
| G2 integration            | Isolated EOD to Indicators to Query; historical/frozen versions, retry, failure, stale writer, restart and no READY fallback                                                                | not run  |
| G3 capacity               | Same dataset/topology as baseline, agreed CPU/RAM/disk/p95/p99 and throughput thresholds satisfied                                                                                          | not run  |
| G4 migration rehearsal    | Isolated source clone plus PostgreSQL paired restore; every referenced version matches exact ID and SHA-256 (or separately approved resolver), retained object/version inventory reconciled | not run  |
| G5 cutover preflight      | Drained writers/consumers, matched backups, access policies, approved environment/window and tested recovery                                                                                | pending  |
| G6 retained verification  | Full in-scope proof/version/byte parity, history preserved, approved bounded read/write and recovery checks, observation and explicit owner acceptance                                      | not run  |

Use declared Nx integration/test targets in the owning implementation increments,
including cross-service tests and exact-version fixtures. Record commands,
scope/digests, attributable coverage (default 80% line/branch for critical code),
and check results through repository verification policy. Missing compatibility,
graph or evidence blocks promotion; no gates passed by static review.

## Rollback and Recovery

Trigger on missing/mismatched exact version, corruption, unresolved writers,
unexpected logical state/READY drift, access failure or agreed workload threshold
breach. Before target writes, stop target and restore source endpoint/config
only with paired unchanged PostgreSQL state and verification. After target
writes, do not simply switch endpoints: quiesce, preserve target data and database,
reconcile new accepted proofs/versions and execute an owner-approved recovery
procedure (validated reverse transfer or paired restore plus accounted replay).
No accepted writes may be discarded without explicit owner decision.
Validate exact versions, inventory, lineage, offsets, queue and service health
before recording rolled_back or resuming. Last simple rollback point is before
target mutations; later recovery procedure remains a prerequisite.

## Decommission

Do not remove MinIO volume, old object versions, backups or source credentials
by default. Define owner-approved retention and restore expiry, complete
observation, reconcile accepted history, and separately authorize retirement.

## Evidence and Decisions

2026-12-21: static evaluation of source baseline and upstream documentation.
No image deployed, compatibility tests, benchmark, runtime inventory, migration
rehearsal or retained checks executed. No provider selected as default. Open:
release digest, transfer method, historical version portability, resource
thresholds, RTO/downtime, implementation IDs, environment and owner execution
authorization. Migration remains proposed.
