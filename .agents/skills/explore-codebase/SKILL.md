---
name: explore-codebase
description: Locate ownership, entrypoints and execution paths in Omni. Use for navigation. Route design verdicts to review-architecture and failures to debug-issue.
---

# Explore Codebase

This workflow is read-only. Follow [AGENTS.md](../../../AGENTS.md) and begin with
the [ownership guide](../../../docs/development/001-where-to-change.md) and
[documentation index](../../../docs/README.md) for the requested area.

## Workflow

1. Start with the [graph workflow](../../references/graph-workflow.md).
2. Follow the entrypoint through the owning service and directly relevant flows.
   Inspect actual source/configuration to establish behavior; distinguish active
   runtime callers from unused scaffolding and planned capabilities.
3. Reconcile cross-service boundaries against canonical architecture, flow, Kafka,
   data-lake, database and service documentation when relevant. Identify producers,
   consumers, persistence and ownership rather than inferring them from graph hops.

Return the responsible files/symbols with locations, the relevant execution path
and any uncertainty. Do not edit files or run build/test/lint/format as part of
navigation. Use debug-issue for an observed failure and refactor-safely for an
authorized behavior-preserving change.
