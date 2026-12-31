# CORE · Backend/Core Stabilization Implementation Plan

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

The historical scope covers scheduler claims, workspace verification and work identity. Read the [owning increment table](increments.md) for delivery status and CORE-06 verification boundaries.

## Goal

Stabilize scheduler, job execution and sector-analysis correctness before expanding data frequency.

## Outcome

After this phase Omni has:

- correct due-job selection;
- one aligned multi-sector universe;
- one logical writer per shared Sector Transition dataset;
- multi-instance-safe scheduled-job claiming;
- dataset dependency and freshness validation against PostgreSQL readiness;
- domain-correct child execution metadata;
- type-safe notification routing contracts.

## Dataset Outputs

No new analytical dataset is required by this stabilization phase.

The [original manifest plan](../DATA-dataset-readiness/README.md) explains
the historical storage model. [ADR-008](../../adr/008-postgres-output-readiness.md)
governs current proof and byte validation.

## Metadata Outputs

CORE-07 changes only Platform operational execution metadata:

```json
{
  "workType": "SYMBOL|SECTOR|EXCHANGE|GLOBAL",
  "workKey": "..."
}
```

Operators manually clear historical execution rows during the approved maintenance
window. V9 validates that history is empty and installs canonical indexes without
deleting or rewriting records. No dataset manifest, READY pointer, schema metadata,
or lineage output changes in this phase.

## Algorithm Feature Outputs

No new formula is required.

This phase protects correctness/freshness of existing outputs such as:

```text
symbol-features
sector-features
breadth_above_ma20
leader_contribution
laggard_contribution
sector transition predictions/probabilities/outcomes
```

## Algorithms Unlocked

No new algorithm directly. It makes existing sector-wave, sector-transition, signal and future intraday algorithms safer to run automatically.

## Priority 0 — Correctness

### 1. Fix scheduler due-job query

```sql
WHERE j.isActive = true
  AND (j.nextRun <= :now OR j.nextRun IS NULL)
```

Tests:

- active + overdue => selected;
- active + null `nextRun` => selected;
- inactive + overdue => not selected;
- inactive + null `nextRun` => not selected.

### 2. Align the multi-sector feature universe

Sector Transition targets:

```text
FINANCIAL_SERVICES
REAL_ESTATE
BASIC_RESOURCES
BANKS
OIL_AND_GAS
```

Use one shared configured universe across stock sync, symbol features, sector features and transition jobs.

Every requested transition sector requires READY `sector-features` for the exact evaluation date.

### 3. Remove shared-Parquet multi-writer risk

Preferred V1:

```text
1 SECTOR_TRANSITION_ANALYZE job
  -> all configured focus sectors
  -> calculate once
  -> validate
  -> write each shared output once
  -> register validated rows before READY
```

Use the same pattern for outcome evaluation.

## Priority 1 — Scheduler Hardening

### 4. Add atomic job claiming

Move from:

```text
find due jobs -> publish -> advance nextRun
```

to:

```text
find due jobs -> claim atomically -> dispatch
```

Use pessimistic/`SKIP LOCKED` or optimistic guarded update as appropriate.

### 5. Preserve dataset dependencies for GUARD runtime validation

Reuse:

```json
{
  "dependsOnJobs": [],
  "dependsOnDatasets": [],
  "producesDatasets": []
}
```

For `dependsOnDatasets`, resolve authoritative PostgreSQL metadata and validate:

```text
registered work proof and validated bytes exist
status == READY
expected evaluation date/partition exists
schema version supported
freshness acceptable
```

Verify exact `dataVersion` lineage. Defer dispatch for stale or missing
inputs. Never infer readiness by scanning a Parquet prefix.

### 6. Clean child execution semantics

Use:

```json
{
  "workKey": "...",
  "workType": "SYMBOL|SECTOR|EXCHANGE|GLOBAL"
}
```

