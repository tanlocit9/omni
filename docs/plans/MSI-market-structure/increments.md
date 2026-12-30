# MSI checkpoints

## V3 work item cross-reference

Checkpoints MSI-01 through MSI-50 preserve the identities of the December proposal. Evidence maturity below refers to the bounded scope and does not assign an execution state. All rows remain proposals and are excluded from the generated execution registry. OW follow-ups and earlier labels are provenance in the [historical execution playbook](references/execution-playbook.md).

| Checkpoint | Scope                                   | Evidence maturity    | Bounded action or acceptance                                                                                         |
| ---------- | --------------------------------------- | -------------------- | -------------------------------------------------------------------------------------------------------------------- |
| MSI-01     | Baseline reconciliation                 | Reference            | Repeat against the approved start SHA and distinguish main, PR-only source and observed runtime.                     |
| MSI-02     | Agent Runner tooling                    | Deferred             | Optional benchmark and gateway evaluation stay outside implementation.                                               |
| MSI-03     | Offline research input contract         | Fixture evidence     | Freeze price units, adjusted/raw bases and cutoff-bound inputs.                                                      |
| MSI-04     | Offline EOD adapter                     | Fixture evidence     | Verify the exact date and immutable version; reuse Indicator inputs only when units and basis match.                 |
| MSI-05     | Calendar and listing adapter            | Fixture evidence     | Use dated calendar states and listing identity; historical EOD admission stays P14-I12.                              |
| MSI-06     | Synthetic fixtures                      | Fixture evidence     | Represent transfers, missing dates, closures, observation cutoffs and zero-volume sessions.                          |
| MSI-07     | Coverage qualification                  | Partial evidence     | Separate latest-vintage replay and original availability; keep P14-I11/I12 and TD-019 scopes distinct.               |
| MSI-08     | Offline runner integration              | Fixture evidence     | Use a digested manifest and reproducible run ID for pinned inputs.                                                   |
| MSI-09     | Volatility                              | Fixture evidence     | Validate ATR warm-up, missing data, inclusive extrema and ratio units; keep replay and grouped writes in Indicators. |
| MSI-10     | Trailing extremum candidate             | Fixture evidence     | Record confirmation delay and reject unavailable history.                                                            |
| MSI-11     | Symmetric pivot candidate               | Fixture evidence     | Record bounded right-window confirmation and tie behavior.                                                           |
| MSI-12     | ATR ZigZag candidate                    | Fixture evidence     | Track provisional and confirmed swings without future leakage.                                                       |
| MSI-13     | Swing comparison and selection          | Fixture evidence     | Compare the three candidates on identical inputs and report prefix invariance and delay.                             |
| MSI-14     | Price zones                             | Fixture evidence     | Establish deterministic confirmed clustering, bounded width, zone age and independent touches.                       |
| MSI-15     | Structure classification                | Fixture evidence     | Preserve HH/HL, LH/LL, break versus reversal and unknown categories.                                                 |
| MSI-16     | Structure snapshot                      | Fixture evidence     | Bind zone-aware state and exact inputs to the cutoff.                                                                |
| MSI-17     | Offline Research Lab                    | Optional             | A replay fixture exists; the broader comparative Lab lifecycle remains a proposal.                                   |
| MSI-18     | Setup and outcome contracts             | Fixture evidence     | Separate issuance from future outcomes and freeze lineage, cutoffs, units and barriers.                              |
| MSI-19     | Support rebound rule                    | Fixture evidence     | Use a deterministic support rule with frozen entry, target and invalidation semantics.                               |
| MSI-20     | First-touch outcomes                    | Fixture evidence     | Observe exact T+1 through T+X sessions; report ambiguity and incomplete outcomes explicitly.                         |
| MSI-21     | Execution simulation                    | Deferred             | Require dated fills, costs, price limits, liquidity and settlement if separately scoped.                             |
| MSI-22     | Structured report                       | Fixture evidence     | Keep deterministic reasons, evidence state and versioned values.                                                     |
| MSI-23     | Report preview                          | Fixture evidence     | Check deterministic escaped text; owned Telegram delivery stays separately deferred.                                 |
| MSI-24     | Offline chart                           | Prototype evidence   | Display scope, cutoff, units, frozen levels and accessible data.                                                     |
| MSI-25     | Offline scanner                         | Prototype evidence   | Verify fixture sorting and missing/stale labels; retain approved universe boundaries.                                |
| MSI-26     | Research benchmark                      | Fixture evidence     | Compare synthetic first-touch cases; require chronological holdout and calibration for historical or model claims.   |
| MSI-27     | Offline pipeline integration            | Fixture evidence     | Prove input-to-output causal replay on agreed fixtures; optional prototypes follow their own gates.                  |
| MSI-28     | Publication decision                    | Owner gate           | Freeze scope and validate inputs before approving rollout or schema changes.                                         |
| MSI-29     | Scanner and chart contracts             | Local pilot evidence | Review accepted, valid-empty, missing and pinned response semantics.                                                 |
| MSI-30     | Dataset serialization and scoped writer | Local pilot evidence | Bind the exact listing/session, immutable bytes and admitted proof coordinates.                                      |
| MSI-31     | Analyzer command and completion         | Local pilot evidence | Validate exact current/prior bindings and reuse existing registered completion.                                      |
| MSI-32     | Platform cutoff admission               | Local pilot evidence | Prove both bounded EOD windows, eligible listing and calendar, and dependency-first enrollment.                      |
| MSI-33     | Proof and dispatch integration          | Local pilot evidence | Keep PostgreSQL READY last, fence the dedicated dispatcher, and verify prior versions after failure.                 |
| MSI-34     | Query exact-version reader              | Local pilot evidence | Resolve accepted data coordinates and fail on missing bytes or mismatched versions.                                  |
| MSI-35     | Scanner and chart API                   | Local pilot evidence | Keep API semantics, access and version pins scoped to the ACB source.                                                |
| MSI-36     | Console contract adapter                | Prototype evidence   | Handle accepted, stale, partial and insufficient data without guessing views.                                        |
| MSI-37     | Chart presentation                      | Prototype evidence   | Verify pinned cutoff, price basis and accessible rendering; broader history remains gated.                           |
| MSI-38     | Scanner presentation                    | Local pilot evidence | Show ACB episodes with incomplete history and exact session evidence.                                                |
| MSI-39     | Replay and report integration           | Partial evidence     | Independent historical backtest and preview exist; general API-backed Research Lab remains open.                     |
| MSI-40     | Runtime integration                     | Local pilot evidence | Review matching flags and images, evidence profile and isolation before activation.                                  |
| MSI-41     | Isolated deployment harness             | Open                 | Extend the existing Compose qualification fixture for ACB and V31/V32 rather than duplicating it.                    |
| MSI-42     | End-to-end publication acceptance       | Open                 | Follow one exact version from admitted EOD to worker proof, READY and reader output.                                 |
| MSI-43     | Failure and concurrency acceptance      | Open                 | Exercise interruption, duplicate delivery and retry while preserving prior accepted data.                            |
| MSI-44     | Historical correction replay acceptance | Partial evidence     | Follow an accepted correction through replay and replacement READY on a matched isolated stack.                      |
| MSI-45     | Console acceptance                      | Open                 | Verify browser replay, accessibility and responsive behavior against qualified versions.                             |
| MSI-46     | Pilot observations                      | Open                 | Capture original-price evidence and observations against a qualified target.                                         |
| MSI-47     | Pilot performance                       | Open                 | Measure dispatcher isolation and resource budgets with existing telemetry.                                           |
| MSI-48     | Rollout and rollback                    | Owner gate           | Record matched image and flag rollback, additive tables, and audit recovery.                                         |
| MSI-49     | Documentation and operations closeout   | Open                 | Reconcile runtime, contracts and operator evidence against the approved scope.                                       |
| MSI-50     | Owner acceptance                        | Owner gate           | Require applicable evidence and separate deployment, provider and expansion decisions.                               |

