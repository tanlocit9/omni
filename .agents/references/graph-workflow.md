# Graph discovery and impact

Follow [AGENTS.md](../../AGENTS.md). The primary workflow owns one investigation.
Use code-review-graph for structural evidence. Use the [source trace](../skills/explore-codebase/SKILL.md#source-trace)
to establish which paths actually run. Apply the requested domain judgment once.

## Select the operation

| Question | Use | Confirm separately |
| --- | --- | --- |
| Where is unfamiliar code? | Search by symbol or file, then query callers, imports or flows only as needed | Resolve ambiguous names by qualified path. Check runtime wiring and configuration. |
| Who depends on a proposed change? | Run impact on the precise source set before changing shared boundaries | Follow producers, consumers, storage and external contracts beyond the indexed result. |
| What changed? | Detect changes for the actual comparison or final working diff | Check base, changed paths, untracked work and unrelated edits against Git. |
| Which tests might cover a path? | Query test relationships for gaps | Inspect assertions and executed results under the [evidence policy](evidence-policy.md). |
| What is scheduled or READY? | Read the generated registry and owning increment record for scheduling, or the applicable execution and proof evidence for READY | Code edges cannot establish roadmap ordering, a live DAG, dataset readiness or test success. |

## Reuse existing evidence

Check repository root, revision, comparison base, local edits and graph freshness.
Reuse a result only for the same operation and covered scope on matching source.
A nearby change to a caller, contract, config or generated input can invalidate an
otherwise unchanged file. Keep unaffected evidence and refresh only the missing
or invalidated part. Never reuse a pre-edit scan as final change detection.

Prefer an available graph interface. Use the local CLI when MCP is unavailable.
Do not run both for the same evidence. Check the installed tool's help for
supported commands. If a graph is stale, mismatched to a remote PR, unavailable,
truncated or missing nodes, say which claims are affected and inspect the relevant
source, configuration and documentation directly. Record unresolved gaps.
For Markdown skill references use path searches and link checks even when
change detection reports zero affected symbols.

After edits the primary workflow runs change detection on the final diff and
checks its scope. A later edit requires a new result for the changed scope.
Share the result with review, verification and documentation steps covering
that same diff. Preserve required acceptance, audit and owner gates.
