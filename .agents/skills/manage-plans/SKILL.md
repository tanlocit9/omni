---
name: manage-plans
description: Check the status of an Omni implementation plan, identify the next eligible roadmap increment, audit documentation, or synchronize an approved plan with all affected documents.
---

# Manage Plans

Use [AGENTS.md](../../../AGENTS.md) for execution permissions. Apply the [evidence](../../references/evidence-policy.md) and [migration](../../references/migration-policy.md) policies.

- **Check a plan:** Resolve the key in the [plan catalog](../../../docs/plans/README.md).
  Read the owning plan's increment and verification records. Report scope, recorded
  status, implementation evidence, and remaining gates.
- **Find the next work:** Read the current registry and apply the
  [roadmap selection rules](../../../docs/governance/automation-rules.md#selection-rules).
  Name the first eligible increment and explain its priority, dependencies,
  owner decisions, and verification gates. If none is eligible, name the blocker.
- **Audit documents:** Follow the [document audit](references/document-audit.md).
- **Synchronize documents:** After authorized changes or an approved decision,
  complete the workflow below and finish with the same static audit.
- **Record a proposal:** Use [Backlog](../../../docs/BACKLOG.md) for research and
  unapproved work. Reuse an existing plan when it covers the outcome. Reserve a
  new plan key or schedule an increment only after the applicable approval.

Status, next-work, and audit-only requests are read-only. Read the generated view
for the queue and the owning record for discrepancies. A proposal may have a
reserved checkpoint ID, such as MSI-44, while remaining outside the queue. When a
source claim needs validation, reuse the [source trace](../explore-codebase/SKILL.md#source-trace)
and consult the [boundary assessment](../review-architecture/SKILL.md#boundary-assessment)
for unresolved design questions.

## Canonical owners

- The [plan standard](../../../docs/governance/001-implementation-plan-standard.md)
  defines identity, mandatory content, contract declarations and coverage.
- The [plan catalog](../../../docs/plans/README.md) owns key allocation and points
  to the plan. The owning `increments.md` owns scheduled records. Keep behavior,
  acceptance criteria and evidence in the owning plan.
- [Roadmap](../../../docs/ROADMAP.md) groups priorities. The generated
  [increment registry](../../../docs/plans/registry.md) shows scheduling records,
  progress and dependencies.
- [Automation rules](../../../docs/governance/automation-rules.md) and
  [cross-phase rules](../../../docs/governance/cross-phase-rules.md) govern
  authority, readiness and completion.
- [ReleaseNotes.md](../../../ReleaseNotes.md) summarizes delivered changes and
  operator actions. Record verification runs and planning decisions with the plan.
- Use the [documentation overview](../../../docs/README.md) for canonical
  references and the [ADR registry](../../../docs/adr/README.md) for accepted
  architecture, amendments and supersession.

## Workflow

1. Identify the requested update and its canonical owner. Inspect the minimum
   relevant plan/registry/source/evidence; preserve historical records and unrelated
   worktree changes. Apply the [graph workflow](../../references/graph-workflow.md).
2. For source or contract changes, reconcile graph impact against Platform,
   Analyzer, Ingestor, Query Service, Console, shared contracts/libraries,
   persistence, configuration, tests and operations. Record concrete impacts or
   no-impact reasons; bounded graph results cannot prove cross-language isolation.
3. Keep the plan's required sections and explicit contract decisions. Follow
   producers, consumers, migrations, READY-last, exact lineage and storage
   ownership where applicable. Do not edit generated contracts.
4. For documentation-only factual corrections, use current source, approved
   decisions and existing recorded checks. Keep the original evidence dates and
   scope, and run checks relevant to the documentation change. For increment
   verification or completion, require the full applicable gate, feature/source/test
   matrix and attributable coverage. Use declared Nx targets where available and
   follow AGENTS.md and explicit user limits. For owner-run results, consume the
   [recorded conclusion](../finalize-increment/references/owner-run-verification.md)
   as owner-supplied evidence. Report failed, incomplete and not-run checks as
   recorded.
5. After a plan is approved or changed, update its owning increment records and
   verification evidence. Reconcile direct dependent readiness in each owning
   plan. Run `nx run omni:roadmap` to regenerate the registry after metadata
   edits. Update roadmap priorities, backlog and release notes when the approved
   change affects them. Review navigation, architecture, flows, Kafka, data lake,
   database, deployment, ownership, service guides and repository guidance. Record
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
   affected documents, including the registry check when metadata changes.
   Resolve blocking link, dependency, scope, and evidence
   findings, and repeat affected checks after a fix. Return the audit and final
   impact results to the caller without restarting acceptance or attestation. A missing, inconclusive, or
   failed audit blocks documentation synchronization and increment completion.

## Status and authority

Use the status from the owning increment record. Do not promote an increment merely because source,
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
