# Migration Plan Template

Copy to docs/migrations/NNN-short-title.md; replace placeholders and register
the stable ID. See [Migration Plan Standard](002-migration-plan-standard.md).

# MIG-NNN — Title

- Status: proposed
- Owner / operator: TBD
- Source / target environment: TBD
- Related ADRs / implementation increments / runbooks: TBD
- Authorization and window: not granted

## Context and Motivation

Problem, alternatives (including staying on source), rationale and non-goals.

## Source State

Exact baseline, deployed versions, authoritative stores/IDs, inventory,
dependencies, retained state and evidence time.

## Target State

Target versions, topology, authority, unchanged contracts and success outcome.

## Scope and Impact

Platform, Ingestor, Analyzer, Query Service, Console, Kafka/protobuf, storage
paths, shared libraries, PostgreSQL/other persistence, config, tests, security
and operations. Identify changed surfaces and concrete no-impact reasons.
Describe necessary governance and canonical doc updates.

## Prerequisites

Implementation increment IDs/status (or unassigned), approved decisions,
capacity, backup and restore rehearsal, operator responsibilities, maintenance
window and explicit owner approvals.

## Compatibility and Invariants

Required APIs and semantics, identity/lineage preservation, durability,
permissions, logical and physical integrity guarantees, acceptable downtime,
RPO/RTO and stop conditions.

## Migration Strategy

Compare methods, select an approach or name the decision gate. Describe mapping,
checkpointing, idempotency, source ownership, synchronization and risk controls.

## Execution and Cutover

Ordered, bounded phases: baseline; backup; isolate/drain; transfer; verify;
switch; observe; resume. Link reviewed executable runbook or name it as pending.
Record authorization separately for retained operations. Never run placeholders.

## Verification Gates

| Gate | Required evidence / check | Acceptance | Result |
| --- | --- | --- | --- |
| G1 | Preflight | TBD | not run |
| G2 | Isolated rehearsal | TBD | not run |
| G3 | Cutover validation | TBD | not run |
| G4 | Recovery and post-cutover observation | TBD | not run |

Record exact commands, version/digest, environment, inventory counts, integrity
and operational metrics, source/test matrix, coverage where applicable and
reviewer decisions. Do not claim verification from a PR or static inspection.

## Rollback and Recovery

Triggers, last safe rollback point, backup/restore sequence, treatment of writes
after cutover, recovery checks and owner authorization. Explicitly describe
irreversible steps. No uncontrolled dual writes.

## Decommission

Retention, acceptance and rollback-expiry criteria; separate owner permission.
Do not delete source state or backups as a side effect of completion.

## Evidence and Decisions

Dated records with artifact links, check outcomes (including not run), open
decisions, status changes and owner acceptance. Separate implementation evidence
from retained migration evidence.
