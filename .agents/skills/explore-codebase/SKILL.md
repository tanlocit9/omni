---
name: explore-codebase
description: Locate ownership, entrypoints and execution paths in Omni. Use for navigation. Route design verdicts to review-architecture and failures to debug-issue.
---

# Explore Codebase

This workflow is read-only. Follow [AGENTS.md](../../../AGENTS.md) and begin with
the [ownership guide](../../../docs/development/001-where-to-change.md) and
[documentation index](../../../docs/README.md) for the requested area.

## Source trace

This section can be used inside another skill. Take one unresolved question and
any existing evidence. Return immediately if the path is already established.

1. Use the [graph workflow](../../references/graph-workflow.md) for missing structural evidence. Resolve overloaded names and identify the owning entrypoint.
2. Follow the entrypoint through the owning service and directly relevant flows.
   Inspect actual source/configuration to establish behavior; distinguish active
   runtime callers from unused scaffolding and planned capabilities.
3. Reconcile cross-service boundaries against canonical architecture, flow, Kafka,
   data-lake, database and service documentation when relevant. Identify producers,
   consumers, persistence and ownership rather than inferring them from graph hops.

Return the revision and scope, owner, entrypoint → caller/consumer path,
source locations, graph limitations and unknowns. For example, trace a Kafka
boundary with the producer, topic configuration, schema and consumer on both
sides even if the graph stops at publication. Distinguish runtime flags from
deployed state. Return to the caller without a design verdict or second report.

Standalone navigation stays read-only. Do not run builds, tests, lint or format
as part of this step. A calling workflow retains its own authorized scope.
