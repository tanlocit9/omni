# Architecture Decision Records

## Current readiness decision

[ADR-008](008-postgres-output-readiness.md) governs active PostgreSQL-backed
readiness. Its PostgreSQL-only amendment supersedes JSON readiness authority
from ADR-003. Versioned bytes, frozen exact lineage and READY-last remain required.
See the [reader contract](../references/020-i10-postgres-only-cutover.md),
[TD-020](../technical-debt/020-session-runtime-operations.md) and the
[increment registry](../plans/registry.md) for scope and
delivery status.

The bounded goal API's dataPolicy update uses existing metadata; it adds no new
ADR, protobuf field, storage path or deployment activation.

This directory is the canonical numbered index for accepted Omni architecture decisions. ADR filenames keep the stable `NNN-...` prefix; roadmap phases and implementation plans reference these records but do not replace them.

## How to Use This Index

1. Read the ADR to understand the accepted architectural boundary.
2. Use the roadmap mapping to find when follow-up work is scheduled.
3. Use related implementation plans for delivery detail and verification criteria.
4. Treat current source, roadmap increment status, and execution evidence as the completion authority; an accepted ADR is not proof that every follow-up increment is complete.

## Numbered ADR Registry

| No. | ADR                                                                                              | Status   | Decision scope                                                                                                                                     | Roadmap mapping                                                                                                     | Related implementation plans                                                                                                                                                                                                                                                                                             |
| --: | ------------------------------------------------------------------------------------------------ | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 001 | [Use Nx Monorepo for Multi-service Development](001-nx-monorepo.md)                              | Accepted | Workspace task runner, project graph, and shared Java/Python development boundary                                                                  | Pre-roadmap baseline; applies across Groups A-D                                                                     | [Backend/Core Stabilization](../plans/CORE-backend-stabilization/README.md), [Portable Docker Deployment](../plans/DEP-portable-deployment/README.md)                                                                                                                                                                    |
| 002 | [Use Kafka for Asynchronous Job Orchestration](002-kafka-job-orchestration.md)                   | Accepted | Platform-to-worker asynchronous commands and worker-to-Platform status events                                                                      | Pre-roadmap baseline; Group A Phases 0-1; foundation for Group B Phases 2 and 4                                     | [Backend/Core Stabilization](../plans/CORE-backend-stabilization/README.md), [Cross-Service Proto3 Contracts](../plans/PROTO-cross-service-contracts/README.md), [Job Dependency Guard](../plans/GUARD-job-dependencies/README.md)                                                                                       |
| 003 | [Use Parquet Object Storage as Analytical Data Lake](003-parquet-analytical-storage.md)          | Accepted | Analytical storage, logical path ownership, date/timestamp semantics, and READY-last rewrites                                                      | Pre-roadmap baseline; Group B Phases 3-4; Group C Phases 5-6; Group D Phases 9-10                                   | [Dataset Metadata Manifest](../plans/DATA-dataset-readiness/README.md), [Portable Docker Deployment](../plans/DEP-portable-deployment/README.md), [Intraday EOD](../plans/INTRA-intraday/README.md), [Realtime Per-Tick](../plans/TICK-realtime/README.md)                                                               |
| 004 | [Keep Analyzer Independent from Platform Transactional Database](004-analyzer-no-platform-db.md) | Accepted | Control-plane/data-plane separation and Analyzer persistence boundaries                                                                            | Pre-roadmap baseline; constrains Groups A-D                                                                         | [Backend/Core Stabilization](../plans/CORE-backend-stabilization/README.md), [Dataset Metadata Manifest](../plans/DATA-dataset-readiness/README.md), [Dataset-Component Market Dashboard](../archive/plans/DASH-market-dashboard/README.md)                                                                              |
| 005 | [Centralize Shared Kafka Contracts](005-shared-kafka-contracts.md)                               | Accepted | Shared topic ownership and coordinated Java/Python payload evolution                                                                               | Pre-roadmap baseline; Group B Phase 2                                                                               | [Cross-Service Proto3 Contracts](../plans/PROTO-cross-service-contracts/README.md), [Cross-Service Observability Correlation](../archive/plans/CORR-observability-correlation/README.md)                                                                                                                                 |
| 006 | [Use Precomputed Sector Wave Model](006-sector-wave-precompute-model.md)                         | Accepted | Precomputed symbol/sector features, rankings, and rotation backtests                                                                               | Pre-roadmap analytical baseline; Group A Phase 1 stabilization; Group B Phase 3 manifests; Group D extension inputs | [Backend/Core Stabilization](../plans/CORE-backend-stabilization/README.md), [Dataset Metadata Manifest](../plans/DATA-dataset-readiness/README.md), [Intraday EOD](../plans/INTRA-intraday/README.md), [Dataset-Component Market Dashboard](../archive/plans/DASH-market-dashboard/README.md)                           |
| 007 | [Scheduler Claim and Outbox Boundary](007-scheduler-claim-and-outbox-boundary.md)                | Accepted | PostgreSQL leases, fencing, durable execution/outbox preparation, dependency-aware dispatch, terminal blocking, and reusable safe-write invariants | Group A Phase 1; extended by Group B Phase 4; prerequisite for Group C Phase 7 and Phase 11                         | [Backend/Core Stabilization](../plans/CORE-backend-stabilization/README.md), [Job Dependency Guard](../plans/GUARD-job-dependencies/README.md), [Dependency-aware Outbox Dispatch](../archive/plans/OBX-dependency-outbox/README.md), [Concurrent Workers and Writer Batching](../plans/WRK-worker-throughput/README.md) |

