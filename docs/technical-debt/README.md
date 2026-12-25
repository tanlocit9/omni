# Technical Debt - Review and Priority

## Current operator boundary - November 19

The bounded Platform/Console goals SYNC_SYMBOLS, SYNC_INDICATORS and SYNC_SIGNALS
are approved entry points; they do not restore generic manual triggering or
rejection-audit scope deferred by [TD-017](017-manual-request-rejection-audit.md).
Use [dataPolicy and sharing](../reference/013-backfill-attempt-and-data-policy.md)
and the [Console walkthrough](../../apps/omni-console/README.md).

Active readiness uses PostgreSQL without JSON fallback. [TD-020](020-session-runtime-operations.md)
defers continuous fleet qualification and 12-hour reconciliation activation for
session-based operation; per-scope safety is still required. [TD-018](018-execution-watchdog-observation.md)
separately owns watchdog observation, and [TD-019](019-historical-recalculation-and-outcome-invalidation.md)
retains historical correction/outcome invalidation. No debt is closed or activated
by this README refresh; P14-I10 remains in_progress.

Reviewed against docs/refactor at 56bd7e4125beed1a7bb58b7f6158a17609d4235a on 2026-10-07. Static source inspection only; no build/test/lint/format/load/provider verification was run. The 2026-10-08 Plan 030 promotion used code-review-graph plus targeted source inspection; it does not assert unrelated implementation completeness.

## Use

`TD-*` identifies the debt record. When remediation is approved for
delivery, link the existing increment or a new increment under the
[delivery identifier convention](../governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans).
Keep the TD ID and its evidence when the associated implementation closes.

Keep active Job Operations, manual EOD Data Health and small Market Review in the roadmap. This index owns debt classification, risk priority and activation triggers; [TD-011](011-deferred-observability-capacity-and-realtime.md) owns deferred feature scope. Promotion into the [increment registry](../plans/roadmap/implementation-increments.md) requires a concrete bounded slice; priority alone is not permission to execute it.

P0 is conditional on exposure. P1 correctness precedes capacity decisions when evidence establishes relevance. P2 needs P13-I1 baseline evidence. P3 needs explicit product/operational demand. These are risk priorities, not a promise to implement every item in order; data-loss/security defects may be promoted immediately without a full P11/P12 rollout.

[Indicator horizontal scale](011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale)
is deferred within the P12 capacity scope.

## Reviewed records

November 18 owner decision: [TD-020](020-session-runtime-operations.md) defers
fleet-wide continuous rollout/recovery qualification and 12-hour reconciliation
activation while Omni runs by session. These are nonblocking for current I10;
per-scope proof/byte validation, physical write safety and bounded recovery remain.
TD-016 retains historical range reconstruction; TD-018 retains watchdog observation.

November 14: [TD-019](019-historical-recalculation-and-outcome-invalidation.md)
records missing forward recalculation after historical corrections and retention
of populated signal outcomes on rerun. P1 when historical inputs change; source
inspection only, with implementation and live-data impact still unverified.

November 11 owner decision: [TD-018](018-execution-watchdog-observation.md) defers
automatic execution expiry during observation. Keep the watchdog disabled;
completion validation and the existing I10 late-evidence/cutover gates remain active.

