---
name: manage-plans
description: Check the status of an Omni implementation plan, identify the next eligible roadmap increment, audit documentation, or synchronize an approved plan with all affected documents.
---

# Manage Plans

Use [AGENTS.md](../../../AGENTS.md) for execution permissions. Apply the [evidence](../../references/evidence-policy.md) and [migration](../../references/migration-policy.md) policies.

- **Check a plan:** Start with its numbered plan and registry entry. Report the
  recorded status, what has been implemented and verified, the remaining gates
  or blockers, and the next action supported by the evidence.
- **Find the next work:** Read the current registry and apply the
  [roadmap selection rules](../../../docs/plans/roadmap/automation-rules.md#selection-rules).
  Name the first eligible increment and explain its priority, dependencies,
  owner decisions, and verification gates. If none is eligible, name the blocker.
- **Audit documents:** Follow the [document audit](references/document-audit.md).
- **Synchronize documents:** After authorized changes or an approved decision,
  complete the workflow below and finish with the same static audit.

Status, next-work, and audit-only requests are read-only. Use registry evidence directly for status. When a source claim needs validation, reuse the [source trace](../explore-codebase/SKILL.md#source-trace) and request a [boundary assessment](../review-architecture/SKILL.md#boundary-assessment) only for unresolved design questions.

## Canonical owners

- [Plan standard](../../../docs/governance/001-implementation-plan-standard.md): mandatory sections, contract declarations and coverage requirements.
- [Roadmap](../../../docs/plans/roadmap/README.md) and [increment registry](../../../docs/plans/roadmap/implementation-increments.md): scheduling, status, dependencies and ownership.
- [Automation rules](../../../docs/plans/roadmap/automation-rules.md) and [cross-phase rules](../../../docs/plans/roadmap/cross-phase-rules.md): authority, readiness and completion.
- The numbered implementation plan: bounded behavior and acceptance evidence.
- [ReleaseNotes.md](../../../ReleaseNotes.md): dated execution and decision history; do not create or require an absent `roadmap/execution-log.md`.
- [Documentation overview](../../../docs/README.md) and [document registry](../../../docs/INDEX.md): canonical references and non-ADR document inventory.
- [ADR registry](../../../docs/adr/README.md) and its numbered records: accepted architecture, amendments and supersession. The increment registry owns implementation status.

## Workflow

1. Identify the requested update and its canonical owner. Inspect the minimum
   relevant plan/registry/source/evidence; preserve historical records and unrelated
   worktree changes. Apply the [graph workflow](../../references/graph-workflow.md).
2. For source or contract changes, reconcile graph impact against Platform,
   Analyzer, Ingestor, Query Service, Console, shared contracts/libraries,
   persistence, configuration, tests and operations. Record concrete impacts or
   no-impact reasons; bounded graph results cannot prove cross-language isolation.
3. Keep the plan's required sections and explicit contract decisions. Follow
   producers/consumers, compatibility, migrations, READY-last, exact lineage and
   storage ownership when applicable. Do not edit generated contracts.
4. For documentation-only factual corrections, use current source, approved
   decisions and existing recorded checks. Keep the original evidence dates and
   scope, and run checks relevant to the documentation change. For increment
   verification or completion, require the full applicable gate, feature/source/test
   matrix and attributable coverage. Use declared Nx targets where available and
   follow AGENTS.md and explicit user limits. For owner-run results, consume the
   [recorded conclusion](../finalize-increment/references/owner-run-verification.md)
   as owner-supplied evidence. Report failed, incomplete and not-run checks as
   recorded.
5. After a plan is approved or changed, follow its decisions and evidence to all
   affected documents in the same change. Start with the plan, registry, roadmap
   summary, release notes, direct dependent readiness, and the
   [roadmap diagram](../../../docs/plans/roadmap/roadmap.md). Review both documentation
   indexes, architecture, flows, Kafka, data lake, database, deployment, ownership,
   service guides, and repository guidance. Update every affected document. Record
   a concrete no-update reason for each reviewed area unaffected by the plan.
   Link to canonical facts and preserve historical records as historical.
   For architecture claims, check the numbered ADR and ADR registry against approved
   amendments and successor decisions. Preserve decision history, identify the exact
   scope superseded, and link the active authority from older records and affected
   guides. Keep ADR decision status separate from implementation, rollout and
   verification evidence. If the update would change an accepted decision, obtain
   owner approval and follow the ADR registry's numbering and linking rules.
6. Run applicable post-edit checks and change detection on the final diff.
   Apply the [document audit](references/document-audit.md) to the plan and all
   affected documents. Resolve blocking link, dependency, scope, and evidence
   findings, and repeat affected checks after a fix. Return the audit and final
   impact results to the caller without restarting acceptance or attestation. A missing, inconclusive, or
   failed audit blocks documentation synchronization and increment completion.

## Status and authority

Use registry statuses only. Do not promote an increment merely because source,
a commit, broad tests or an owner attestation exists. Completion needs the full
acceptance, reconciled impact, attributable coverage, required checks, documentation
and applicable runtime/delivery evidence. CI/Git/deployment gates apply only when
the owning increment or delivery workflow requires them.

Keep `owner_verified` separate from semantic completion; record attestation only
through [finalize-increment](../finalize-increment/SKILL.md) after explicit owner review. During synchronization consume the supplied evidence and report gaps.
Verifier ID is optional and must not block attestation. Omit attribution unless
explicitly supplied; never fabricate attribution or owner review.

Resolve stale factual descriptions using canonical precedence. Ask for an owner
decision only when reconciliation would change approved product/architecture,
contract strategy, material phase order, destructive rollout or acceptance scope.
Do not weaken criteria, rewrite historical results or silently enable deferred work.

## Report

State the documents/evidence changed, executed checks and attributable coverage,
static audit outcome, current increment status and any remaining gates. Distinguish
local verification from CI, deployment, providers and live runtime. Do not commit,
push, merge, deploy or change permissions without authorization.

## Visual review and debt decisions

For material architecture changes or multi-stage plans follow the [visualization and debt guide](../review-architecture/references/visualization.md). Show before/after, required and optional dependencies, and owner gates. Small internal fixes need no diagrams.
