---
name: review-frontend
description: Audit and improve Omni Console in tanlocit9/omni, especially React frontend architecture, UI/UX, design systems, pipeline and dependency graph visualization, observability, financial data tables and charts, accessibility, performance, and frontend PR reviews. Use for console redesign, screenshot or live UI reviews, and implementation plans for Codex. Default to main, Vietnamese, and read-only operation.
---

# Review Frontend

## Scope and evidence

- Resolve repository, branch/PR and commit. Default to tanlocit9/omni main. Follow [AGENTS.md](../../../AGENTS.md), including graph discovery and ownership rules. Inspect relevant ADRs, docs, apps/omni-console, Nx configuration, package manifests, routes, components, API clients, contracts and tests. Verify actual paths and libraries rather than assuming historical architecture.
- Use the requested checkout or GitHub revision for source evidence. Preserve unrelated local changes. Inspect supplied screenshots and accessible live UI using available browser tools, without submitting mutations or exposing secrets. Record route, viewport, build/commit if known, and observed states. If runtime access is unavailable, label findings static-only. Never claim visual or performance tests ran.
- Keep read-only unless user explicitly authorizes a specific write. Do not change frameworks, dependencies, backend contracts, create issues or PRs without approval. Trace cross-service concerns using [review-architecture](../review-architecture/SKILL.md). Respect ADR boundaries.

## Review checklist

- Information architecture: navigation, task-oriented hierarchy, discoverability, consistent terminology, progressive disclosure, keyboard workflows.
- Visual system: typography, spacing, semantic colors, contrast, reusable tokens/components, dense but readable tables, responsive layouts. Prefer existing design system; use Linear, Dagster, Grafana or TradingView as optional references.
- Pipeline UX: distinguish static DAG from execution instances. Show dependencies, status, retries, failures, timestamps and provenance only when supported by contracts. Distinguish queued/running/blocked/failed/succeeded/unknown and stale data. Make graph navigation and drill-down usable with keyboard and non-color cues.
- Observability: health, freshness, logs, errors, correlation identifiers, retry history, actionable diagnostics. Avoid exposing sensitive payloads. Never fabricate metrics or infer backend success from UI alone.
- Financial UX: distinguish adjusted/raw prices, units, exchange timezone, trading dates, missing values and data freshness. Check chart axes, legends, filtering, sorting, pagination and large-data behavior. Avoid misleading zero values and look-ahead bias.
- React engineering: component boundaries, state ownership, URL state, query keys, cache invalidation, cancellation, race conditions, loading/empty/error/partial states, API typing, error boundaries, rendering and bundle costs. Measure before claiming improvements. Prefer existing dependencies.
- Accessibility: semantic HTML, labels, focus order, visible focus, keyboard interaction, reduced motion, contrast and accessible chart/table alternatives. Check desktop and narrow viewport where feasible.

## Deliverables

1. State scope, commit, evidence sources and limitations. Distinguish observed, inferred and proposed findings.
2. Prioritize findings P0 correctness/security, P1 blocked workflows or major usability, P2 consistency/performance, P3 polish. Give path/line or screenshot reference, impact, proposed fix and acceptance criteria. Avoid invented file paths.
3. Propose target information architecture and component/layout changes; include before/after descriptions or wireframes when requested. Preserve existing functionality and explicitly identify API gaps.
4. For implementation planning, provide ordered small changes, verified target files, constraints, dependencies, test cases, expected outcomes, rollback and non-goals. Keep dependency and contract changes within the authorized scope. Recommend relevant existing Nx commands after verifying project configuration.
5. On implementation review, compare diff to approved plan; verify regression risks, actual test results, screenshots and ADR compatibility. Mark unexecuted checks as pending. Do not claim a PR is merged or tests pass without evidence.

## Plan and migration checks

- Resolve the plan key and increment at the inspected revision using [manage-implementation-plans](../manage-implementation-plans/SKILL.md). Keep proposal, scheduled work, source evidence and verified rollout distinct. Do not assign a new ID or change status during review.
- For an approved direct migration, check that all active callers, tests and documentation move together. Do not require aliases, fallback readers or backward compatibility. Report broken active consumers as defects.
- Raise a migration warning only if data could be affected. Identify the affected records, scope, possible loss or reinterpretation, validation and recovery before execution. Follow repository rules for retained operations.

For example, renaming a component needs no migration warning. Changing persisted filter keys or interpreting stored returns in different units requires an impact check.

## Related workflows

Use [ui-contract](../ui-contract/SKILL.md) for focused token and component checks, [ui-mockup-designer](../ui-mockup-designer/SKILL.md) for requested prototypes and [review-changes](../review-changes/SKILL.md) for bounded regressions.

## Example requests

- Audit Omni Console on main and prioritize UI/UX improvements.
- Review the pipeline graph and execution detail UX from these screenshots.
- Create a Codex implementation plan for the console redesign without changing backend contracts.
- Review the frontend PR against the approved design and accessibility criteria.
