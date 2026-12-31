# Omni release notes

## Added

- `nx run omni:ops-baseline` summarizes offline attempt snapshots by service
  and job type. See the [sample input and timing limits](docs/plans/OPS-operator-trust/design.md#offline-attempt-baseline-on-2026-12-31).
- The Market Structure branch of the pipeline includes an opt-in HOSE ACB pilot.
  The Scanner groups multi-session alert episodes and Request Detail reports
  progress by trading date. See the [MSI pilot scope](docs/plans/MSI-market-structure/README.md).
- Backfill Calendar supports manual snapshot refresh and shows declared
  Vietnamese exchange closures. See [Calendar operations](docs/references/009-indicators-backfill.md).
- Listings Management exposes listing observations and sync diagnostics.
  [Dated listing decisions](docs/architecture/flows/002-stock-sync.md#listing-sync)
  remain part of the historical admission gate.
- Request Detail displays per-member outcomes, dependency evidence and execution
  timing where available. See the [request contract](docs/references/014-atomic-request-polling.md).
- Operations monitoring includes PostgreSQL I/O and Requests latency. See
  [local monitoring](docs/plans/DEP-portable-deployment/design.md#local-monitoring).

## Changed

- Market Structure replay pins accepted EOD versions. The
  [publication contract](docs/plans/MSI-market-structure/design.md#msi-3033-versioned-publication-contract)
  covers the affected scope, correction lineage and acceptance rules.
- Query Service caches results for verified dataset versions.
  [IND](docs/plans/IND-indicators/README.md) tracks the remaining isolation evidence.
- Dashboard widgets share dataset readiness reads for the same request context.
- The [roadmap](docs/ROADMAP.md), [plan catalog](docs/plans/README.md) and
  [generated registry](docs/plans/registry.md) replace the former planning index.
  Increment metadata belongs to the owning plan.

## Fixed

- Indicator replay preserves the MACD warm-up interval needed for consistent
  historical results. [IND](docs/plans/IND-indicators/README.md) tracks remaining
  parity verification.
- Backfill Calendar refresh reconciles the current PostgreSQL readiness revision.
- Ingestor includes focused handling and tests for VNDirect rate limits during
  EOD sync.
- Request monitoring distinguishes failed, blocked and waiting members using the
  recorded reason and exact-date evidence.

## Breaking Changes

- Old numbered plan paths and the editable global registry have been replaced.
  Resolve the plan through the catalog and regenerate the shared view using
  `nx run omni:roadmap`.
- PostgreSQL-only readiness remains the active contract. Operators should use
  [the cutover reference](docs/references/020-i10-postgres-only-cutover.md) for
  exact proof, byte validation and recovery.

## Migration Required

- The opt-in ACB pilot requires V31 for the admission foundation and V32 for
  correction replay. Use the [MSI verification and rollout gates](docs/plans/MSI-market-structure/verification.md).
- The [migration register](docs/migrations/README.md) tracks separate decisions
  for RustFS, the Spring Boot dependency set and Kafka. Follow each retained
  approval and recovery procedure before a cutover.

## Known Issues

- MSI-44 still needs matched correction-replay acceptance across services,
  attributable coverage and owner review. Current evidence is recorded in
  [MSI verification](docs/plans/MSI-market-structure/verification.md).
- Dated historical EOD admission depends on verified VSDC listing history.
  [DAG](docs/plans/DAG-dispatch-and-listings/README.md) owns that boundary.
- External provider and continuous-runtime gates remain under the owning plans.
  The [technical debt register](docs/technical-debt/README.md) tracks deferred
  schedules, recovery and scale work.

## Operator Actions

- Keep Market Structure admission and dispatch opt-in. Before approval, review
  the ACB listing evidence, exact original prices, matched runtime versions and
  rollback cases.
- Keep the PostgreSQL/Parquet proof checks paired when reconciling READY. Use the
  [operating runbook](docs/references/020-i10-postgres-only-cutover.md) for the
  bounded retained scope.
- Use [Track B verification](docs/plans/DEP-portable-deployment/design.md#track-b-single-host-docker)
  for stack qualification and [session operations](docs/technical-debt/020-session-runtime-operations.md)
  for the continuous-runtime boundary.
- Read detailed history in [2026 Q4](docs/archive/releases/2026-Q4.md) and
  [2026 Q3](docs/archive/releases/2026-Q3.md). Use the owning plan for verification
  reruns, implementation checkpoints and owner attestations.
