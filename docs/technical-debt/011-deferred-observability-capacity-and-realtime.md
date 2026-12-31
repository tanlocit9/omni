# Deferred Observability, Capacity, and Realtime

## Decision

Owner decision — 2026-10-07: the active product slice is truthful Job Operations, bounded EOD Data Health with Query Service memory caching, and a small fixed Market Review. Cross-service logging rollout, throughput expansion, and realtime are deferred backlog, not the next automatic phases.

Type: deferred feature / operational hardening. Status: DEFERRED. Priority: conditional; correctness findings are separate from feature expansion.

## Retained design references

| Scope                                                          | Reference                                                                                                          | Trigger for promotion                                                                                                                           |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| LOG correlation and centralized logging                        | [LOG](../plans/LOG-polyglot-logging/README.md)                                                                     | Existing logs cannot reconstruct a measured recurring cross-service failure; approve the smallest diagnostic slice.                             |
| WRK concurrency, bulk status, independent writer               | [WRK](../plans/WRK-worker-throughput/README.md), [TD-009](009-python-kafka-worker-throughput-and-offset-safety.md) | OPS-01 representative baseline identifies a sustained processing/write bottleneck, with offset correctness and writer exclusivity proven first. |
| TICK realtime discovery/live runtime                           | [TICK](../plans/TICK-realtime/README.md)                                                                           | Approved realtime user need and actual provider capability; no inferred WebSocket or live access.                                               |
| Raw SQL, broad/custom dashboards, extra providers, HA, tooling | [TD-004](004-post-mvp-roadmap-work.md)                                                                             | A concrete usage/deployment requirement beyond the fixed operator dashboards.                                                                   |
| Date-range backfill                                            | [BFL](../plans/BFL-backfill-ux/README.md)                                                                          | Data Health demonstrates historical gaps worth repairing and a separately approved safe repair increment.                                       |

Existing source, completed milestones, and historical verification remain intact. TICK, LOG and WRK registry IDs retain their implementation/evidence states, but their execution mode is owner-gated; they are not autonomous active work. Proposed dependency order is retained as design context only.

## Indicator horizontal scale

The former IND scale slice is deferred with WRK under
[WRK](../plans/WRK-worker-throughput/README.md) and
[TD-009](009-python-kafka-worker-throughput-and-offset-safety.md).
Revisit it after IND-01 produces representative replay and timing evidence
and IND-02 establishes the write path. Existing WRK prerequisites and owner
approval still govern activation. The Query Service cache increment is
independent.

- Reuse `nx run platform:test-indicator-benchmark` and extend coverage to
  two or more Analyzer replicas in an isolated fixture. Measure throughput,
  lag, contention and failures for independent output keys and same-key
  daily/backfill overlap. Reuse single-worker pilot evidence as a comparison.
- Prove one authorized publication per output key across daily, backfill,
  rebalance, retry and alternative writers. Reject stale writes at the
  publication boundary, including writes from the former owner. Verify
  exact lineage, previous READY preservation, bounded queues, no lost rows
  and contiguous offsets after write, registration or status failure.
- Document rollback before proposing activation. Evaluate a dedicated writer
  only if capacity evidence warrants it.

## Safety exception

Offset ownership, startup-record discard, false terminal status, provider truncation, and identity risks are correctness/security items. They may be promoted as focused fixes on evidence without first implementing all LOG logging, WRK concurrency, or TICK live transport. Deferral does not authorize unsafe acknowledgments, data loss, or exposure of development identity.

## Promotion and completion

Promote one bounded slice into the canonical registry with owner, evidence, acceptance criteria, rollout/rollback, and cross-service impact. Do not reactivate the whole backlog. No new runtime or completion evidence is claimed by this record.

Refs: [priority index](README.md), [Mermaid source](priority-order.md), [increment registry](../plans/registry.md).
