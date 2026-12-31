# Omni Roadmap Diagram

> Frozen at the PR #50 integration baseline. See the current [roadmap](../../ROADMAP.md) and [generated registry](../../plans/registry.md).

December 11 draft: [Plan 031](../../plans/MSI-market-structure/README.md) proposes structure-first entry research,
with optional wave context. Earlier wave-first descriptions are historical proposal
context, not the amended order. No scheduling or runtime change; owner review pending.

P14-I10 is completed for the approved PostgreSQL-only session scope. See the
[November 24 closure](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
Dated delivery checkpoints retain their original evidence. TD-018 and TD-020
continue to govern deferred runtime activation.

I10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and P12 remain deferred.

I10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../../references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../references/003-p14-main-source-reconciliation.md). I10 remains planned/pending; I11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
I10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or P12 writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

Historical P14 source delivery (2026-10-30): **I8/I9 verification_pending**.
I9.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and I8 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

The historical pre-implementation P14 continuation was I7 completed -> I8 expansion
-> I9 graph/shared work/consolidation; current I8/I9 status is verification_pending. I9.a/b/c
are internal gates. This adds no dependency to P13/P12 and changes no runtime flag.
See [registry](../../plans/registry.md#increment-registry) and
[handoff](../../plans/DAG-dispatch-and-listings/design.md#current-dag-08dag-09-handoff--2026-10-29).

Current I7 checkpoint — 2026-10-28: isolated local verification against c20d9cb
completed under `P14-I7-reverify-20261028`. V15 and strict-work identity changes
are separate from future expansion plans and worker/readiness follow-ups. The verified commit keeps I5/I6
separate; later consolidation remains outside that commit. Preparation and cron behavior are unchanged. Retained deployment
requires the [V15 cutover procedure](../../operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07).

This diagram is a navigational view of roadmap phases and selected cross-phase dependencies. Canonical story status, dependencies, ownership, and execution eligibility remain in the [increment registry](../../plans/registry.md). The [roadmap index](../../ROADMAP.md) owns milestone and epic navigation.

Color describes evidence state, not urgency. P14-I7 legacy outbox cleanup depends on I4/I5; I6 is not its prerequisite and no operator-trust dependency is added.

```mermaid
flowchart TD
    P0["P0 Correctness ✅"] --> P1["P1 Core safety — P1-I3 verification"]
    P1 --> P2["P2 Contracts — foundation complete"]
    P1 --> P3["P3 Data contracts — date normalization complete"]
    P3 --> P4["P4 Dependency guard — foundation complete; P4-I3 superseded"]
    P4 --> P14["P14 Static Graph and DispatchPlanner — I1–I5 and I7–I10 complete; I6 superseded; I11 verification pending; I12 pending"]
    P4 --> P5["P5 Deployment — Track B verification pending"]
    P5 --> P6["P6 Console expansion — superseded/deferred"]
    P4 --> P7["P7 Job operations ✅"]
    P1 --> P8["P8 Notifications — verification/in progress"]
    P2 --> P9["P9 Intraday EOD — verification/in progress"]
    P3 --> P9
    P9 --> P10["P10 Realtime — deferred; evidence retained"]
    P4 --> P11["P11 Observability — deferred debt"]
    P8 --> P11
    P4 --> P13["P13 Operator trust — pending"]
    P7 --> P13
    P14 -->|"I5 graph read-model handoff"| P13
    P11 --> P12["P12 Worker throughput — deferred debt"]
    P13 -->|"P13-I1 baseline gate"| P12
    Plan031["Plan 031 Market Waves and Technical Setups — proposed, unscheduled"]
    subgraph P15["P15 Indicators"]
        P15I1["I1 Replay parity and baseline"] --> P15I2["I2 Same-symbol backfill efficiency"]
        P15I3["I3 Version-aware query cache"]
    end

    classDef done fill:#d5f5e3,stroke:#198754,color:#111;
    classDef active fill:#fff3cd,stroke:#b58105,color:#111;
    classDef pending fill:#e2e3e5,stroke:#6c757d,color:#111;
    classDef blocked fill:#f8d7da,stroke:#b02a37,color:#111;
    class P0,P4,P7,P14 done;
    class P1,P3,P8,P9 active;
    class P2,P5,P6,P11,P12,P13 pending;
    class P10 blocked;
    class Plan031 pending;
    class P15I1,P15I3 active;
    class P15I2 pending;
```

## Reading the Diagram

- [Plan 032](../../plans/IND-indicators/README.md) separates
  Indicators replay, backfill and query caching. The cache increment is
  independent. [TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale)
  tracks multi-replica verification.

- [Plan 031](../../plans/MSI-market-structure/README.md) starts with proposed
  offline market structure and entry research. Market Wave is optional
  context. See the [existing plan coverage](../../plans/MSI-market-structure/design.md#existing-plan-coverage-and-remaining-work)
  for references to existing increments. Scheduling requires separate owner approval.
  The [early-alert research follow-up](../../plans/MSI-market-structure/design.md#december-18-early-alerts-and-indicator-context)
  adds support and resistance proximity, estimated sessions to the zone,
  indicator context and later probability validation. See the
  [local evidence and remaining gates](../../plans/MSI-market-structure/verification.md#local-evidence-and-remaining-gates)
  before selecting a runtime slice.

- [Workstream IDs](../../governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans)
  identify new delivery as `MSI-*` for Market Structure and `SYS-*` for
  shared system work. The numbered roadmap phases retain their existing IDs.

- [TD-019](../../technical-debt/019-historical-recalculation-and-outcome-invalidation.md)
  retains historical correction propagation and outcome invalidation as open debt;
  no new scheduled increment or completion claim is introduced.

- P14 is the active [Static Graph & DispatchPlanner epic](../../plans/DAG-dispatch-and-listings/README.md); I1–I3 are completed after [the 2026-10-24 acceptance reconciliation](../../plans/DAG-dispatch-and-listings/design.md#dag-02dag-03-completion-and-remaining-dag-work--2026-10-24). I4 is completed on its integrated local gate; I5 is locally completed; I7 is locally completed; former I6 is merged into I5 with recorded scope/rollout boundaries. Preparation remains false and all 32 cron identities remain; the planner is integrated but no new JobRun preparation or retained rollout is activated.
- The P14 → P13 edge includes the P13-I1 dependency on completed I4/P7-I3. Basic operations do not wait for I5; graph-specific JobRun presentation consumes their evidence and handoff.
- P10, P11, and P12 retain historical status/evidence but remain owner-gated deferred work.
- Diagram edges summarize planning relationships and never replace exact `depends_on` metadata in the increment registry.
