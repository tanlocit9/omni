# 009: Point-in-time Market Structure and Entry Research

## Status

Proposed — 2026-12-11. Owner review required. Not an accepted decision,
scheduled increment or runtime authorization. See [Plan 031](../plans/031-market-waves-and-technical-setups.md).

## Context

Directional indicators do not establish tradable entry levels. Swing confirmation,
price zones and first-touch outcomes require explicit time semantics to avoid
look-ahead and optimistic execution.

## Decision

Propose Analyzer-owned pure deterministic research on point-in-time EOD.
Separate reusable features, directional signals, issued setups, outcome labels
and simulated execution. Record pattern and confirmation dates separately;
consume only confirmed facts at cutoff. Freeze barriers, rule and input versions
at issuance. Future observations cannot rewrite issued facts; corrections create
versioned evidence. Missing, pending and ambiguous outcomes remain explicit.
Start offline with disposable artifacts and empirical baselines. Market Wave
is optional context. No new service, dependency, persistent dataset or public
contract is approved.

Later publication must preserve [ADR-004](004-analyzer-no-platform-db.md),
[ADR-006](006-sector-wave-precompute-model.md) and
[ADR-008](008-postgres-output-readiness.md): Platform owns admission and proof,
Analyzer validates Parquet before eligible READY, exact lineage and prior
accepted versions are preserved. Query Service and Console consume approved
results. No direct worker DB or retired JSON fallback.

Research visualization may start offline alongside algorithm development,
using disposable fixtures and point-in-time replay. Production Console and
Query contracts remain separately gated. Define a channel-neutral structured
report with version, event identity, exact lineage, units and explicit missing
evidence; render previews independently of delivery. Analyzer owns research
facts, not Telegram formatting or API calls. Telegram delivery is deferred
and requires an approved adapter, authorization, deduplication and retry policy.
No new notification service or transport contract is approved.

## Alternatives

Extending directional Signal enum conflates direction and entry suitability.
New Rust service and ML-first approach are deferred until measured need.
Wave-first ordering remains optional research. Existing fixed-horizon signal
evaluation is unchanged.

## Consequences

Confirmation introduces delay; deterministic replay and prefix invariance are
mandatory. Daily bars cannot establish intrabar ordering or fill certainty.
Storage, transport, scheduling and UI require separate approval and compatibility
review. No accepted ADR is superseded; no automated trading or profitability claim.
