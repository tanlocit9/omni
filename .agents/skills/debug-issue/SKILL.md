---
name: debug-issue
description: Diagnose a concrete Omni defect or failure using graph-assisted caller tracing, source evidence and a bounded reproduction. Use for debugging an observed issue; general code navigation belongs to explore-codebase.
---

# Debug Issue

Follow [AGENTS.md](../../../AGENTS.md) for scope, worktree ownership, Nx commands
and verification permissions. This skill does not authorize running checks or
changing product, architecture, contracts or production data.

## Workflow

1. Establish the observed behavior, expected result and affected boundary from the
   supplied evidence.
2. Reuse the [source trace](../explore-codebase/SKILL.md#source-trace) for the failing path. Investigate only unresolved boundaries before reproduction.
3. Form a concrete hypothesis and distinguish it from a reproduced cause. Use a
   bounded reproduction only within the user's authorized verification scope;
   follow project Nx targets and avoid destructive data or provider actions.
4. When a fix is requested, preserve unrelated changes and existing safety
   contracts. Analyze impact before shared-boundary edits, then run graph change
   detection. Execute relevant regression checks only when authorized; otherwise
   report them as not run. Do not treat a static graph result as a passing test.

Report the cause and evidence, changes if any, verification outcome and remaining
uncertainty. Do not assume a recent change caused the issue without evidence.