`workType` and `workKey` are the only generic execution identity. Do not keep a
dual-write or fallback to `symbolKey`. Before deployment, pause dispatch, drain
outbox/in-flight work, snapshot PostgreSQL, manually clear execution history,
validate zero remaining rows, deploy every status producer/consumer together, and
remove old compatibility code. `symbolKey` may remain only inside symbol-domain
commands where it has business meaning; it is not copied into generic execution
metadata.

### 7. Tighten notification types

Replace `Optional<Object>` with a common notification event abstraction.

Keep:

- default operational policy;
- signal digest policy;
- sector transition diagnostic policy.

Outcome-evaluation failures should receive actionable diagnostics where applicable.

## Contract Impact

- Kafka/service-to-service protobuf: active JSON job commands and status events use
  required `workType`/`workKey`; Platform, Analyzer, Ingestor, and shared Python
  contracts change together. Existing Proto3 foundation schemas are unchanged.
- Object-storage JSON manifests: unchanged; READY-last and `dataVersion` lineage
  semantics remain mandatory.
- Storage paths/dataset ownership: unchanged; physical object paths remain outside
  Kafka business messages.
- Public Java/Python APIs: shared execution/status DTOs and publishers require
  canonical work identity. Domain `symbolKey` remains in genuine symbol commands
  and notification content only.
- Configuration/environment: Kafka topic names and defaults are unchanged. CORE-07
  deployment requires a maintenance window, drained scheduler/outbox/Kafka work,
  verified PostgreSQL snapshot, and coordinated Platform/Ingestor/Analyzer images.

## Repository Guidance Updates

Canonical Kafka, database, job-execution, and CORE-07 deployment documentation is
synchronized with the implementation. Existing [`AGENTS.md`](../../../AGENTS.md),
[`CLAUDE.md`](../../../CLAUDE.md), and [`.roo/rules`](../../../AGENTS.md) already encode the
contract-review, graph-impact, migration, and hard-cutover safeguards, so no new
agent rule is required.

## Verification

1. Run Java repository/service/scheduler tests.
2. Run Analyzer sector-wave/sector-transition tests.
3. Run targeted Nx lint/test/build through project-defined targets.
4. Run `nx affected` when shared contracts/configuration change.
5. Run V9 twice against disposable PostgreSQL with empty-history and rejection
   fixtures; require zero execution-history rows and never use production for tests.
6. Run graph change detection, impact review, and static searches for obsolete
   generic `symbolKey` compatibility paths.
7. Verify one end-to-end daily pipeline for all configured primary sectors during
   the owner-confirmed production maintenance window, not during implementation.
8. Verify READY-last publication and rejection of missing or stale inputs.

See [CORE-07 migration evidence](../../operations/001-p1-i4-hard-cutover.md#pre-deployment-migration-evidence)
for the earlier cutover. The [owning records](increments.md) separate CORE-07
completion from open CORE-06 verification.

### CORE-06 sector verification on 2026-12-31

The local `MVP-PLATFORM-1231` Platform run covered the 19 unique ICB level-two
seeds, the default eligible universe, focus outside that universe and the
analysis and outcome producers. Both producers reached 90% line and 83.3%
branch coverage. The seed config had 100% lines and no measured branches.

The `IND-20261231` Analyzer run passed 37 Sector Transition tests. The
[handler cases](../../../apps/analyzer/tests/test_sector_transition_handler.py)
check one write per output, missing predictions, saved identity replay and
preservation on an empty retry. Handler line and branch coverage reached
100%. Calculation coverage reached 97.78% and 92.42% respectively.

These fixtures do not prove multi-instance scheduler exclusion or every
configured upstream READY check on the current head. Keep those checks and
the applicable CI gate open. No change to the taxonomy, configuration,
writer, shared contracts, storage or deployment was required for this run.

## Acceptance Criteria

- Disabled jobs are never dispatched.
- All transition sectors have required upstream data.
- Shared Sector Transition outputs have one logical writer.
- Scheduled dispatch is safe across multiple core instances.
- Validate exact input readiness under the [PostgreSQL-only cutover](../../references/020-i10-postgres-only-cutover.md).
- No PostgreSQL/Redis dataset-statistics cache is introduced for V1.
- Child execution metadata is domain-correct.
