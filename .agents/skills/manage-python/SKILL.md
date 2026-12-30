---
name: manage-python
description: Add or upgrade a Python dependency for one named Nx project, or diagnose and fix Ruff lint and formatting failures across selected Omni Python projects.
---

# Manage Python

Select only the procedure requested. Inspect the owning project's declared Nx targets first.

- [Dependency changes](references/dependencies.md) require a package and a single project. Follow its add and environment synchronization targets, then verify the manifest and lockfile.
- [Ruff diagnostics and fixes](references/ruff.md) may cover several Python projects. Respect the selected scope and use declared lint and lint-fix targets. A lint request does not authorize dependency changes.

For unfamiliar Python behavior reuse the [source trace](../explore-codebase/SKILL.md#source-trace). For a nontrivial manual rewrite use the [refactor checklist](../refactor-safely/SKILL.md#workflow) only within the approved scope. When both procedures are requested, isolate the dependency diff before lint fixes. Apply [change detection](../../references/graph-workflow.md) to the final combined edits.
Report each project's changed files and [verification evidence](../../references/evidence-policy.md).
