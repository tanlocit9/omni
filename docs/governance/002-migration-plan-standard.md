# Omni Migration Plan Standard

## Purpose and scope

A Migration Plan describes how to transition an existing environment or retained
state from a defined source to a target while preserving required invariants.
Create one for a storage/database/provider replacement, dataset layout or
retained contract transition, or a coordinated service rewrite with retained
state or a material cutover/recovery boundary. A stateless routine deploy with
no such boundary does not require one.

An [implementation plan](001-implementation-plan-standard.md) owns capability
delivery; an ADR owns accepted architectural decisions; a technical-debt record
owns deferred risk; a deployment runbook owns executable operator procedures.
Migration Plans reference these artifacts rather than duplicate them. A Flyway
migration is executable schema code under database/migrations, not a Migration
Plan. Link implementation prerequisites to actual roadmap IDs when assigned.

## Ownership and numbering

Use [docs/migrations](../migrations/README.md) as migration registry. Assign
stable MIG-NNN IDs matching the folder-local NNN- filename; never reuse an ID.
Register the document in [docs/INDEX.md](../INDEX.md), including roadmap relevance.
The migration file owns detailed status/evidence; the registry summarizes it.
Use the [template](003-migration-plan-template.md). No new Epic/Increment
hierarchy, automatic execution, or competing implementation schedule is created.

## Lifecycle and gates

| Status | Entry condition |
| --- | --- |
| proposed | Scope and alternatives recorded; not scheduled or approved for execution |
| approved | Owner accepts intended transition and scope, not retained-operation execution |
| preparing | Approved prerequisites and isolated rehearsal work underway |
| ready_for_cutover | Required implementation, compatibility, backup/restore rehearsal, invariants and rollback gates pass; owner execution approval still required |
| migrating | Explicit owner authorization for the named environment/window; approved operator procedure running |
| verifying | Cutover completed; required target validation and observation in progress |
| completed | All required migration gates and explicit owner acceptance recorded; decommission separately authorized if applicable |
| blocked | Named unresolved blocker; record preceding state and required decision/evidence |
| rolled_back | Recovery executed and restored invariants verified; record residual risks |
| cancelled | Owner cancels scope; record reason |

Use the normal sequence through completed; enter blocked from any nonterminal
state when a gate fails, record resume state and authorization, and return only
after evidence resolves it. Rollback may be required after migration starts;
report failed recovery as blocked, not rolled_back. Do not mark completed from
implementation status, a PR, a copy count or a smoke test alone.

## Mandatory sections and controls

Each plan must use the template sections: Context and Motivation, Source State,
Target State, Scope and Impact, Prerequisites, Compatibility and Invariants,
Migration Strategy, Execution and Cutover, Verification Gates, Rollback and
Recovery, Decommission, Evidence and Decisions.

Record intended environments, source/target versions, owners, dependency IDs
(or explicitly unassigned), data inventory and authoritative identifiers,
downtime/RPO/RTO constraints, backup/restore evidence, integrity and access
checks, stop conditions, and irreversible operations. Declare each impacted
service, contracts, storage paths, persistence, configuration, tests and
operations, or give concrete no-impact reasons. Reconcile current canonical ADR,
data, flow, deployment and service docs; preserve historic evidence.

For data-bearing changes preserve accepted proofs and exact approved versions,
READY-last and lineage per [ADR-008](../adr/008-postgres-output-readiness.md);
never infer readiness from copied bytes or replace a frozen input with latest.
Do not rewrite immutable history to conceal a migration. A change to accepted
architecture or physical identity semantics needs separate owner review.

## Verification and authorization

Follow [AGENTS.md](../../AGENTS.md) for graph impact, Nx checks, coverage and
evidence. The implementation plan owns code verification; migration gates require
environment-specific inventory, rehearsal, integrity, cutover and recovery
evidence. Record exact commands, source/target revisions, scope, counts, digests,
results and outstanding checks. Distinguish static review, disposable test,
retained rehearsal, actual cutover and owner acceptance.

A plan/PR approval or roadmap runner is not permission to mutate retained data,
activate schedules, switch endpoints, perform rollback or decommission. Obtain
explicit owner authorization for retained changes and their recovery procedure
before the operation; stop on unexpected drift, missing evidence or scope
changes. Keep credentials and private backups outside Git.

Synchronize the migration registry and relevant documentation with decisions.
Only update implementation registry/status when its own gates justify it.
