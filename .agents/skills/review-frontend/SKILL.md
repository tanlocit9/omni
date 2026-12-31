---
name: review-frontend
description: Audit Console React state, user flows, accessibility, financial displays and frontend PRs. Review or bootstrap UI contracts and scan Tailwind or component deviations. Use design-ui-mockup for interactive prototypes.
---

# Review Frontend

Apply the [shared review policy](../../references/review-policy.md) once for scope, evidence, priority and migration decisions.

For UI contract checks, setup or requested fixes start with the [scanner guide](references/ui-contract.md). For a broader UX review, inspect the relevant checklist below.

## Scope and evidence

- Inspect relevant ADRs, docs, apps/omni-console, Nx configuration, package manifests, routes, components, API clients, contracts and tests. Verify actual paths and libraries rather than assuming historical architecture.
- Use the requested checkout or GitHub revision for source evidence. Preserve unrelated local changes. Inspect supplied screenshots and accessible live UI using available browser tools, without submitting mutations or exposing secrets. Record route, viewport, build/commit if known, and observed states. If runtime access is unavailable, label findings static-only. Never claim visual or performance tests ran.
- Keep read-only unless user explicitly authorizes a specific write. Do not change frameworks, dependencies, backend contracts, create issues or PRs without approval. For a missing route or client path use the [source trace](../explore-codebase/SKILL.md#source-trace). For unresolved service ownership or contract questions reuse only the [boundary assessment](../review-architecture/SKILL.md#boundary-assessment) with that trace. Keep screenshot-only claims within visible evidence.

## Review checklist

- Information architecture: navigation, task-oriented hierarchy, discoverability, consistent terminology, progressive disclosure, keyboard workflows.
- Visual system: typography, spacing, semantic colors, contrast, reusable tokens/components, dense but readable tables, responsive layouts. Prefer existing design system; use Linear, Dagster, Grafana or TradingView as optional references.
- Pipeline UX: distinguish static DAG from execution instances. Show dependencies, status, retries, failures, timestamps and provenance only when supported by contracts. Distinguish queued/running/blocked/failed/succeeded/unknown and stale data. Make graph navigation and drill-down usable with keyboard and non-color cues.
- Observability: health, freshness, logs, errors, correlation identifiers, retry history, actionable diagnostics. Avoid exposing sensitive payloads. Never fabricate metrics or infer backend success from UI alone.
- Financial UX: distinguish adjusted/raw prices, units, exchange timezone, trading dates, missing values and data freshness. Check chart axes, legends, filtering, sorting, pagination and large-data behavior. Avoid misleading zero values and look-ahead bias.
- React engineering: component boundaries, state ownership, URL state, query keys, cache invalidation, cancellation, race conditions, loading/empty/error/partial states, API typing, error boundaries, rendering and bundle costs. Measure before claiming improvements. Prefer existing dependencies.
- Accessibility: semantic HTML, labels, focus order, visible focus, keyboard interaction, reduced motion, contrast and accessible chart/table alternatives. Check desktop and narrow viewport where feasible.

## Deliverables

1. Propose target information architecture and component/layout changes; include before/after descriptions or wireframes when requested. Preserve existing functionality and explicitly identify API gaps.
2. For implementation planning, provide ordered small changes, verified target files, constraints, dependencies, test cases, expected outcomes, rollback and non-goals. Keep dependency and contract changes within the authorized scope. Recommend relevant existing Nx commands after verifying project configuration.
3. On implementation review, compare diff to approved plan; verify regression risks, actual test results, screenshots and ADR compatibility. Mark unexecuted checks as pending. Do not claim a PR is merged or tests pass without evidence.

## Related workflows

Reuse [diff checks](../review-changes/SKILL.md#diff-checks) for frontend PRs. For a requested prototype, pass the established route, states and design constraints to the mockup workflow. Do not generate a prototype as part of an audit.

## Example requests

- Audit Omni Console on main and prioritize UI/UX improvements.
- Review the pipeline graph and execution detail UX from these screenshots.
- Create a Codex implementation plan for the console redesign without changing backend contracts.
- Review the frontend PR against the approved design and accessibility criteria.
