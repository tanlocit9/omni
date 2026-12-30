# MIG-003 — Kafka Broker Upgrade

- Status: proposed
- Priority: P1 (weekly report 2026-12-21)
- Owner/operator: Omni owner; operator and window unassigned
- Source: Confluent Platform 7.6.0 single-node combined KRaft broker/controller
- Target: supported Confluent Platform patch or Apache Kafka distribution;
  exact release, license, image digest and upgrade path unselected
- Related: [Plan 007](../plans/DEP-portable-deployment/README.md),
  [Kafka contracts](../contracts/001-kafka-contracts.md),
  [JobRun rollout](../operations/004-job-run-admission-rollout.md),
  [ADR-008](../adr/008-postgres-output-readiness.md)
- Schedule / implementation increments: unassigned; no retained operation authorized

## Context and Motivation

The 2026-12-21 weekly review identified Kafka lifecycle risk. Confluent's
[7.6 interoperability table](https://docs.confluent.io/platform/7.6/installation/versions-interoperability.html)
maps 7.6.x to Kafka 3.6.x, standard support ending 2026-02-09 and platinum
support ending 2027-02-09. Do not assume a commercial support entitlement.
Move to a supported broker without changing Omni messaging semantics.
Replacing the broker distribution, adding partitions, multi-replica scaling,
new schemas and an alternative messaging system are not implicit approvals.

## Source State

Static baseline: main 2f6fd99d4117224411433231decbed40c059532c; PR #47 head
8e6418d4c1492e837a0cddfdf654e70878720fc1 at plan review.
[Infrastructure Compose](../../docker-compose.infra.yaml) declares
confluentinc/cp-kafka:7.6.0, combined broker/controller KRaft, single node,
cluster ID and quorum voter, internal kafka:29092, host localhost:9092,
controller listener and replication factors of one. Kafka log/metadata
directories use /tmp/kraft-combined-logs with **no Kafka volume in that
Compose definition**. A container recreate could lose retained broker state;
do not assume docker compose up or image replacement preserves it. Inspect
actual runtime mounts, cluster ID, node ID, metadata.version, log directories,
image digest, topics, configs, consumer groups, offsets and storage before
choosing a path. No evidence of actual lost data is claimed.

Platform uses Spring Kafka; Python workers use aiokafka through py-common.
Record resolved Java/Python clients, consumer/producer and protocol settings,
deliverable artifact digests and source state. PostgreSQL outbox and accepted
READY/physical proof state are independent of Kafka ACK.

## Target State

A pinned maintained Kafka broker release with a verified source-to-target KRaft
upgrade or explicitly approved migration path. Retained durable broker storage
and documented restore procedure. Preserve listeners or explicitly coordinate
their rollout, cluster identity where required, logical topics, partition
counts, keys, ordering, consumer-group identities and accepted offset semantics.
Maintain the protobuf and job completion contracts.

## Scope and Impact

| Surface                      | Planned impact                                                                                                         |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Platform                     | Producer/consumer interoperability, outbox claims, commit ordering, retry and listing/worker completion                |
| Ingestor / Analyzer          | aiokafka compatibility, assignments, commit/replay, rebalance and in-flight write safety                               |
| Query Service / Console      | No broker dependency change intended; validate end-to-end READY/query/operator behavior and queued requests            |
| Kafka/protobuf               | Broker image/topology configuration changes; no schema/topic/key/partition change intended                             |
| py-common / shared contracts | Client interoperability, test fixtures; no library/wire rewrite expected                                               |
| PostgreSQL / S3              | Preserve outbox, work/attempt identities, accepted proof history and immutable objects; no authority change            |
| Configuration / ops          | Persistent logs/metadata, cluster feature levels, listeners/auth, resource sizing, metrics, backup/restore and cutover |
| Tests                        | Real broker integration, replay/offset parity, cross-service E2E and rollback rehearsal                                |

Update relevant deployment, Kafka, CI and service guidance with actual
implementation decisions. No analytical feature or dataset, public API or storage
path change intended.

## Prerequisites

- Owner assigns implementation scope and chooses target after comparing supported
  Confluent releases and Apache Kafka distributions, upgrade compatibility,
  licensing, available image/digest, Java/Spring Kafka and aiokafka support.
  Candidate selection is not approval of a cross-distribution disk format.
- Inspect KRaft cluster metadata, durable log/metadata paths, mounts and free disk;
  design verified persistence before recreating the existing broker. Source
  container and its writable layer must survive rehearsal/cutover until approved.
- Measure retained workload and service lag; inventory topic configs, partition
  IDs, log start/end offsets, group committed offsets and retention, ACLs,
  cluster/node IDs, transaction/internal topics and outstanding work.
- Pair Kafka backup/snapshot with PostgreSQL, object storage and relevant
  Query SQLite state/config; verify restore in isolated topology. Do not treat
  copying only topic data as preserving consumer offsets or internal metadata.
- Agree outage/RTO/RPO, maintenance window and operator. Target zero loss of
  retained acknowledged job/event state and accepted proofs; verify before
  cutover. No downtime budget yet approved.
- MIG-002 and MIG-001 are related maintenance work, not hard dependencies.
  Verify each supported client/broker combination and avoid joint retained
  cutover so recovery evidence remains attributable.

## Compatibility and Invariants

- Preserve canonical topics/keys/schemas, partition ordering and group offsets.
  Do not reset offsets or replay an entire topic merely to pass migration.
- Record per-topic/partition expected offset ranges and retained payload
  identity; preserve committed offsets exactly for in-place upgrade. For a new
  cluster, use a separately rehearsed mapping with accounted replay and no
  unaccounted gaps/duplicates; numeric offsets alone are not portable.
- Preserve outbox claim/registration/completion ordering, idempotency and
  replay after loss of ACK/commit, frozen bases, READY-last and exact proofs.
  Broker ACK is not a Platform DB commit; Kafka ownership does not fence a
  stale storage writer.
- Preserve KRaft metadata and internal-topic state, required TLS/auth and
  listener behavior. Single-node combined mode has no rolling HA; plan an
  outage. No automatic feature-level finalization.
- Validate dashboard/metrics, consumer lag and failures before resuming.

## Migration Strategy

Compare two routes:

1. Supported in-place upgrade of a stopped, preserved KRaft data clone onto
   durable storage, with documented version hops if needed. Follow
   [Confluent upgrade guidance](https://docs.confluent.io/platform/current/installation/upgrade.html)
   for the selected source and target. Keep existing feature/metadata levels
   until verified and rollback window closes where supported. Never format
   existing storage or generate a new cluster ID to bypass startup failures.
2. New broker cluster with explicit topic, partition, retained log and group
   offset transfer/replay plan if distribution or format compatibility cannot
   be established. Do not assume mirroring retains group offsets or exact
   transactional guarantees. Require separate reviewed mapping, cutover and
   rollback rehearsal.

Prefer the supported in-place route if the actual state is portable and all
gates pass. Never mount original retained broker storage for an experimental
upgrade; capture a stopped consistent copy or provider-supported snapshot.
Do not combine broker change with storage-provider replacement or worker
concurrency refactor. Keep metadata feature advancement as a separate
owner-approved irreversible step when it would constrain downgrade.

## Execution and Cutover

Proposed operator sequence, not an approved executable runbook:

1. On isolated source/target copies verify migration/recovery procedure,
   persistence and all compatibility/replay gates. Preserve source container
   and logs; do not use compose down -v, format storage or reset offsets.
2. After specific retained authorization, disable new schedule/admission and
   producers, drain or explicitly account all outstanding events, lag and
   pending/running/uncertain writers/completion commits. Verify no orphaned
   outbox/completions or uncertain mutation ownership.
3. Stop source broker and clients using approved sequence. Take and verify
   paired backups and record topic/config, partition offset, group, cluster ID,
   metadata feature level, PostgreSQL and object proof inventory.
4. Start candidate using qualified persistence and supported upgrade path; keep
   original data untouched, prevent dual producers and retain old feature level
   where supported. Do not point live clients at an unverified broker.
5. Verify broker metadata, log/offset parity and listener/access; start matched
   clients with dispatch disabled; validate outbox/proof state. Execute approved
   bounded business flow and replay/rebalance checks; resume only after approval.
6. Observe agreed lag/error/saturation and terminal proof metrics. Separately
   authorize feature-level advancement only after rollback/recovery requirements
   are met. Record evidence and owner acceptance.

## Verification Gates

| Gate                   | Acceptance                                                                                                                                         | Result  |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| G1 version/path        | Supported pinned broker and documented upgrade path; Java/Python client matrix and licensing reviewed                                              | not run |
| G2 durability          | Source mounts and metadata inventoried; disposable target restart/recreate retains logs, groups and feature levels                                 | not run |
| G3 compatibility       | Real producer/consumer, listing and worker completion, ordering, retry, duplicate, rebalance and restart regressions pass                          | not run |
| G4 migration rehearsal | Paired restored source state; reconciled topic/partition/log/group inventory and offsets; no unaccounted backlog/DB/proof drift; rollback verified | not run |
| G5 preflight           | Approved window, no unresolved owner/writer uncertainty, consistent backups and confirmed immutable proof bytes                                    | pending |
| G6 cutover             | Authorized bounded E2E, accepted proofs/offset/history parity, observation, owner acceptance; any feature advancement independently approved       | not run |

Use [Platform declared targets](../../apps/core/project.json) (test,
test-integration, test-listing-import-integration, coverage), verify worker/shared
library and contract targets before running; add focused real broker tests for
migration and recovery. Record source/target image/client versions, exact commands,
inventory/digests, test matrix, timing and check results through AGENTS.md.
Critical owned code requires 80% line/branch or documented instrumentation
limitation. No gate passed by static review.

## Rollback and Recovery

Stop on unexpected metadata/cluster ID change, missing topic/group/log range,
offset drift, corrupt data, repeated dispatch/completion failures or missing
accepted proof. Before target writes or feature advancement, stop target and
restore verified prior source image/config/state and paired authority only
after checking compatibility. After target writes, quiesce and preserve both
states; reconcile new messages, offsets and new accepted proofs. Choose
qualified reverse transfer or paired restore with accounted replay, separately
approved. Do not merely repoint clients at stale source or replay blindly.
After metadata/feature advancement, binary downgrade may be unsupported;
explicitly verify supported downgrade or rely on demonstrated paired recovery.
Validate exact proofs and broker state before rolled_back/resume.

## Decommission

Retain source broker/container, logs, approved image, paired backups and
configuration until observation, recovery expiry and owner authorization.
Never remove the source writable layer as part of image deployment or
automatically delete old logs or groups.

## Evidence and Decisions

2026-12-21: weekly-report priority, upstream lifecycle and upgrade guide,
static Compose/source review. Actual mounts, live versions, offsets, topology,
client resolution, migration tests, backup/restore and runtime checks not run.
Open: supported target distribution/release, version hops, persistent volume
handoff, feature-level and recovery strategy, thresholds/window, implementation
IDs and authorization. Migration remains proposed.
