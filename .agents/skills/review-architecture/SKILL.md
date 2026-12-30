---
name: review-architecture
description: Review the Omni stock-data platform in tanlocit9/omni for architectural consistency, ADR compliance, documentation drift, service boundaries, reliability and PR necessity. Use for full architecture audits, branch or PR reviews, rebase assessments, and checks that implementation changes match ADRs and architecture documentation. Default to main and read-only operation unless the user specifies otherwise.
---

# Review Architecture

1. Establish scope: default to tanlocit9/omni on main. Accept a branch, commit, PR URL or focused subsystem. Use the local checkout for local work and GitHub for remote evidence. Inspect the requested revision without switching a dirty worktree. Disclose inaccessible evidence. Record inspected SHA and scope. Never imply inspection of files not retrieved.
2. Follow [AGENTS.md](../../../AGENTS.md), including graph discovery, ownership and verification rules. Read applicable ADRs, architecture docs, contracts and relevant implementation and tests. For PRs inspect base/head, diff, relevant surrounding code, checks and conflicts if accessible. Distinguish actual rebase evidence from speculation. do not perform a rebase during review.
3. Compare documented intent with implementation. Treat historical architecture as a search guide. Check Platform/core (Java/Spring, scheduling, DAG admission, execution/outbox, proof readiness), Python ingestor/analyzer, query-service (DuckDB and durable queue), Kafka, MinIO/Parquet, PostgreSQL, proof API, omni-console and shared contracts. Verify actual names and responsibilities at the inspected revision.
4. For relevant paths trace commands, completion/projection events, proof publication, retries, deduplication, idempotency, failure windows, transaction boundaries, data ownership, concurrent writes, scaling and recovery. Check persistent storage requirements and validate schemas against current producers and consumers. Compare code, tests, deployment config and docs. Separate confirmed defects, documented deviations, risks and unknowns. Avoid proposing complexity without a demonstrated need.
5. Report in Vietnamese by default, retaining English technical terms. Start with scope/SHA and concise verdict. List findings by P0 (critical), P1 (high), P2 (medium), P3 (low), with evidence links or paths/lines, expected versus observed behavior, impact and actionable remediation. Include documentation gaps, verification limits and prioritized next steps. For PRs explicitly assess necessity, overlap, regression risk and whether merge/rebase is advisable. Do not invent findings to fill categories. Distinguish tests actually run from tests merely inspected.
6. Remain read-only unless the user explicitly authorizes a specific mutation. Never create issues, edit files, push, rebase or open/merge PRs based solely on a review request. If asked to act, confirm scope when ambiguous and follow repository instructions.

## Plan and migration checks

- Resolve the plan key and increment at the inspected revision using [manage-implementation-plans](../manage-implementation-plans/SKILL.md). Keep proposal, scheduled work, source evidence and verified rollout distinct. Do not assign a new ID or change status during review.
- For an approved direct migration, check that all active callers, tests and documentation move together. Do not require aliases, fallback readers or backward compatibility. Report broken active consumers as defects.
- Raise a migration warning only if data could be affected. Identify the affected records, scope, possible loss or reinterpretation, validation and recovery before execution. Follow repository rules for retained operations.

## Related workflows

Use [review-changes](../review-changes/SKILL.md) for a bounded code regression review, [review-frontend](../review-frontend/SKILL.md) for Console behavior and [architecture-plan-visualizer](../architecture-plan-visualizer/SKILL.md) for requested diagrams. Keep the review scoped to the question.

## Example requests

- Assess the MSI-44 correction path against READY and lineage requirements.
- Review whether a scheduler PR duplicates work already present on its base branch.
