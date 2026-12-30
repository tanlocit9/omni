---
name: refactor-safely
description: Plan or perform an explicitly requested behavior-preserving Omni refactor with caller, contract and impact review. Use for structural changes or renames; do not infer permission to remove code from graph suggestions alone.
---

# Refactor Safely

Follow [AGENTS.md](../../../AGENTS.md), preserve unrelated worktree changes and
keep the refactor within the requested scope. A behavior, architecture, security
or data-model change requires its applicable owner decision rather than being
silently included as refactoring.

## Workflow

1. Trace the affected callers using the [graph workflow](../../references/graph-workflow.md).
2. State which observable behavior must remain. Apply the [direct migration policy](../../references/migration-policy.md) for authorized changes. Check dynamic users before deleting apparently unused code.
3. For a rename or structural edit, inspect the proposed locations before applying
   changes. Use a graph refactor preview when supported; re-read affected files and
   preserve edits outside the agent's ownership. Do not apply an expired preview
   or guess at dynamically referenced callers.
4. Update affected tests, documentation and guidance with the refactor. Run graph
   change detection and inspect the bounded owned diff for unintended contract or
   runtime changes. Graph analysis is not behavioral verification.
5. Run declared Nx regression/coverage/build/format targets only within the user's
   approved scope. When execution is not authorized, record checks as not run and
   leave behavioral verification unresolved; never infer success from compilation
   expectations or test-file presence.

Report the structural change, preserved behavior, impact and actual checks or
limitations. Do not commit, push, merge or deploy unless explicitly requested.
