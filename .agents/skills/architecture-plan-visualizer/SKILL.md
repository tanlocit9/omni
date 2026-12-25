---
name: architecture-plan-visualizer
description: Turn technical plans, ADRs, roadmaps, pull requests, and repository architecture into Mermaid diagrams that explain before/after changes, phased evolution, dependencies, data flows, sequence interactions and blast radius. Use when asked to visualize a technical plan, compare current and proposed architecture, understand implementation order, or review a repository with diagrams. Support supplied documents and read-only GitHub evidence; distinguish observed implementation from proposed or deferred work. Identify actionable architecture gaps, prioritize remediation, and propose technical debt records for explicitly accepted deferrals.
---
# Architecture Plan Visualizer

## Establish scope
- Default to Vietnamese explanation and English technical labels. Honor explicit language and scope.
- Use supplied plan text directly in plan-based mode. In repository-aware mode, use the GitHub connector when available, read repository instructions, pin base/head SHA, inspect relevant ADRs, roadmap, source, contracts and tests. For PRs inspect both revisions and the diff. Never mutate a repository under this skill alone.
- If evidence is unavailable, label the baseline unverified; do not reconstruct it from assumptions. Ask only for essential missing inputs.
- Separate observed source, documented intent, proposed changes, deferred work and unknowns. An accepted ADR is not proof of implementation; a passing test is not proof of deployment.

## Select views
- For a change plan, default to two diagrams: Before/After and implementation dependency. For a small request, use only the requested view.
- Before/After: use matching node labels and granularity in two subgraphs; preserve unchanged components and explicitly mark additions, replacements or removals. Do not draw an arrow between snapshots as if it were runtime data flow.
- Evolution: show phases in order with deliverables and review gates; distinguish sequence from mandatory dependency.
- Dependency: orient prerequisite to dependent, show parallel tracks and joins, use dashed edges only for optional dependencies. Keep deferred tasks outside the critical path. Never invent scheduling IDs or dependencies.
- Data flow: label edges with actual data or commands, show ownership and persistence boundaries. Distinguish synchronous calls from asynchronous events if relevant.
- Sequence: use sequenceDiagram for interactions, alt/opt for real branches, and note retry/transaction boundaries when evidenced.
- Impact map: identify affected services, contracts, stores, tests and operations; mark unknowns rather than asserting no impact without evidence.

## Mermaid conventions
- Return fenced mermaid source, not an image. Use flowchart TD for mobile-friendly overview, LR only for compact comparisons. Keep each diagram around 8–15 nodes when practical; split large graphs into overview and detail.
- Use unique ASCII IDs and quoted labels; avoid HTML, custom CSS, experimental syntax and external dependencies. Use short labels and explicit status words (Existing, Proposed, In progress, Deferred, Unknown); color is optional and never the only status signal.
- In dependency diagrams solid arrows mean required dependency, dashed arrows optional; in data flow diagrams label arrow semantics separately. Include a short legend when needed.
- Keep review gates explicit. Avoid mixing runtime architecture with implementation order in one diagram.
- Check syntax, unique IDs, direction, cycles in dependency DAGs, edge semantics, status consistency and agreement with the source. Use a Mermaid parser if available; otherwise disclose that rendering was not tested.

## Deliver
- Start with scope and baseline revision if applicable. Provide the diagram(s), a concise explanation of the main changes and critical path, and evidence links or file paths for repository-derived claims.
- Call out decisions made without guidance, unresolved dependencies, verification gaps and differences between plan and source. Do not claim code or documentation was updated unless confirmed by tools.
- When revising a diagram, preserve stable labels and IDs where practical; update affected views together.

## Findings and decision gates
- For substantive architecture or plan reviews, identify actionable gaps beyond the diagrams. Classify each as confirmed defect, documented deviation, potential risk, or improvement. Do not manufacture findings for a visualization-only request.
- Assign P0 critical, P1 high, P2 medium, P3 low with rationale. Give evidence at the pinned revision, expected versus observed behavior, impact, concrete remediation, dependencies, and acceptance checks. Distinguish verified facts from hypotheses and tests run from tests merely inspected.
- Recommend Fix now, Investigate, Accept and defer, or No action. Escalate critical safety, security, integrity and reliability blockers rather than silently deferring them. Show blocking findings on the dependency diagram where relevant.
- For an owner-accepted deferral, propose a technical debt record using the repository's existing convention. Inspect its registry and related entries first; reuse or extend existing records rather than duplicating them. Do not classify every future feature as debt.
- Draft the record with title, evidence and revision, current limitation, desired state, impact, priority, reason for deferral, mitigation, remediation trigger, dependencies, acceptance criteria, and owner/status if known. Leave unknown fields explicit; do not allocate an official ID without checking the registry.
- Acceptance of a finding or deferral is not permission to write. Ask for explicit approval to record it unless the owner already authorized that exact mutation. Follow repository instructions and update registry/index links together only after approval. Never silently change ADRs, schedule work, merge, or implement fixes.
- End substantive reviews with a decision table: finding ID, priority, recommended action, owner decision (pending unless explicit), and candidate debt reference. Report any write or validation blockers.
