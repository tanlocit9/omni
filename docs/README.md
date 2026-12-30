# Omni documentation

Start with [where to change](development/001-where-to-change.md) for code ownership
and [AGENTS.md](../AGENTS.md) for repository workflow.

## Plan work

- [Roadmap](ROADMAP.md) groups Now, Next, Later and Deferred outcomes.
- [Plan catalog](plans/README.md) locates each owning plan and reserves keys.
- [Generated registry](plans/registry.md) shows registered increments, progress
  and dependencies. Edit the owning increment record to change metadata.
- [Backlog](BACKLOG.md) records discovery candidates and reuse opportunities.
- [Plan standard](governance/001-implementation-plan-standard.md),
  [automation rules](governance/automation-rules.md) and
  [completion rules](governance/cross-phase-rules.md) govern delivery.

## Understand or operate the system

- [System overview](architecture/001-system-overview.md) and
  [execution flows](architecture/flows) explain service boundaries.
- [Services](services/README.md) link Platform, Ingestor, Analyzer, Query Service
  and Console guides.
- [Kafka contracts](contracts/001-kafka-contracts.md),
  [data lake](contracts/002-data-lake.md) and
  [database](contracts/003-database.md) document shared interfaces.
- [Deployment](operations/002-cloudflare-low-cost-deployment.md) and
  [development tooling](development/003-codex-control-and-tooling.md) describe
  runtime and local workflows.
- [Architecture decisions](adr/README.md), [migrations](migrations/README.md) and
  [technical debt](technical-debt/README.md) retain separate approval boundaries.

## Find evidence

Use the owning plan and its verification references. [Release notes](../ReleaseNotes.md)
summarize delivered changes and operator actions. The [document index](INDEX.md)
locates detailed references. The [December reconciliation](archive/reviews/roadmap-review-2026-12-30/source-review.md)
records the baseline for the workflow migration.
