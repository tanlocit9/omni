# Omni roadmap review · 2026-12-30

Working papers for a local source review. No scheduling, completion, runtime or migration decision changes here.

1. [Frozen roadmap](baseline.md) — what main recorded at d0c7e4c.
2. [Discussion delta](delta.md) — what to check, extend or merge.
3. [Simplification proposal](simplification.md) — sample landing page, plan boundaries and shorter release notes.
4. [Plan keys](plan-keys.md) — allocation, IDs and naming examples.
5. [Plan 031 pilot](MSI-pilot.md) — follow MSI-44 through the proposed layout.

## Direct migration rule

Apply throughout this review, the pilot, subsequent plans and their agent instructions. Carry this rule into the plan template and repository guidance during conversion.

- **No backward compatibility required.** Migrate directly. Update all active callers, links, tests, templates and automation in the same change. Remove old paths, aliases, shims, dual readers and fallback formats. Do not request a compatibility review or issue warnings for changes with no data impact.
- **Warn only for data impact.** Before a change that affects or could affect data, describe the dataset or persisted state, affected range and consumers, possible loss, reinterpretation or recomputation, validation and recovery. If uncertain about data effects, state what must be checked. Examples include persisted schema, Parquet identity, Kafka offsets and retained proof versions.
- A data warning does not require maintaining the old implementation. Follow the migration process for retained changes. This documentation PR does not authorize modifying retained data or deploying services.

## Local agent instructions

Work on `docs/omni-roadmap-reconciliation`. Preserve unrelated work. In a clean clone fetch origin and track the remote branch if needed. If already checked out, inspect divergence before updating. Do not reset or overwrite a local branch.

```sh
git fetch origin
git status --short --branch
git switch --track origin/docs/omni-roadmap-reconciliation
git rev-parse HEAD origin/main
git diff --stat origin/main...HEAD
git diff --stat d0c7e4c875991ddcee1ecff4d580927476bc866a..origin/main
```

1. Read [AGENTS.md](../../../AGENTS.md), [ownership](../../development/001-where-to-change.md), the plan standard and applicable repository skills. Record the baseline, current main and reviewed checkout SHAs separately. If main moved, inspect its source in a clean worktree or via git show. Keep this snapshot immutable.
2. Use code-review-graph before unfamiliar implementation exploration. Check source, configuration defaults, overrides, migrations, tests and CI for each delta. Verify incomplete graph results directly. Start with listings, corrections, cache, ACB and PR 49. Distinguish source on main, PR-only code, enabled defaults and verified runtime.
3. Add `source-review.md` here using the table below. Include newly discovered gaps. For every proposed addition search numbered plans, technical debt, migrations and the registry. Mark duplicates, conflicts, partial implementations and deferrals explicitly.
4. Draft concrete plan additions in this branch. Prefer extending an existing scope. For genuinely new work write an unnumbered proposal here with goal, non-goals, owner, dependencies, contract/data impact, failure cases, acceptance and verification. Follow the repository standard for approved changes and synchronize affected records together. Keep owner decisions visible. Do not promote suggestions or mark completion from code presence.
5. Use Plan 031 as the first pilot. Apply the key convention, prepare the split and condensed release entry, reconcile MSI IDs against source and update active references directly. Record the pilot result before extending to other plans. Keep this handoff documentation-only. No runtime activation, retained operations, deployment or merge.
6. Run graph change detection, document audit, link and formatting checks and applicable focused Nx targets. Record checks per repository guidance. Report unavailable checks, evidence gaps and owner decisions. Review the final diff and return a ranked recommendation with links to changed files.

| Topic | Main SHA and path/symbol | Config/default | Test and result | Gap or overlap | Proposed plan edit | Gate |
| --- | --- | --- | --- | --- | --- | --- |
| Example: listing transfer | Fill in resolver and caller | Verify source | Before/day-of/after | Unknown until checked | Review 030 | I11 before I12 |

## Scope of this draft

Only reference Markdown is added. No service, UI, library, contract, persistence, deployment, configuration or test behavior changes. Existing registry, roadmap, agent guidance and release history stay intact because this is a review packet. Graph detection and repository-wide documentation verification remain pending locally.
