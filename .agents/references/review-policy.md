# Review policy

Use one primary workflow based on the requested result. Open specialist references only for relevant checks. Reuse evidence already gathered.

- Locate an owner or path with `explore-codebase`. Diagnose an observed failure with `debug-issue`.
- Use `review-changes` for a bounded diff, `review-architecture` for service design, ADRs or diagrams, and `review-frontend` for Console behavior and UI contract checks. Route a requested interactive artifact to `design-ui-mockup`.
- Use `manage-plans` for plan status, selection and document audits. `finalize-increment` owns acceptance evidence. `agent-runner` provides estimates and requested execution only.

Follow [repository authority](../../AGENTS.md). A review is read-only unless the owner requests changes. Pin the requested revision, defaulting to Omni main for repository-wide reviews. For a PR inspect base, head and the relevant diff. For supplied material alone, label the evidence boundary. Apply the [graph workflow](graph-workflow.md), [evidence policy](evidence-policy.md) and [migration policy](migration-policy.md) where relevant.

Report in Vietnamese by default with English technical labels. Give the scope, revision, verdict and actionable findings in priority order. For each include the trigger, expected and observed behavior, impact, evidence location, smallest remedy and verification. Use P0 for critical integrity or security failures, P1 for high-impact or blocked workflows, P2 for moderate issues, P3 for polish. Do not invent findings. State remaining uncertainty.
