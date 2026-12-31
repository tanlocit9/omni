# Technical-Debt Priority Diagram

This diagram summarizes conditional priority lanes from the [technical-debt index](README.md). It is not an implementation schedule and does not override the [canonical increment registry](../plans/registry.md).

P0–P3 labels describe risk priority. Color describes evidence state. Arrows show conditional activation lanes, not mandatory implementation dependencies.

```mermaid
flowchart TD
    Gate["Check activation evidence"]
    Gate --> Safety["P0/P1: safety and correctness"]
    Gate --> Measured["P2: measured performance"]
    Gate --> Later["P3: approved expansion"]

    Safety --> Identity["TD-003: identity before exposure"]
    Safety --> Data["TD-001/005/008: status and completeness"]
    Safety --> Kafka["TD-009/010: offsets and recovery"]
    Safety --> Recalculate["TD-019: historical corrections and outcomes"]
    Measured --> Resources["TD-007/009: resources and concurrency"]
    Measured --> Planner["TD-012 to DAG: bounded graph dispatch"]
    Measured --> GuardResidue["TD-013: legacy guard residue"]
    Measured --> DispatchResidue["TD-014: closed by DAG-04"]
    Measured --> JavaQuality["TD-015: Java static analysis and Sonar gate"]
    Measured --> Watchdog["TD-018: observe before automatic expiry"]
    Later --> Features["TD-002/004/011: operations and features"]
    Later --> RequestAudit["TD-017: manual job triggers and audit"]

    classDef done fill:#d5f5e3,stroke:#198754,color:#111;
    classDef active fill:#fff3cd,stroke:#b58105,color:#111;
    classDef pending fill:#e2e3e5,stroke:#6c757d,color:#111;
    classDef blocked fill:#f8d7da,stroke:#b02a37,color:#111;
    class Gate pending;
    class Safety,Identity,Data,Kafka,Recalculate active;
    class Planner active;
    class Measured,Resources,GuardResidue,DispatchResidue,JavaQuality,Watchdog,Later,Features,RequestAudit pending;
```

Session-based DAG-10 operations: [TD-020](020-session-runtime-operations.md) is P3
conditional on persistent/unattended operation or independent writers. It owns
continuous rollout/recovery qualification and 12-hour reconciliation activation;
per-scope data-safety defects remain P1 and cannot wait for that promotion.

## Reading the Diagram

- [TD-019](019-historical-recalculation-and-outcome-invalidation.md) activates on
  historical input corrections; request-scoped backfill does not automatically
  repair later results or invalidate populated signal outcomes.

- TD-012 is a historical promoted-design record; active bounded work is owned by [DAG](../plans/DAG-dispatch-and-listings/README.md) and DAG-01 through DAG-05 and DAG-07 (former DAG-06 merged into DAG-05).
- Persisted topology, expanded provider policy, adaptive quotas, and advanced fairness remain deferred.
- TD-013 keeps unused blocked-job tracking cleanup and optional missing dependency evaluators outside DAG unless an explicit activation trigger occurs.
- TD-014 is closed by DAG-04 final integrated local evidence; GUARD-03 remains superseded. DAG-03 owns preparation, which remains disabled pending owner entry-target/shared-upstream review.
- TD-009 contains independent offset-safety and measured-capacity slices; a correctness fix does not require the full capacity epic.
- TD-015 records the missing Sonar/static-analysis target plus confirmed Java type-safety/tooling warnings; it is conditional quality debt, not evidence of a failed Sonar gate.
- Closed TD-006 is intentionally excluded.
- TD-017 retains owner-accepted deferred rejection audit; it does not block current DAG-03.d or authorize weakening run correctness/permissions.
- [TD-018](018-execution-watchdog-observation.md) keeps automatic execution expiry disabled during owner observation; reactivation needs evidence and approval, not elapsed job age alone.
