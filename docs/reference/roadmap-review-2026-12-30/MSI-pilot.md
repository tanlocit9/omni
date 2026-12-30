# MSI pilot · Market Structure and Entry Intelligence

Use [Plan 031](../../plans/031-market-waves-and-technical-setups.md) as the first conversion. This is a worked example for the local agent. It neither schedules MSI-44 nor attests a test. Follow the [direct migration rule](README.md#direct-migration-rule) and [key convention](plan-keys.md).

## Split the plan by reader task

Target folder is `docs/plans/MSI-market-structure/`. Move each decision to one destination. Update current links, templates, prompt paths and automation together. Remove the old monolith on conversion.

| Destination                      | Content to move from 031                                                                                            |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| README.md                        | Outcome, milestones, ACB scope, exclusions, next decision, document links                                           |
| design.md                        | Point-in-time inputs, cutoff and calendar, volatility, swings, zones, setups, publication, flags, V31/V32, rollback |
| increments.md                    | MSI checkpoint inventory, dependency edges, bounded tasks, criteria, state and evidence links                       |
| verification.md                  | Offline fixtures, validation methods, E2E, failure matrix, dated pilot evidence and unresolved gates                |
| references/research.md           | Optional wave context, hypotheses and outcomes versus input features                                                |
| references/experiments.md        | Algorithm comparisons, benchmark conditions, decisions and limitations                                              |
| references/execution-playbook.md | Local execution prompts and handoffs rewritten around MSI IDs                                                       |

## README.md sample

**Outcome** — Evaluate setups using only evidence known at the analysis cutoff.

**Boundary** — Offline research and an opt-in HOSE ACB pilot exist at the baseline. Broader publication, full-market rollout and automated trading are outside this pilot. Market Wave remains optional.

**Next decision** — Review historical correction evidence before expanding coverage. Read the increment and verification records for current results.

## design.md sample

Platform admits an eligible EOD version with dated calendar and price evidence. The dedicated dispatcher sends bounded work to Analyzer. Analyzer pins its inputs and publishes versioned results. Query reads accepted output. Console distinguishes alert episodes from per-session progress.

An accepted EOD correction can invalidate prior observations. Inspect the replay audit, lineage, original-price basis and exact version used by each reader. P14-I12 owns historical listing expansion. TD-019 owns the wider recomputation policy.

## increments.md sample

| Checkpoint            | Scope                        | Local review action                                                           |
| --------------------- | ---------------------------- | ----------------------------------------------------------------------------- |
| MSI-09                | Volatility                   | Compare with P15-I1 and isolate the new feature                               |
| MSI-14                | Price zones                  | Check deterministic clustering and independent touches                        |
| MSI-28 through MSI-39 | Publication and consumers    | Split contract, writer, admission, Query and Console decisions by existing ID |
| MSI-40 through MSI-43 | Integration and acceptance   | Identify the pinned stack and versioned read evidence                         |
| MSI-44                | Correction replay acceptance | Run the cases below against isolated fixtures                                 |
| MSI-45 through MSI-50 | UI, pilot and closeout       | Separate browser evidence, performance and rollout decisions                  |

This excerpt groups checkpoints for readability. Reconcile every existing MSI ID individually, including omitted research checkpoints. Do not turn a range into one schedulable item.

### MSI-44 · Historical correction replay acceptance

- Record kind — proposal checkpoint pending reconciliation with the authoritative registry.
- Outcome — a corrected ACB session produces reproducible results from the intended EOD version.
- Inputs to verify — accepted EOD versions, affected windows, publication proof and replay audit. Treat TD-019 and P14-I12 as related scopes, not automatic prerequisites.
- Owners to inspect — Platform admission, Analyzer replay, Query reader and Console presentation.
- Evidence — link the exact source SHA, fixture, executed command, result and remaining gates. Record scheduling status only from the approved registry.

## verification.md sample

| Case                            | Acceptance condition                                                     | Evidence to capture                           |
| ------------------------------- | ------------------------------------------------------------------------ | --------------------------------------------- |
| Correct one dated EOD input     | Only affected windows replay. Readers see the accepted corrected version | Before/after lineage and affected dates       |
| Duplicate completion or restart | One logical result survives replay. No premature READY                   | Attempt IDs, proof and committed offset       |
| Newer data beyond cutoff        | Future rows cannot change the historical decision                        | Pinned input list and clean replay comparison |
| Interrupted publication         | Previous accepted result remains readable until replacement commits      | Reader response and proof timeline            |

**Data warning example** — Replaying retained ACB corrections may change stored results and derived alerts. Identify affected dates and versions, compare isolated before/after results and document recovery before touching retained records. Moving these Markdown sections alone requires no warning.

## Roadmap and release trace

- Roadmap example — Now · MSI · assess ACB correction replay · MSI-44.
- Release example from December 27–28 — [MSI] Scanner shows alert episodes and Backfill shows per-session progress. Replay uses pinned EOD versions. Activation requires the reviewed evidence profile and V31/V32.
- Use MSI-44 in release history only when delivery evidence confirms attribution. The example does not claim acceptance.

## Pilot completion

Check every source section has a destination, every current reference resolves, every approved increment retains its scope and gates, and proposals stay outside the execution queue. Compare generated records with the approved inventory. Review the condensed release entry against its evidence. Remove superseded readers and paths in the same change.