The [experiment record](references/experiments.md) gives detail for MSI-03 through MSI-27. The [design](design.md#msi-29-scanner-and-chart-read-contract) records the read, admission, writer and presentation boundaries. The [verification record](verification.md) is the evidence authority.

## MSI-44 · Historical correction replay acceptance

The bounded outcome is a reproducible ACB result for an accepted corrected EOD session. The replay must bind the corrected attempt and all frozen cutoff inputs, preserve unaffected windows, and expose the replacement only after READY. Use the [acceptance cases and source matrix](verification.md#msi-44-acceptance-cases). Verify the isolated publication and reader boundary before recording a rollout conclusion. P14-I12 and TD-019 cover related work without becoming implicit execution prerequisites for the isolated fixture.

### Implementation dependencies (proposed)

This groups the principal MSI checkpoints for review. Use the v3 checkpoint
catalog and the cross-reference above for exact dependencies, scope and gates.

```mermaid
flowchart TD
 A["MSI-01 Baseline"] --> B["MSI-03–06, MSI-08 Offline foundation"]
 A --> V["MSI-07 Synthetic coverage audit"]
 A --> VH["Historical operational EOD evidence"]
 B --> C["MSI-09–13 Volatility and swing selection"]
 C --> D["MSI-14–16 Zones and structure"]
 C --> R["MSI-17 Offline Lab"]
 D --> E["MSI-18–19 Setup contract and detection"]
 E --> F["MSI-20 First-touch evaluation"]
 F --> H["MSI-26–27 Research evidence and integration"]
 V --> H
 F -.-> G["MSI-21 Optional execution simulation"]
 E -.-> Q["MSI-22–23 Optional report and preview"]
 D -.-> T["MSI-24–25 Offline UI prototypes"]
 D -.-> ES["Offline early-alert contract"]
 ES --> EA["Support and resistance alert core"]
 ES --> EC["MA, Ichimoku and volume context"]
 ES --> ET["Conditional sessions-to-zone estimate"]
 ES --> EV["Replay UI with fixture inputs"]
 EA --> ER["Early-alert replay and end-to-end checks"]
 EC --> ER
 ET --> ER
 EV --> ER
 EC -.-> EP["Historical probability validation"]
 VH -.-> EP
 VH --> HP["Historical operational reconstruction"]
 ER --> HP
 H --> LV["Bounded latest-vintage EOD backtest"]
 LV --> I{"MSI-28 Owner publication decision"}
 I --> J["MSI-29 Shared contract freeze"]
 J --> K["MSI-30–33 Publication and admission"]
 J --> L["MSI-34–39 Query and Console"]
 K --> M["MSI-40–47 Dispatcher integration and runtime verification"]
 L --> M
 M --> N["MSI-48–50 Rollback, audit and owner review"]
```

Solid arrows show the principal sequence and dashed edges show optional
deliverables. Optional evidence joins the relevant gate when included in
the owner-approved scope. Telegram delivery remains separately gated.
