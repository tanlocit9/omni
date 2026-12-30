# Source reconciliation · 2026-12-30

Reviewed `origin/main` at `d0c7e4c`, PR #50 at `e269de2`, and their local merge at
`25eddf4`. The merge tree was conflict-free. The refreshed graph indexed the
merge head. Use source and configuration to corroborate graph edges, particularly
across Kafka, PostgreSQL, Parquet and language boundaries.

## Existing plans

The recorded scheduled statuses come from the frozen registry. The classifications
below describe scope and evidence. They do not advance any increment.

| Historical plan | Reconciliation                                                   | Source and evidence boundary                                                                                                                                                                                                         |
| --------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 001             | Completed and verified in part, verification pending for P1-I3   | Scheduler claims and outbox under `apps/core/modules/scheduler`; shared sector transition ownership has a separate P1-I3 gate.                                                                                                       |
| 002             | Completed foundation, superseded adapters and dual read          | `libs/contracts/proto` and Buf targets establish schema ownership; current Kafka binding must be checked per topic.                                                                                                                  |
| 003             | Superseded readiness architecture                                | ADR-008, V27 and the PostgreSQL-only factory/readers supersede JSON READY; P3-I4 date normalization remains completed.                                                                                                               |
| 004             | Completed and verified at recorded scope                         | P3-I4 evidence covers Parquet date normalization. Data Health remains P13-I3.                                                                                                                                                        |
| 005–006         | Completed core guard; superseded dispatch and progress record    | P4-I1/I2 retained. Planner owns final enforcement via P14-I3/I4; TD-014 records residual context.                                                                                                                                    |
| 007             | Implemented, verification pending                                | Compose fixture changes in `188621b`; retained stack and operator smoke evidence remain P5-I4.                                                                                                                                       |
| 008–009         | Superseded priority and deferred dashboard details               | Query/Console functionality survives; P13 owns current operational delivery.                                                                                                                                                         |
| 010–011         | Implemented, verification pending                                | Platform Telegram channels and formatter/dispatcher tests, including `6214dea`; delivery proof remains in P8.                                                                                                                        |
| 012             | Partially implemented, pending                                   | Equal-vote trend source and readers exist. P8-I4 gates notification choice and complete acceptance.                                                                                                                                  |
| 013             | Implemented, verification pending                                | `SyncIntradayEodJobProducerTest` and merged Ingestor work; provider and attributable coverage gates remain.                                                                                                                          |
| 014             | Partially implemented; provider work blocked                     | P10-I1/I2 archive and rebuild are provider-independent. P10-I0/I3 require live provider evidence.                                                                                                                                    |
| 015             | Superseded                                                       | Plan 024 owns logging.                                                                                                                                                                                                               |
| 016–017         | Historical contract and metadata proposals                       | Review generated API and PostgreSQL metadata by current owner; neither historical design establishes rollout.                                                                                                                        |
| 018–020         | Duplicated or outdated navigation                                | Archive as historical context; roadmap and owning plan records govern execution.                                                                                                                                                     |
| 021             | Partially implemented, pending                                   | Historical local intraday confirmation evidence does not close P9-I4, which depends on P9-I1 and P8-I4.                                                                                                                              |
| 022             | Implemented, verification pending                                | `NotificationOutboxDispatcherTest` and `NotificationOutboxPostgresTest` cover bounded behavior. Retained delivery still gated.                                                                                                       |
| 023             | Superseded                                                       | Dependency-aware handoff is delivered under completed P14-I4.                                                                                                                                                                        |
| 024–026         | Deferred                                                         | P11 remains owner-gated; Polycheck and ContractKit have no executable allocation.                                                                                                                                                    |
| 027             | Deferred full scope, partial scoped implementation               | `1358256` and `6224839` introduced bounded concurrency. P15-I2 owns Indicator same-key work; P12 retains cross-worker ownership and measurements.                                                                                    |
| 028             | Duplicated planner; reusable UX on hold                          | `GraphWorkExpansion`, Backfill Calendar and request details cover part of the design. Keep P14 as topology owner and reconcile remaining UX separately.                                                                              |
| 029             | Pending, partial diagnostic foundations                          | `aa3c148` and `81bba32` add operational evidence. P13-I1 owns instrumentation, I2/I4 own dashboard and shell, I3 owns independent Data Health.                                                                                       |
| 030             | Completed through P14-I10 except superseded I6; later gates open | I10 owner package records PASS 28/28 for session scope. VSDC `ListingTimelinePostgresTest` and `ListingImportKafkaIntegrationTest` are source evidence for I11. Validate dated transfer admission and provider selection before I12. |
| 031             | Partially implemented, unscheduled                               | Offline research, versioned publication, opt-in ACB and correction replay are distinct scopes. See the MSI evidence and remaining gates.                                                                                             |
| 032             | In progress, pending and verification pending                    | `36bfe3c` replay/MACD, `85d6773` verified-version cache. Preserve P15-I1 before I2 and independent I3.                                                                                                                               |

