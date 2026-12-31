# MIG-002 — Spring Boot 4.1 Upgrade

- Status: proposed
- Priority: P1 (weekly report 2026-12-21); first proposed migration for delivery
- Owner/operator: Omni owner; operator and window unassigned
- Source: Platform on Spring Boot 4.0.1, Java 21
- Target: Spring Boot 4.1.4 candidate with compatible dependency set;
  recheck supported patch versions before implementation
- Related: [CI quality gate](../development/004-ci-quality-gate.md),
  [Plan 007](../plans/DEP-portable-deployment/README.md),
  [ADR-008](../adr/008-postgres-output-readiness.md),
  [I10 versioned storage](../references/017-i10-versioned-storage.md)
- Schedule / implementation increments: unassigned; no retained operation authorized

## Context and Motivation

The 2026-12-21 weekly review flagged Spring Boot 4.0.x end of OSS support.
Spring's [December release announcements](https://spring.io/authors/mhalbritter/)
identify 4.0.11 as the final OSS 4.0.x release and recommend 4.1.x or 4.2.x.
Choose 4.1.4 for assessment as the smaller supported-line transition, not a
guarantee that it is still the best patch at execution time. This is a
coordinated Platform compatibility and rollout plan, not a feature rewrite.

The [pgJDBC security assessment](#independent-pgjdbc-security-assessment) below
is independently actionable and must not wait for this migration. A patch-only
dependency change should be handled as a bounded maintenance change unless
evidence establishes a material retained-state transition.

## Source State

Static baseline: main 2f6fd99d4117224411433231decbed40c059532c; PR #47 head
8e6418d4c1492e837a0cddfdf654e70878720fc1 at plan review.
[Platform Gradle build](../../apps/core/build.gradle.kts) declares Boot 4.0.1,
dependency-management 1.1.7, Modulith BOM 2.0.1, explicit
starter-kafka 4.0.0, hypersistence-utils-hibernate-71 3.15.3,
Java 21 and unversioned org.postgresql:postgresql. The effective runtime
and test dependency graphs and deployed artifact digest are not established.
PostgreSQL 16, Kafka and object storage remain separate retained services.

Inventory actual runtime versions, active profiles, Flyway schema/checksums,
outbox/attempt/READY state, private tokens and configuration names (not values).
Record the source image and application artifact digests.

### Independent pgJDBC security assessment

Priority P1; proposed maintenance task. No separate MIG ID for a normal driver
patch. Upstream [pgJDBC release information](https://jdbc.postgresql.org/) lists
42.7.15 and fixes for CVE-2026-134841 through CVE-2026-134848 and additional
advisories, including incorrect storage of out-of-range BigDecimal values.
[Backport release notes](https://jdbc.postgresql.org/changelogs/2026-12-14-42.5.7-release/)
describe affected behavior. Source declaration is BOM-managed; do not infer
installed version, exposure, data corruption or exploitability.

1. From root inspect the declared Platform targets with nx show project platform.
   No dependency-insight target exists in the inspected project configuration.
   For this diagnostic only use the existing wrapper from apps/core:

   ```sh
   node ../../tools/run-gradle.cjs dependencyInsight --dependency org.postgresql:postgresql --configuration runtimeClasspath
   node ../../tools/run-gradle.cjs dependencyInsight --dependency org.postgresql:postgresql --configuration testRuntimeClasspath
   ```

   Record requested/selected versions, BOM/constraint origin and resolved
   dependency graph. Verify the actual bootJar BOOT-INF/lib driver and deployed
   artifact/image identity (read-only if authorized); do not assume they match.

2. Compare the resolved and packaged versions against upstream advisories and
   fixed ranges at execution time. Assess actual JDBC modes and usage
   (including numeric mappings, query parameters, TLS and auth configuration)
   without touching retained data. Classify each advisory as affected, not
   affected with evidence, or unknown.
3. If affected, propose an isolated immediate patch to a supported fixed driver
   (42.7.15 or newer qualified patch for the 42.7 line; other lines use their
   documented fixed release). Prefer a compatible BOM; if a narrow version
   override is necessary, record reason, compatibility and removal condition.
   Do not wait for Boot upgrade. Do not introduce speculative driver changes
   if already fixed; record the evidence instead.
4. On disposable PostgreSQL, exercise JDBC/JPA numeric exact round trips and
   out-of-range rejection (including representative BigDecimal boundaries),
   parameterized queries, transactions/rollback, TLS settings where applicable,
   schema migration validation and Platform integration. Reconcile any
   persisted numeric fields in use before proposing a bounded read-only
   retained audit; never silently repair or infer corrupted data.
5. Verify the patched runtime dependency and packaged JAR, run applicable
   Platform test/build/integration coverage, document advisory disposition,
   and deliver a separate maintenance PR if approved. Retained rollout needs
   its own authorization. No patch, data audit or test executed by this plan.

Acceptance: effective runtime and packaged driver versions recorded; all
applicable advisories have evidence-backed disposition; any affected version
has a supported fix and passing targeted tests before its approved rollout.
An unresolved version/exposure blocks a claim of remediation. Boot migration
may prepare in parallel; it cannot reintroduce an affected driver.

## Target State

Pinned supported Boot release and compatible Modulith/Spring Kafka/Hibernate,
Flyway PostgreSQL, JDBC and test/Gradle dependency set. Maintain Java 21,
Platform private API, scheduler admission, transaction and readiness semantics.
No new dataset, schema, Kafka/protobuf, authority, path or public API change
intended; any discovered breaking change needs separate review.

## Scope and Impact

| Surface                       | Planned impact                                                                                                                             |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Platform                      | Build/BOM, configuration binding, security, scheduler/outbox, JPA/transactions, Flyway, Modulith, metrics; review explicit dependency pins |
| Ingestor / Analyzer           | No language/runtime upgrade; private API and Kafka completion integration regression                                                       |
| Query Service                 | No DuckDB/SQLite upgrade; exact PostgreSQL proof API and queued requests regression                                                        |
| Console                       | No UI rewrite; authentication, routes, Jobs and query compatibility                                                                        |
| Kafka/protobuf                | No broker upgrade or wire changes; resolved Java client and consumer/producer behavior tested with current broker                          |
| Shared libraries / contracts  | No Python or protobuf changes intended; validate cross-service compatibility                                                               |
| PostgreSQL and object storage | No schema/physical identity migration intended; preserve history, heads, proofs and versions                                               |
| Configuration / operations    | Pin candidate image, validate config, health, migration flags and rollback; no current defaults changed                                    |
| Tests                         | Platform unit/build/coverage, real PostgreSQL integration, cross-service Kafka and proof/byte checks                                       |

Update relevant setup, CI, service and deployment docs only with verified
implementation changes. No analytical features or dataset outputs.

## Prerequisites

- Owner approves bounded implementation scope and assigns increment if needed.
- Resolve source/target dependency trees, target compatibility matrix and actual
  fixed pgJDBC version as above. Consult [Modulith compatibility](https://docs.spring.io/spring-modulith/reference/appendix.html).
- Review Boot migration notes and configuration deprecations; resolve explicit
  Kafka starter pin, Hibernate utility compatibility and test harness versions.
  Avoid unrelated upgrades and do not change Java major version.
- Record target artifact digests, baseline tests, CI and paired backup/restore
  rehearsal for retained PostgreSQL, Kafka and object storage evidence.
- Agree downtime/RTO, maintenance window and recovery authority; target RPO zero
  loss of accepted proofs and jobs, subject to verification.

## Compatibility and Invariants

Preserve API/auth contracts, job/run/attempt identity, transaction boundaries,
outbox claims and status delivery, exact dataVersion/storageVersionId,
READY-last, frozen lineage and accepted history. Validate Flyway against a
cloned schema and fail on unexpected DDL or checksum differences; do not
auto-enable schema migration or seeding. Maintain existing broker and worker
versions for isolation. No TLS downgrade or fallback to legacy JSON.

## Migration Strategy

Compare supported Boot 4.1 patch candidates and matching dependencies; prefer
BOM alignment to arbitrary individual overrides. Stage the driver patch as
a separate maintenance change when indicated. Build/test a new Platform
artifact against disposable matched infrastructure and a cloned database.
Avoid simultaneous Kafka or RustFS cutover. No schema change expected; if a
migration becomes required stop for separate plan/review.

## Execution and Cutover

Proposed sequence, not executable retained authorization:

1. Capture exact source artifact, configuration, dependency report, baseline
   behavior and paired backup/restore evidence. Build candidate with approved
   dependency set and run G1-G3 in isolation.
2. Approve retained window. Quiesce dispatch, drain outbox and active/uncertain
   workers/completions; preserve Kafka offsets and pending queries. Record
   source proof/registration/head/attempt counts, state and digests.
3. Deploy only the approved matched Platform artifact/config with schedules,
   Flyway mutation and seeding disabled unless separately authorized.
4. Verify DB startup/validation, auth, readiness, private API and existing
   approved bytes; then approved bounded end-to-end work and query.
5. Observe metrics/errors, resume approved activity only after parity and
   recovery gates; retain prior artifact. Record all evidence.

## Verification Gates

| Gate                   | Acceptance                                                                                                                       | Result  |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ------- |
| G1 dependency/security | Effective graphs and bootJar verified; compatible Boot/Modulith/Kafka/Hibernate/Flyway/JDBC set; no affected driver reintroduced | not run |
| G2 Platform regression | Declared Platform build/test/coverage and security/config/DB/transaction regressions pass; no unexpected DDL                     | not run |
| G3 isolated E2E        | Real Kafka, PostgreSQL and S3; admissions, listing import, completions, exact READY and Query/Console parity/retry pass          | not run |
| G4 rehearsal           | Paired backup/restore, retained-like source/target parity and rollback on isolated clone, downtime budget met                    | not run |
| G5 retained preflight  | Drained ownership, exact baseline, approved window/artifact/recovery and zero unresolved blockers                                | pending |
| G6 cutover             | Authorized bounded operation, preserved state/lineage, observation and owner acceptance                                          | not run |

Use declared [Platform targets](../../apps/core/project.json): nx run
platform:test, platform:build, platform:coverage, platform:test-integration,
platform:test-listing-import-integration, and relevant contract/worker/query
targets after inspecting their definitions. Record commands/checks through
existing repository verification policy; critical owned code defaults to 80%
line and branch coverage or documented instrumentation exception. Include
failure, auth, replay, transaction and READY-last branches. No gates passed by
static review.

## Rollback and Recovery

Stop on dependency/config/auth/DB failure, unexpected schema change, missing
proof, transactional or replay regression. Before target writes revert only to
the qualified compatible prior artifact/config with unchanged state and verified
health. After target writes, quiesce and reconcile accepted work, DB schema,
object versions and Kafka offsets before choosing compatible rollback or paired
restore/replay. Never restore only the database over unmatched object/Kafka
state. Do not roll back to an affected pgJDBC artifact as a routine rollback;
identify a patched compatible recovery build. Separate owner authorization
required for retained rollback.

## Decommission

Keep prior compatible artifact, config and verified backups until observation
and owner-approved retention/rollback expiry. No deletion by completion.

## Evidence and Decisions

2026-12-21: weekly-report priority and static source/dependency declaration
review; upstream lifecycle/security references reviewed. Runtime dependency
resolution, vulnerability applicability, benchmarks, tests, deployment and
retained-data checks not run. Open: dependency matrix, target digest, pgJDBC
disposition, implementation ID, outage limit, recovery evidence and explicit
owner execution authorization. Migration remains proposed.
