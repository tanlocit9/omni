# Documentation index

Use the [documentation home](README.md) to choose a workflow. The
[plan catalog](plans/README.md), [architecture decision register](adr/README.md),
[migration register](migrations/README.md) and [technical debt register](technical-debt/README.md)
each maintain their own entries.

## Architecture and flows

- [System Overview](architecture/001-system-overview.md)
- [Job Execution Flow](architecture/flows/001-job-execution.md)
- [Stock Sync Flow](architecture/flows/002-stock-sync.md)
- [Indicator and Signal Flow](architecture/flows/003-indicator-signal.md)
- [Sector Wave Flow](architecture/flows/004-sector-wave.md)
- [Intraday EOD Flow](architecture/flows/005-intraday-eod.md)
- [Realtime Tick Foundation Flow](architecture/flows/006-realtime-tick-foundation.md)
- [DAG End-to-End Job, Work READY and Query Flow](architecture/flows/007-p14-end-to-end.md)

## Shared contracts and persistence

- [Kafka Contracts](contracts/001-kafka-contracts.md)
- [Data Lake](contracts/002-data-lake.md)
- [Database](contracts/003-database.md)

## Development and governance

- [Where to Change](development/001-where-to-change.md)
- [Manual Verification Handoff](development/002-manual-verification-handoff.md)
- [Codex Control and Tooling Plan](development/003-codex-control-and-tooling.md)
- [CI Quality Gate](development/004-ci-quality-gate.md)
- [Prompt review thiết kế Omni Backfill Calendar](development/backfill-calendar-review-prompt.md)
- [Omni Implementation Plan Standard](governance/001-implementation-plan-standard.md)
- [Omni Migration Plan Standard](governance/002-migration-plan-standard.md)
- [Migration Plan Template](governance/003-migration-plan-template.md)
- [Roadmap Automation Rules](governance/automation-rules.md)
- [Cross-Phase Engineering Rules and Definition of Done](governance/cross-phase-rules.md)
- [Omni Daily Implementation Report](governance/templates/daily-report.md)
- [Increment Template](governance/templates/increment.md)

## Operations

- [CORE-07 Execution Identity Hard Cutover](operations/001-p1-i4-hard-cutover.md)
- [Cloudflare-First Low-Cost Deployment Decision](operations/002-cloudflare-low-cost-deployment.md)
- [High Availability Notes — Python Workers and Dataset Writers](operations/003-high-availability-notes.md)
- [JobRun Admission Rollout and Rollback](operations/004-job-run-admission-rollout.md)
- [Services](services/README.md)

## Evidence and references

- [Omni Algorithm Feature Catalog](references/001-algorithm-feature-catalog.md)
- [Planned Field and DTO Impact Inventory](references/002-planned-field-dto-impact.md)
- [DAG main source reconciliation ? 2026-11-01](references/003-p14-main-source-reconciliation.md)
- [DAG-10 registration checkpoint](references/004-p14-i10-registration-checkpoint.md)
- [DAG-10 completion and watchdog continuation](references/005-p14-i10-completion-watchdog-handoff.md)
- [DAG-10 enrollment, READY integration and exact-date admission](references/006-p14-i10-ready-integration.md)
- [DAG-10 canonical work identity — owner revision 2026-11-03](references/007-p14-i10-work-identity.md)
- [DAG-10 dispatch guard follow-up — 2026-11-04](references/008-p14-i10-dispatch-guard.md)
- [Indicators sector/date backfill](references/009-indicators-backfill.md)
- [Runtime fixes - 2026-11-07](references/010-runtime-fixes-20261107.md)
- [DAG-10 delivery checkpoints - 2026-11-07](references/011-i10-delivery-checkpoints.md)
- [DAG-10 closed-owner reconciliation checkpoint](references/012-i10-closed-owner-reconciliation.md)
- [Backfill attempt and data policy](references/013-backfill-attempt-and-data-policy.md)
- [Atomic request discovery and polling](references/014-atomic-request-polling.md)
- [DAG-10 delivery review - 2026-11-08](references/015-i10-review-20261108.md)
- [DAG-10 closure: safe backfill through Signals](references/016-i10-signals-backfill-closure.md)
- [DAG-10 versioned physical storage](references/017-i10-versioned-storage.md)
- [DAG-10 unified worker completion](references/018-i10-worker-completion.md)
- [DAG-10 review and acceptance gates — November 11](references/019-i10-review-20261111.md)
- [DAG-10 PostgreSQL-only readiness and JPA schema](references/020-i10-postgres-only-cutover.md)
- [Pre-Roadmap Capability Baseline](references/pre-roadmap-capability-baseline.md)

## Archive

- [December 30 roadmap reconciliation](archive/reviews/roadmap-review-2026-12-30/README.md)
- [Pre-migration roadmap](archive/reviews/legacy-roadmap.md)
- [Pre-migration increment snapshot](archive/reviews/legacy-increment-registry.md)
- [Pre-migration dependency diagram](archive/reviews/legacy-dependency-diagram.md)
- [Quarterly release archives](../ReleaseNotes.md#operator-actions)