## MSI-44 and review boundaries

- Platform `MarketStructureEodIntake` consumes accepted EOD evidence and records
  correction attempts. `MarketStructureDispatcher` isolates publication dispatch.
  Both switches default false in Platform `application.yaml`; V31 adds the pilot
  admission foundation and V32 records replay lineage. Inspect `MarketStructureEodIntakeTest`
  and `MarketStructureEodProofReaderTest` for the Platform branch coverage boundary.
- Analyzer `market_structure/publication_worker.py` reads pinned evidence and
  `publication_writer.py` publishes versioned Parquet. Historical alert replay in
  `entry_setups/backtest.py` is research evidence. It cannot replace publication
  interruption or duplicate delivery acceptance for MSI-44.
- Query Service `market_structure_source.py` and `market_structure_reader.py`
  read accepted versions and have focused API/reader tests. Console
  `QuerySectorScannerPage.tsx` consumes scanner results and `RequestDetail.tsx`
  distinguishes date progress. V31/V32, version proof and those UI observations
  must all refer to the same isolated run for end-to-end acceptance.
- Ingestor provides upstream EOD through the existing completion path. No new
  completion wire field is required by the pilot. Shared Kafka and object paths
  remain governed by their canonical docs. PostgreSQL proof and Parquet writer
  ordering remain READY-last. Broader operational activation requires a separate
  decision and evidence profile.
- PR #50 contributes documentation and shared tooling only. CI on `e269de2`
  passed Analyzer, Query, py-common, Ingestor integration, Console, contracts and
  affected-project detection. Ingestor unit, Platform and Quality Gate failed.
  PR #49 remains open for writer handoff, Requests and batching review. PR #47
  remains open, while migration governance and plans already exist on main via
  `fb106d7`. Open-PR status does not establish delivery or authorize cutover.

## Consolidation and gaps

PR #49 at `e746916` was compared against the frozen main. The four Requests
SQL diagnostics and `OutputWriteAdmission.java` match main. Calendar
`PeriodPicker.tsx` and other request presentation paths differ. Keep the
December 27 refresh and closure behavior when reviewing those changes. Plan
WRK keeps the batching proposal distinct from IND P15-I2 acceptance. PR #47
at `570ea69` has the same migration documents as main. The plan standard
differs because main contains later planning guidance.

- Keep Data Correctness fixtures with the affected scope in DAG, Indicators or
  MSI. An umbrella correctness suite lacks an approved owner and promotion gate.
- Extend P13 instrumentation for a Pipeline Benchmark. Keep P12 scaling and
  Rust Parquet Writer deferred until measured arrival, drain, RSS and write costs
  justify a change. Independent keys and same-symbol grouped writes differ.
- Dividend Intelligence needs point-in-time corporate-action evidence. Historical
  Strategy Evaluation and ETF/DCA can reuse MSI cutoff and replay concepts, with
  a separate cash-flow, costs and execution contract. Broker recommendations can
  reuse the same evaluation approach when timestamped rules exist.
- Sector Synchronization and Market Regime can build from Sector Wave/Transition
  and dated membership once coverage is demonstrated. Covered Warrants and
  Derivatives need contract/reference data and separate acceptance. Portfolio
  Intelligence needs an export boundary with Personal Hub.
- The missing design or evidence for these ideas belongs in discovery. None
  creates a schedule entry. Migration decisions remain in the migration register.
