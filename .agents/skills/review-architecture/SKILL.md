---
name: review-architecture
description: Assess cross-service design, ADR compliance, PR necessity and data ownership in Omni. Create Mermaid diagrams for architecture, plans and dependencies. Use review-changes for isolated diff defects.
---

# Review Architecture

Apply the [shared review policy](../../references/review-policy.md) once for scope, evidence, priority and migration decisions.

For a diagram request, use the [visualization guide](references/visualization.md). For a design review, inspect the requested revision and relevant ADRs, tests and contracts. For PRs assess overlap, necessity and merge or rebase risk using available checks and conflict evidence. Never rebase during review.

## Boundary assessment

1. Reuse a current path when available. For unclear ownership, wiring or data flow, use only the [source trace](../explore-codebase/SKILL.md#source-trace) for the missing segment. For a PR, reuse [diff checks](../review-changes/SKILL.md#diff-checks) for concrete regression evidence. Skip discovery for supplied-text diagrams.
2. Compare documented intent with implementation. Treat historical architecture as a search guide. Check Platform/core (Java/Spring, scheduling, DAG admission, execution/outbox, proof readiness), Python ingestor/analyzer, query-service (DuckDB and durable queue), Kafka, MinIO/Parquet, PostgreSQL, proof API, omni-console and shared contracts. Verify actual names and responsibilities at the inspected revision.
3. Use that trace to assess commands, completion/projection events, proof publication, retries, deduplication, idempotency, failure windows, transaction boundaries, data ownership, concurrent writes, scaling and recovery. Check persistent storage requirements and validate schemas against current producers and consumers. Compare code, tests, deployment config and docs. Separate confirmed defects, documented deviations, risks and unknowns. Avoid proposing complexity without a demonstrated need.

Return the design verdict, ADR evidence and residual risks. For a Console contract
question return just the affected boundary and its consequences to the frontend review.

## Example requests

- Assess the MSI-44 correction path against READY and lineage requirements.
- Review whether a scheduler PR duplicates work already present on its base branch.
