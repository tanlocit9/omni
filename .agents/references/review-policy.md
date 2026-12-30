# Review policy

Use one primary workflow based on the requested result. Open specialist references only for relevant checks. Reuse evidence already gathered.

- Locate an owner or path with `explore-codebase`. Diagnose an observed failure with `debug-issue`.
- Use `review-changes` for a bounded diff, `review-architecture` for service design, ADRs or diagrams, and `review-frontend` for Console behavior and UI contract checks. Route a requested interactive artifact to `design-ui-mockup`.
- Use `manage-plans` for plan status, selection and document audits. `finalize-increment` owns acceptance evidence. `agent-runner` provides estimates and requested execution only.

## Reuse without restarting

Choose the workflow that owns the requested deliverable. Reuse the named section
or existing result only. A reference does not launch another agent, grant write
permission, authorize a gateway call or start a second review. If a step points
back to an active workflow, return the evidence to that workflow. Report each
finding once, even when it affects multiple layers.

Keep the handoff in the current task. Include revision and local diff, question,
covered paths and symbols, relevant graph operation and limits, source evidence,
executed checks and open questions. Omit unrelated fields. Do not persist another
registry. Consult the [graph workflow](graph-workflow.md) before reusing results.

- For a known source path, proceed directly to the requested analysis using current evidence. For an unknown path, obtain the [source trace](../skills/explore-codebase/SKILL.md#source-trace) once.
- For a diagram based solely on supplied text, a screenshot-only assessment or a plan status lookup, stay within that evidence unless implementation inspection is needed.
- Use the [diff checks](../skills/review-changes/SKILL.md#diff-checks) only for a concrete comparison. A separate acceptance or delivery request is required to move beyond review.

## Reporting

Follow [repository authority](../../AGENTS.md). A review is read-only unless the owner requests changes. Pin the requested revision, defaulting to Omni main for repository-wide reviews. For a PR inspect base, head and the relevant diff. For supplied material alone, label the evidence boundary. Apply the [graph workflow](graph-workflow.md), [evidence policy](evidence-policy.md) and [migration policy](migration-policy.md) where relevant.

Report in Vietnamese by default with English technical labels. Give the scope, revision, verdict and actionable findings in priority order. For each include the trigger, expected and observed behavior, impact, evidence location, smallest remedy and verification. Use P0 for critical integrity or security failures, P1 for high-impact or blocked workflows, P2 for moderate issues, P3 for polish. Do not invent findings. State remaining uncertainty.
