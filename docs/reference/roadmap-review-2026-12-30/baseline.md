# Roadmap snapshot · 2026-12-30

Frozen at [d0c7e4c](https://github.com/tanlocit9/omni/tree/d0c7e4c875991ddcee1ecff4d580927476bc866a). For historical comparisons read the files at that commit. Relative links follow the checkout. This snapshot is not an execution queue.

The [registry](../../plans/roadmap/implementation-increments.md) contains 71 increment rows. 22 completed, 19 superseded, 10 awaiting verification, 17 pending, two blocked and one in progress. A pending record may still be deferred by the [roadmap](../../plans/roadmap/README.md). The table groups every open row.

| Area                                                             | Recorded state                                                         | Boundary to preserve                                                                                                     |
| ---------------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| [030](../../plans/030-static-graph-dispatch-planner.md)          | P14-I11 verification_pending → I12 pending                             | I1–I5 and I7–I10 completed. I6 folded into I5. Verify VSDC history and dated resolution before historical EOD expansion. |
| [032](../../plans/032-indicators-correctness-scale-and-query.md) | P15-I1 in_progress → I2 pending. I3 verification_pending independently | Replay parity before batching. Verify Query cache isolation across versions.                                             |
| Sector and deployment                                            | P1-I3 and P5-I4 verification_pending                                   | Shared sector writer and single-host Compose need separate evidence.                                                     |
| Notifications                                                    | P8-I1, I2, I5 verification_pending. I4 pending                         | Delivery evidence and confirmed trend are different outcomes.                                                            |
| Intraday                                                         | P9-I1 verification_pending. I4 pending                                 | Check P8-I4 and intraday evidence before confirming daily signals.                                                       |
| Realtime                                                         | P10-I0 and I3 blocked. I1 and I2 verification_pending                  | Archive/rebuild evidence cannot establish live provider access.                                                          |
| Logging and capacity                                             | P11-I1–I5 and P12-I1–I4 pending                                        | Deferred. Preserve owner reactivation and baseline requirements.                                                         |
| Operations                                                       | P13-I1–I4 pending                                                      | Instrumentation → dashboard → shell. Data Health is a separate path.                                                     |

## Outside the increment count

- [031](../../plans/031-market-waves-and-technical-setups.md) retains a proposed overall scope. Read the later ACB pilot sections and [release history](../../../ReleaseNotes.md) alongside its introduction. A pilot in source does not establish active deployment.
- [Migrations](../../migrations/README.md) are proposed independently. Assess pgJDBC in MIG-002 first. Kafka retained offsets (003) and RustFS object versions (001) require separate rehearsals and decisions.
- [028](../../plans/028-reusable-date-range-backfill.md) is on hold for review against 030. [025](../../plans/025-polycheck-adoption.md) and [026](../../plans/026-contractkit-adoption.md) remain deferred.