November 12: TD-018 also records [completion delivery and storage commit boundaries](018-execution-watchdog-observation.md#completion-delivery-and-storage-commit-boundaries):
Kafka broker ACK is not Platform DB commit, and Parquet publication is outside the
PostgreSQL completion transaction. Follow-up diagnostics/recovery do not waive READY
validation or authorize automatic retries/cleanup.

| ID                                                                | Type                                           | Review status                                                 | Priority / activation                                                                                                                                                                                                                                                                                                       |
| ----------------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [TD-001](001-p3-i5-metadata-reconciliation.md)                    | correctness                                    | PARTIALLY RESOLVED / terminal mapping locally verified        | Returned partial results temporarily use SUCCESS with warning/counters; exceptions remain ERROR/FAILED. Expected-object classification and remaining integration stay open.                                                                                                                                                 |
| [TD-002](002-telegram-notification-deduplication.md)              | operational hardening                          | OPEN / process-local limitation confirmed                     | P3 conditional: Multiple replicas, lost suppression counts, or measured false suppression.                                                                                                                                                                                                                                  |
| [TD-003](003-system-operator-uuid.md)                             | security / identity                            | OPEN / temporary identity confirmed                           | P0 before non-local or multi-user exposure: Before non-local or multi-user deployment; not proof of a currently exposed service.                                                                                                                                                                                            |
| [TD-004](004-post-mvp-roadmap-work.md)                            | deferred feature / umbrella                    | DEFERRED / classification record                              | P3 conditional: Approved deployment, repeated setup friction, or concrete user demand; promote one bounded slice.                                                                                                                                                                                                           |
| [TD-005](005-job-status-empty-output-semantics.md)                | correctness / output semantics                 | OPEN / source behavior confirmed                              | P1: Clarify valid-empty versus missing/invalid output before presenting execution success as data health.                                                                                                                                                                                                                   |
| [TD-006](006-job-status-transaction-silent-rollback.md)           | historical diagnosis                           | RESOLVED AS WRITTEN / historical only                         | None: Reopen only with a new root exception and synchronous transaction path.                                                                                                                                                                                                                                               |
| [TD-007](007-async-dependency-evaluation.md)                      | performance / resource lifecycle               | SOURCE PRESENT / load verification pending                    | P2 conditional: Measured MinIO pressure/latency or lifecycle leakage; preserve readiness semantics.                                                                                                                                                                                                                         |
| [TD-008](008-vci-intraday-adapter-vnstock4-migration.md)          | correctness / provider compatibility           | PARTIALLY RESOLVED / completeness open                        | P1 when intraday is used: Use of intraday results as complete-session data; collect provider/date/cap evidence.                                                                                                                                                                                                             |
| [TD-009](009-python-kafka-worker-throughput-and-offset-safety.md) | correctness + capacity (separate slices)       | OPEN / offset slice locally verified; capacity unmeasured     | Offset/startup and sequential supervision/health slices locally verified; retained operational recovery and P2 capacity remain. No automatic P12 promotion; concurrency/writer follow baseline and owner promotion.                                                                                                         |
| [TD-010](010-kafka-poison-record-and-dead-letter-policy.md)       | correctness / recovery policy                  | OPEN / deferred durable DLT                                   | P1 if poison records strand work: Observed poison-record stalls/loss; immediate narrow handling is separate from full DLT infrastructure.                                                                                                                                                                                   |
| [TD-011](011-deferred-observability-capacity-and-realtime.md)     | Deferred feature / operations                  | DEFERRED, owner-gated                                         | P3; measured diagnostic/capacity need or approved live-provider product need                                                                                                                                                                                                                                                |
| [TD-012](012-static-dag-dispatch-planner.md)                      | Promoted scheduler design / extraction debt    | ACTIVE REFERENCE / generic extraction DEFERRED                | Plan 030 owns active cohort planning. Future [generic static dependency snapshot](012-static-dag-dispatch-planner.md#deferred-generic-static-dependency-snapshot) extraction requires a concrete consumer/maintenance need and parity cutover; not a P14 blocker. Other graph/provider/fairness extensions remain deferred. |
| [TD-013](013-legacy-dependency-guard-residue.md)                  | Cleanup / optional guard capability            | OPEN / non-blocking for P14                                   | P2 conditional: legacy blocked-job ownership cost or an active declaration requiring an absent evaluator.                                                                                                                                                                                                                   |
| [TD-014](014-dependency-aware-dispatch-verification-residue.md)   | Superseded dispatcher evidence residue         | CLOSED — final P14-I4 integrated evidence                     | Local gate, attributable coverage and ten transferred safety invariants closed; P4-I3 remains superseded.                                                                                                                                                                                                                   |
| [TD-015](015-java-static-analysis-and-sonar-quality-gate.md)      | Java code quality / static-analysis tooling    | OPEN / Sonar tooling unavailable; targeted warnings confirmed | P2 conditional: promote a bounded tooling/remediation slice for CI policy, warning growth, review friction, or a concrete correctness/security finding.                                                                                                                                                                     |
| [TD-016](016-parquet-readiness-reconciliation.md)                 | data readiness / future read optimization      | DEFERRED / evidence and approval required                     | P2 on measured manifest/MinIO query pressure or P1 on proven readiness correctness risk; never infer JobRun SUCCESS from data files.                                                                                                                                                                                        |
| [TD-017](017-manual-request-rejection-audit.md)                   | Deferred manual job triggering / request audit | DEFERRED / owner-accepted for current phase                   | P3 conditional: owner reactivation of manual triggering or durable rejected-request history/polling/recovery; nonblocking for current I3.d.                                                                                                                                                                                 |
| [TD-018](018-execution-watchdog-observation.md)                   | Execution expiry / operational observation     | DEFERRED / owner-accepted; watchdog disabled                  | P2 conditional on observed stalled work; P1 on proven correctness impact. Nonblocking for current I10.                                                                                                                                                                                                                      |
| [TD-020](020-session-runtime-operations.md)                       | Continuous runtime operations                  | DEFERRED / owner-accepted for session-based use               | P3 before approved persistent/unattended operation or independent writers; P1 for demonstrated data-safety defects. Current affected-scope safety remains mandatory.                                                                                                                                                        |

## Deferred Parquet-to-PostgreSQL readiness reconstruction — TD-016

[TD-016 — Date-Range Readiness Projection and Parquet Reconciliation](016-parquet-readiness-reconciliation.md) is a **separately owner-gated, nonblocking** proposal to reconcile verified immutable data/READY manifest evidence into a gap-aware, scoped and versioned **date-range READY** PostgreSQL projection for faster future dependency checks. **Do not synthesize historical `JobRun` SUCCESS** from Parquet existence. Trading-calendar expected dates, full required-range coverage, exact `dataVersion`/lineage and READY-last semantics, source-of-truth parity, invalidation and safe fallback are required before any guard cutover. It is not a prerequisite of Plan 030, nor a replacement for Plan 029's process-local Data Health scan cache.

## Priority diagram

Arrows show conditional priority lanes, not mandatory implementation dependencies. TD-009 has independent correctness and capacity slices. Closed TD-006 is excluded. Standalone Markdown diagram: [priority-order.md](priority-order.md). Compare the [roadmap diagram](../plans/roadmap/roadmap.md). Both use the same top-down layout, quoted English labels, and state palette. Color describes evidence state, while P0–P3 labels describe risk priority.

```mermaid
flowchart TD
    Gate["Check activation evidence"]
    Gate --> Safety["P0/P1: safety and correctness"]
    Gate --> Measured["P2: measured performance"]
    Gate --> Later["P3: approved expansion"]

    Safety --> Identity["TD-003: identity before exposure"]
    Safety --> Data["TD-001/005/008: status and completeness"]
    Safety --> Kafka["TD-009/010: offsets and recovery"]
    Measured --> Resources["TD-007/009: resources and concurrency"]
    Measured --> Planner["TD-012 to Plan 030: bounded graph dispatch"]
    Measured --> GuardResidue["TD-013: legacy guard residue"]
    Measured --> DispatchResidue["TD-014: closed by P14-I4"]
    Measured --> JavaQuality["TD-015: Java static analysis and Sonar gate"]
    Measured --> Watchdog["TD-018: observe before automatic expiry"]
    Later --> Features["TD-002/004/011: operations and features"]
    Later --> RequestAudit["TD-017: manual job triggers and audit"]

    classDef done fill:#d5f5e3,stroke:#198754,color:#111;
    classDef active fill:#fff3cd,stroke:#b58105,color:#111;
    classDef pending fill:#e2e3e5,stroke:#6c757d,color:#111;
    classDef blocked fill:#f8d7da,stroke:#b02a37,color:#111;
    class Gate pending;
    class Safety,Identity,Data,Kafka active;
    class Planner active;
    class Measured,Resources,GuardResidue,DispatchResidue,JavaQuality,Watchdog,Later,Features,RequestAudit pending;
```

## TODO references

TODOs are added only to existing source with a current gap; no placeholder runtime or TODO is created for a feature that has not been built. Resolve the linked debt and remove the corresponding TODO only when its closure evidence exists. Multiple TODOs for one debt are references to the same record, not separate backlog items.

| Source                                                                                                                                                                                                                   | Debt                                                              |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| [apps/analyzer/app/metadata/kafka.py](../../apps/analyzer/app/metadata/kafka.py)                                                                                                                                         | [TD-001](001-p3-i5-metadata-reconciliation.md)                    |
| [apps/core/src/main/java/com/omni/platform/modules/notifications/services/NotificationDeduplicator.java](../../apps/core/src/main/java/com/omni/platform/modules/notifications/services/NotificationDeduplicator.java)   | [TD-002](002-telegram-notification-deduplication.md)              |
| [apps/omni-console/src/api.ts](../../apps/omni-console/src/api.ts)                                                                                                                                                       | [TD-003](003-system-operator-uuid.md)                             |
| [apps/ingestor/app/handlers/stock_prices.py](../../apps/ingestor/app/handlers/stock_prices.py)                                                                                                                           | [TD-005](005-job-status-empty-output-semantics.md)                |
| [apps/analyzer/app/indicators/kafka.py](../../apps/analyzer/app/indicators/kafka.py)                                                                                                                                     | [TD-005](005-job-status-empty-output-semantics.md)                |
| [apps/analyzer/app/signals/kafka.py](../../apps/analyzer/app/signals/kafka.py)                                                                                                                                           | [TD-005](005-job-status-empty-output-semantics.md)                |
| [apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies/DefaultJobDependencyGuard.java](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies/DefaultJobDependencyGuard.java) | [TD-007](007-async-dependency-evaluation.md)                      |
| [apps/ingestor/app/stocks/clients/vci_intraday.py](../../apps/ingestor/app/stocks/clients/vci_intraday.py)                                                                                                               | [TD-008](008-vci-intraday-adapter-vnstock4-migration.md)          |
| [libs/py-common/py_common/kafka/factory.py](../../libs/py-common/py_common/kafka/factory.py)                                                                                                                             | [TD-009](009-python-kafka-worker-throughput-and-offset-safety.md) |
| [libs/py-common/py_common/kafka/job_status_service.py](../../libs/py-common/py_common/kafka/job_status_service.py)                                                                                                       | [TD-009](009-python-kafka-worker-throughput-and-offset-safety.md) |
| [apps/ingestor/app/messaging/consumer.py](../../apps/ingestor/app/messaging/consumer.py)                                                                                                                                 | [TD-009](009-python-kafka-worker-throughput-and-offset-safety.md) |
| [apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers/JobStatusConsumer.java](../../apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers/JobStatusConsumer.java)                       | [TD-010](010-kafka-poison-record-and-dead-letter-policy.md)       |

## Historical correction follow-up

| ID                                                                 | Type                    | Review status                                   | Priority / activation                                                                                                                      |
| ------------------------------------------------------------------ | ----------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| [TD-019](019-historical-recalculation-and-outcome-invalidation.md) | calculation correctness | OPEN / source-confirmed; live impact unverified | P1 when historical inputs change or evaluated signals are refreshed; bounded forward recomputation and outcome invalidation need approval. |

## Closure and evidence

- OPEN: observed source gap; operational frequency may still be unverified.
- SOURCE PRESENT / verification pending: behavior exists but required evidence is incomplete.
- PARTIALLY RESOLVED: close only the demonstrated subproblem; retain residual risks.
- RESOLVED AS WRITTEN: keep historical evidence; reopen only with a new concrete defect.
- DEFERRED FEATURE: not an engineering defect; activate from demand and scope.
- ACTIVE REFERENCE: the debt/design record was promoted into a named roadmap epic; the active plan owns delivery while explicitly retained extensions stay deferred.

All numeric historical observations remain historical. TODO additions are comments only. Runtime repair, new status contracts, offset changes, concurrency, persistence and replay are outside this change. Existing access/data-safety controls remain required.
