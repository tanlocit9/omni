# Proposed reading order and release notes

Start with the [MSI pilot](MSI-pilot.md). Use the [key convention](plan-keys.md) and [direct migration rule](README.md#direct-migration-rule) for the entire conversion.

## Target structure and authorship

| Path                                               | Authoritative content                                                |
| -------------------------------------------------- | -------------------------------------------------------------------- |
| docs/README.md                                     | Navigation by task                                                   |
| docs/ROADMAP.md                                    | Now, Next, Later, Deferred and links to separate migration decisions |
| docs/BACKLOG.md                                    | Candidate ideas, value and promotion decision                        |
| docs/plans/README.md                               | Unique plan keys, title, owner, lifecycle and folder                 |
| docs/plans/KEY-slug/README.md                      | Outcome, scope and next decision                                     |
| design.md in the plan folder                       | Architecture, contracts and design decisions                         |
| increments.md in the plan folder                   | Individual scope, dependency, approval, status and evidence links    |
| verification.md and references/ in the plan folder | Test matrix, reports, experiments and playbook                       |
| docs/archive/releases/YYYY-Qn.md                   | Dated release history                                                |
| ReleaseNotes.md                                    | Recent outcomes, operator actions and quarterly index                |

Keep ADRs, migrations and technical debt in their own registers. Use milestone → plan → increment → checklist. A milestone can reference several plans and a plan can span milestones.

The existing registry governs scheduling until conversion. At cutover, move approved records into their owning plans and generate the global registry, progress and dependency views from those files. Replace existing readers, automation rules and guidance together. Include only scheduled records in the execution queue. Validate unique keys and IDs, unknown dependencies, cycles, missing gates, dropped records and stale generated output in CI. Verify deterministic regeneration. Do not maintain parallel editable status tables.

## One page for planning

Replace repeated dated status paragraphs on the roadmap landing page with a short view derived from the registry. Link to evidence rather than maintaining a second status field. Example for owner review, not a change to scheduling:

| Window             | Outcome                                                  | Exit evidence                                                                                                        |
| ------------------ | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Now                | Trust historical prices and indicators                   | P14-I11 transfer fixtures and retained verification, P15-I1 clean replay comparison, independent P15-I3 cache checks |
| Next               | Backfill safely and measure cost                         | I12 after I11, P15-I2 after parity, P5-I4 isolated smoke evidence and P13 instrumentation                            |
| Later              | Evaluate reproducible signals                            | ACB replay report, dividend event fixtures and ETF comparison with dated inputs                                      |
| Deferred           | Logging rollout, independent writer and horizontal scale | Revisit with capacity evidence and owner decision                                                                    |
| Separate decisions | Migrations, realtime, logging and writer scale           | Link each to its own owner gate and measured prerequisites                                                           |

## Consolidate before numbering

- Keep 030 as the scheduler and listing authority. Review 028 for reusable date-range UX and expansion gaps only. Preserve its narrow approved exceptions.
- Keep 027 for cross-worker ownership and 032 for indicator parity and same-symbol cost. Place a shared benchmark under P13 if it meets the need. Keep failure fixtures beside the feature they verify.
- Give 031 a short opening scope table for research, ACB pilot, broader rollout and optional wave context. Move historical prompts to linked reference material and rewrite current consumers directly.
- Share event-time replay across dividends, ETF and broker studies. Split data acquisition from strategy evaluation only when owners or acceptance criteria differ. Keep remaining research in one backlog until promoted.
- For each approved plan, lead with outcome, current boundary, next decision, dependencies and acceptance. Keep mandatory sections from the [standard](../../governance/001-implementation-plan-standard.md) and stable IDs used by tooling.

## ReleaseNotes.md preview

At the snapshot the root has 218 level-two headings, including undated sections. Suggested root content is a recent summary, operator actions and an archive index. Example condensed from the December 27–28 entries:

> **2026-12-27–28 · ACB Market Structure pilot**
>
> Scanner shows multi-session alerts. Backfill detail shows progress by trading date. Corrections replay against pinned EOD versions.
>
> **Operator action** — Opt-in only. Review V31/V32 and the evidence profile before activation. Replay requires V32. See [031](../../plans/031-market-waves-and-technical-setups.md) for switches and rollback.

### Direct conversion

1. Group dated history by quarter and retain undated evidence with its context. Rewrite links and automation directly. Remove obsolete paths and anchors.
2. Aim for 100–200 lines at the root. Include user-visible additions, changes, fixes, performance, breaking changes and operator actions. Link evidence from the plan. Keep test reruns, prompt edits and review logs out of the release summary.
3. Check the archive for missing decisions, update guidance and validate current links. Historical evidence is useful even when older layouts are retired. Do not build redirects or preserve the old format.
