# MSI verification

## Verification

The document migration reviews existing implementation and preserves its evidence scope. It does not establish broader production activation or owner attestation. Below are the recorded historical evidence, the scoped pilot acceptance matrix and the original research verification method.

## Acceptance Criteria

- Preserve exact listing, business date, current/prior EOD attempts, correction attempt, and immutable versions across admission, Analyzer and Query.
- Retain the previous accepted version until replacement READY. Preserve unaffected sessions, make duplicate or restarted work idempotent, and keep past decisions unchanged when subsequent data was unavailable at their cutoff.
- Require original observations for original-vintage claims. Report reconstructed and latest-vintage evidence under their own scopes.
- Verify the complete matched, isolated chain and cover applicable failure, recovery, concurrency and operator controls before widening scope. Apply the minimum 80% line and branch coverage requirements to critical components when claiming increment acceptance.
- The [optional wave research](references/research.md#acceptance-criteria) retains its own acceptance requirements.

## MSI-44 acceptance cases

| Case                        | Acceptance to verify                                                                                       | Evidence to capture                                                                                 |
| --------------------------- | ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Accepted EOD correction     | Replay only affected admitted windows and resolve the accepted corrected version in Query and Console.     | Correction attempt, exact dates, before/after lineage and UI evidence.                              |
| Duplicate or restarted work | Reuse one frozen attempt set and one logical result. No READY without committed proof.                     | Outbox claim, attempts, proof transaction and committed offset.                                     |
| Future or unobserved bars   | Inputs unavailable at cutoff cannot change the original decision. Reconstructed inputs must be identified. | Input pin list, observation receipts and prefix-invariance comparison.                              |
| Interrupted publication     | Previous accepted bytes remain readable until replacement proof succeeds.                                  | Proof timeline, Kafka completion, immutable coordinates and reader response before and after retry. |
| Dispatcher isolation        | Blocked pilot admission and Kafka failures preserve independent progress for EOD, Indicators and Signals.  | Per-instance claims, retry latency, lock and named thread measurements.                             |

## MSI-44 source trace

Baseline inspected at local merge 25eddf4; runtime source comes from main d0c7e4c. The graph identified the intake entry points. Source and configuration corroborate the links across processes.

| Surface                      | Reviewed path or behavior                                                                                                                                                                                                                                                                                                                         | Existing evidence and boundary                                                                                                                                                                                      |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform                     | [MarketStructureEodIntake](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/work/MarketStructureEodIntake.java) observes accepted EOD and freezes replacement input pins; [MarketStructureDispatcher](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/MarketStructureDispatcher.java) isolates dispatch. | [GraphWorkRequestsPostgresTest](../../../apps/core/src/test/java/com/omni/platform/GraphWorkRequestsPostgresTest.java) asserts duplicate handling, correction proof and admission with simulated worker completion. |
| Ingestor and contracts       | Existing EOD completion path supplies the upstream input. The internal VersionedEodReady event is post-commit; no new EOD completion wire field is required for the pilot.                                                                                                                                                                        | ACB original-vintage observations require qualified input evidence.                                                                                                                                                 |
| Analyzer and Parquet         | [Publication worker](../../../apps/analyzer/app/market_structure/publication_worker.py) validates pins and corrected trading dates. [Writer](../../../apps/analyzer/app/market_structure/publication_writer.py) stages immutable bytes.                                                                                                           | Independent fixtures check publication paths. [Offline backtest](../../../apps/analyzer/app/entry_setups/backtest.py) provides replay research within its own evidence boundary.                                    |
| PostgreSQL and storage       | V31 adds admission and observations. [V32](../../../database/migrations/V32__market_structure_eod_replays.sql) records replay. Prior accepted bytes remain available through the READY-last contract.                                                                                                                                             | Isolated Platform replay admission is distinct from full write/read orchestration on the same run.                                                                                                                  |
| Query Service                | [Pinned reader](../../../apps/query-service/app/market_structure_reader.py) resolves an accepted proof and its EOD source history.                                                                                                                                                                                                                | [Reader tests](../../../apps/query-service/tests/test_market_structure_reader.py) exercise known accepted inputs and version rejection independently.                                                               |
| Console                      | [Scanner](../../../apps/omni-console/src/market-structure/QuerySectorScannerPage.tsx) renders alert episodes, and Requests renders dated progress.                                                                                                                                                                                                | Fixture view tests provide presentation evidence rather than retained rollout evidence.                                                                                                                             |
| Configuration and operations | Platform admission/dispatch flags, Analyzer Kafka and Query ACB flags default disabled. Profile, matching images, separate migration approval and rollback remain prerequisites.                                                                                                                                                                  | This split does not execute retained replay, migrate data or activate services.                                                                                                                                     |

## Migration-time component checks

The agent-run `ROADMAP-MSI-PILOT` record passed 4/4 on runtime source from
`d0c7e4c`. These independent checks exercise portions of the acceptance cases
without asserting that the services ran together.

| Target               | Executed scope                                                                   | Result and attributable coverage                                                                                                          |
| -------------------- | -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `platform:test`      | `MarketStructureEodIntakeTest` unit cases with the on-disk Gradle cache          | 12 passed. Intake class line coverage 14/160 and branch coverage 6/100 in this run. The dedicated dispatcher was outside this unit scope. |
| `analyzer:test`      | `-k 'ms_publication or ms_backtest'` and a workspace-owned pytest temp directory | 72 passed. Publication worker 100% line and branch, writer 94.51% line and 90% branch, EOD resolver 98.15% line and 94.44% branch.        |
| `query-service:test` | `-k market_structure` and a workspace-owned pytest temp directory                | 74 passed. Covers source/reader pin, API and contract fixtures; component coverage was not instrumented in this run.                      |
| `omni-console:test`  | Full Vitest suite, including Scanner, pinned chart and request detail            | 227 passed. Component coverage and a browser/stack run remain open.                                                                       |

`ROADMAP-MSI-POSTGRES` separately passed 1/1 using the `platform:test` target
and a disposable PostgreSQL Testcontainers instance. Three cases passed: both
variants of `acbReadyReceiptsAdmitExactlyOneVersionedMarketStructureOutbox`
and `versionedEodReadyReachesListenerOnlyAfterCommitAndOnlyOnceOnReplay`.
The integrated test exercises correction intake and publication admission with
simulated worker completion. This run measured Intake coverage of 154/160 lines
and 78/100 branches. It did not exercise the dispatcher class. The first attempt
could not reach Docker's default Windows pipe; the successful rerun used the
active local Docker Desktop context explicitly.

The matched end-to-end run, original-vintage evidence, complete critical coverage,
runtime activation and owner acceptance remain open. The required gate for any
later completion claim remains the full
[verification policy](../../../AGENTS.md#blast-radius-and-coverage-verification).

### Local evidence and remaining gates

The offline research checkpoints and fixture integrations are locally
verified to their recorded scopes. The roadmap registry still treats MSI IDs
as proposed checkpoints. Local implementation does not authorize the live
Market Structure scheduler, production data publication or rollout.

- **MSI-07 and MSI-28 bounded EOD backtest.** Use the system CW TCBS group
  and one immutable adjusted EOD version per symbol. Freeze the versions,
  byte digests, calendar, rule, 60 warm-up sessions, 20 entry sessions and
  five follow-up sessions. Use only bars through each entry cutoff and keep
  the inclusive 0.5 ATR14 baseline. Follow-up bars are used for scoring.
  Report hits on the issue candle separately from hits on later sessions,
  with completed no-touch horizons, censoring and unavailable inputs.
  [The Analyzer CLI](../../../apps/analyzer/README.md#pinned-eod-backtest)
  replays the current vintage from local files independently of Backfill.
  The December 27 read-only Omni run pinned the READY EOD version of each
  of the 20 symbols for December 25. It evaluated 400 symbol-sessions with
  no unavailable input sessions. The 71 episodes included 44 same-session
  contacts, 21 later touches and six completed no-touch horizons. Reusing
  the verified fixture across cutoffs produced identical JSON on rerun.
- **Historical operational reconstruction.** Reconstructing the exact
  prices available to Omni when a past alert fired needs the original
  adjusted versions and receipts. The December 23 evidence showed no
  same-day immutable READY in the audited scope. Keep this as a separate gate
  for operational timing claims. Latest-vintage backtests do not establish
  those claims.
- **MSI-30–40 local ACB integration.** An isolated PostgreSQL test applies V31,
  proves that missing prior EOD leaves MS waiting, verifies that repeated
  admission yields one outbox command with two approvals, and promotes a
  simulated worker completion to READY. The Analyzer and Query suites verify
  their command, exact reads and completion or pin contracts independently.
  These checks do not run all services together. The retained stack still needs
  reviewed ACB listing evidence, original EOD observations for the two cutoffs,
  and explicit approval for migration and activation. Historical chart lookup
  and the Research Lab Backtest lifecycle remain outside this local pilot.
- **Backfill operations.** The fixed TCBS scope is selectable in Backfill and
  Calendar. The separate Request Detail page lists failed and blocked members,
  their recorded reason codes, direct dependencies and exact-date input
  evidence where available. These operational checks cover existing Backfill
  jobs. They do not establish Market Structure publication or READY. See the
  [group scope](../../references/009-indicators-backfill.md#system-group-scope) and
  [request detail contract](../../references/014-atomic-request-polling.md#api).
- **MSI-40–50 runtime and closeout.** After input qualification and explicit
  runtime approval, verify one listing through EOD, Analyzer publication,
  PostgreSQL proof, READY, Query and Console. Use the existing Compose harness
  for failure, replay and rollback. Record pilot and rollout evidence against
  the selected target and applicable owner gates.

### Research verification and acceptance

Compare trailing-low rebound and unconditional matched-horizon baselines. Report
eligible, issued, resolved, pending, missing, ambiguous and no-fill counts with
explicit denominators; stratify liquidity and market regime. Use chronological
train/validation/holdout, purge overlapping outcome windows, point-in-time universe
and delisted names where available. Report uncertainty and cost sensitivity.
Probability models must improve held-out calibration versus empirical baseline.

Fixtures: monotonic up/down, equal highs/lows, double bottom, noisy range, gaps,
corporate actions, listing transfer, missing EOD, suspension, zero volume, warm-up,
overlapping zones, exact T+1/T+X, late confirmation, double touch, no-fill,
settlement restriction and corrected inputs. Prefix invariance: appending future
bars cannot change facts available at earlier cutoff for identical input versions.
Map critical functions to executed tests; minimum 80% line and branch coverage.
Inspect declared Nx targets then run analyzer test/lint/coverage; record check_result
evidence, graph impact/change detection and document audit. See the
[local evidence and remaining gates](#local-evidence-and-remaining-gates)
for verified fixture scope and the outstanding historical and runtime checks.
