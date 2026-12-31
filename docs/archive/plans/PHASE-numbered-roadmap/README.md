# Consolidated Numbered Implementation Phases

> Historical plan. The [current plan catalog](../../../plans/README.md) owns active navigation and allocation.

This file is a compatibility index. The canonical autonomous-delivery roadmap starts at [`docs/ROADMAP.md`](../../../ROADMAP.md), the inherited platform is recorded in the [`pre-roadmap capability baseline`](../../../references/pre-roadmap-capability-baseline.md), and the dependency-ordered increment registry is [`docs/plans/registry.md`](../../../plans/registry.md).

> Current status comes only from the canonical increment registry. Historical reconciliation and delivery evidence are retained in the root [`ReleaseNotes.md`](../../../../ReleaseNotes.md). P1-I4 uses the approved coordinated hard cutover without a generic execution/status compatibility window.

## Capability Group Index

- **Inherited baseline:** [Capabilities present before Phase 0](../../../references/pre-roadmap-capability-baseline.md)
- **Group A — Control-plane safety:** [Phase 0 — Immediate correctness hotfixes](../../../plans/CORE-backend-stabilization/README.md), [Phase 1 — Backend/Core stabilization](../../../plans/CORE-backend-stabilization/README.md)
- **Group B — Deterministic contracts and data:** [Phase 2 — Cross-service Proto3 contracts](../../../plans/PROTO-cross-service-contracts/README.md), [Phase 3 — Dataset manifests and version lineage](../../../plans/DATA-dataset-readiness/README.md), [Phase 4 — Job dependency guard](../../../plans/GUARD-job-dependencies/README.md)
- **Group C — Portable operations and product:** [Phase 5 — Portable containers and centralized object storage](../../../plans/DEP-portable-deployment/README.md), [Phase 6 — Omni Console](../../../plans/QUERY-console-and-query/README.md), [Phase 7 — Omni Console job operations](../../../plans/QUERY-console-and-query/README.md), [Phase 8 — Multi-channel notification routing](../../../plans/NOTIF-notifications/README.md)
- **Group D — Higher-frequency market data:** [Phase 9 — Intraday EOD](../../../plans/INTRA-intraday/README.md), [Phase 10 — Realtime per tick](../../../plans/TICK-realtime/README.md)

The groups are navigation only. Existing phase numbers, dependencies, and increment IDs remain authoritative.

## Supporting Files

- [Dependency-ordered implementation increments](../../../plans/registry.md)
- [Root release notes and historical evidence](../../../../ReleaseNotes.md)
- [Automation rules](../../../governance/automation-rules.md)
- [Cross-phase rules and definition of done](../../../governance/cross-phase-rules.md)
- [Increment template](../../../governance/templates/increment.md)
- [Daily report template](../../../governance/templates/daily-report.md)

## Immediate Next Action

Do not select work from this compatibility index or historical release evidence. Use the active priority order and exit conditions in the canonical increment registry. Domain-specific keys remain true business inputs and must never be treated as compatibility copies of generic scheduler `workKey` identity.