| 008 | [Platform-owned PostgreSQL Output Readiness via Kafka](008-postgres-output-readiness.md) | Accepted | PostgreSQL-only proofs, frozen lineage, READY-last; no direct worker DB access | P14-I10; TD-020 session deferrals; P12 stays deferred | [Plan 030 I10](../plans/DAG-dispatch-and-listings/design.md#p14-i10--output-metadata-registration-and-execution-watchdog), [Writer plan](../plans/WRK-worker-throughput/README.md) |

| 009 | [Point-in-time Market Structure and Entry Research](009-point-in-time-market-structure.md) | Proposed | Causal features, setups and outcomes | Unscheduled; owner-gated | [Plan 031](../plans/MSI-market-structure/README.md) |

## Roadmap View

| Roadmap area                                            | Governing ADRs               |
| ------------------------------------------------------- | ---------------------------- |
| Pre-roadmap inherited platform                          | 001, 002, 003, 004, 005, 006 |
| Group A - Control-plane safety (Phases 0-1)             | 001, 002, 004, 006, 007      |
| Group B - Deterministic contracts and data (Phases 2-4) | 002, 003, 004, 005, 006, 007 |
| Group C - Portable operations and product (Phases 5-8)  | 001, 003, 004, 007           |
| Phase 14 - Output readiness                             | 002, 003, 004, 005, 008      |
| Group D - Higher-frequency market data (Phases 9-10)    | 001, 003, 004, 006           |

| Proposed research (Plan 031) | 004, 006, 008, 009 (Proposed) |

These mappings indicate architectural relevance, not strict phase dependencies. The [canonical roadmap](../ROADMAP.md) and its phase files remain authoritative for ordering and eligibility.

## Numbering Rules

- Use the next zero-padded sequence: `008`, `009`, and so on.
- Filename format: `NNN-short-kebab-case-title.md`.
- Title format: `# NNN: Decision Title`.
- Never reuse or renumber an assigned ADR number.
- Keep superseded ADRs in place and mark their status `Superseded`; link to the replacement ADR.
- Use `Proposed`, `Accepted`, `Deprecated`, or `Superseded` as the status.
- Add every new ADR to both the numbered registry and roadmap view in this file.
- Link related plans from the registry, but keep implementation status in the roadmap rather than the ADR.

## ADR Content

Each new record should contain at least:

```text
Status
Context
Decision
Consequences
```

Add alternatives, migration, security, compatibility, or supersession sections when the decision needs them. ADRs record durable decisions; implementation plans describe how and when to deliver them.
