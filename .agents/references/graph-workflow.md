# Graph discovery and impact

Follow [AGENTS.md](../../AGENTS.md). Use code-review-graph before unfamiliar implementation exploration or shared boundary changes. Start from a symbol, entrypoint or changed file. Inspect relevant callers, imports, flows and impacted tests. Broaden when a high-risk boundary is unclear.

Check freshness, truncation and unresolved links. Verify runtime wiring, reflection, schedules, generated contracts, HTTP, Kafka, storage and cross-language consumers using source, configuration and the [ownership guide](../../docs/development/001-where-to-change.md). When graph evidence is missing or stale, state the limitation and use targeted text and path searches.

After edits run change detection and inspect the scoped diff. Reconcile graph gaps against source. Keep static impact separate from [executed evidence](evidence-policy.md).
