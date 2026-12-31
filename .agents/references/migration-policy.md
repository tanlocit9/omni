# Direct migration

For authorized changes, migrate active callers, readers, tests, automation and documentation together. Remove superseded paths and formats directly. Backward compatibility alone does not justify a stop, alias, shim, fallback or dual reader. Broken current consumers remain defects. For a behavior-preserving refactor keep the requested observable behavior.

Warn before execution only when data could be affected. Identify the records or persisted state, date range, consumers, possible loss, reinterpretation or recomputation, validation and recovery. Check queued messages, offsets, proofs, caches and stored UI settings where applicable. A file rename alone needs no migration warning.

Follow [migration governance](../../docs/governance/002-migration-plan-standard.md) and [repository authority](../../AGENTS.md) for retained operations. Approval of a design does not activate services or authorize changing retained data.
