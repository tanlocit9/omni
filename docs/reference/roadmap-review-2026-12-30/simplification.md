# Proposed reading order and release notes

Decision draft only. Keep canonical files and automation stable during reconciliation.

## One page for planning

Replace repeated dated status paragraphs on the roadmap landing page with a short view derived from the registry. Link to evidence rather than maintaining a second status field. Example for owner review, not a change to scheduling:

| Window | Outcome | Exit evidence |
| --- | --- | --- |
| Now | Trust historical prices and indicators | P14-I11 transfer fixtures and retained verification, P15-I1 clean replay comparison, independent P15-I3 cache checks |
| Next | Backfill safely and measure cost | I12 after I11, P15-I2 after parity, P5-I4 isolated smoke evidence and P13 instrumentation |
| Later | Evaluate reproducible signals | ACB replay report, dividend event fixtures and ETF comparison with dated inputs |
| Separate decisions | Migrations, realtime, logging and writer scale | Link each to its own owner gate and measured prerequisites |

## Consolidate before numbering

- Keep 030 as the scheduler and listing authority. Review 028 for reusable date-range UX and expansion gaps only. Preserve its narrow approved exceptions.
- Keep 027 for cross-worker ownership and 032 for indicator parity and same-symbol cost. Place a shared benchmark under P13 if it meets the need. Keep failure fixtures beside the feature they verify.
- Give 031 a short opening scope table for research, ACB pilot, broader rollout and optional wave context. Move historical prompts to linked reference material after checking anchors.
- Share event-time replay across dividends, ETF and broker studies. Split data acquisition from strategy evaluation only when owners or acceptance criteria differ. Keep remaining research in one backlog until promoted.
- For each approved plan, lead with outcome, current boundary, next decision, dependencies and acceptance. Keep mandatory sections from the [standard](../../governance/001-implementation-plan-standard.md) and stable IDs used by tooling.

## ReleaseNotes.md preview

At the snapshot the root has 218 level-two headings, including undated sections. Suggested root content is a recent summary, operator actions and an archive index. Example condensed from the December 27–28 entries:

> **2026-12-27–28 · ACB Market Structure pilot**
>
> Scanner shows multi-session alerts. Backfill detail shows progress by trading date. Corrections replay against pinned EOD versions.
>
> **Operator action** — Opt-in only. Review V31/V32 and the evidence profile before activation. Replay requires V32. See [031](../../plans/031-market-waves-and-technical-setups.md) for switches and rollback.

### Safe conversion after review

1. Inventory inbound links, generated heading IDs, duplicate headings, automation readers and any owner evidence. Record old location → new location.
2. Preserve the original entries in a verbatim snapshot first. Group later history by quarter. Keep undated entries in original context. Repair relative links in navigable copies.
3. Keep a short root summary for the latest releases with links to evidence, compatibility changes, migrations, rollback and unresolved gates. Retain legacy anchors or update every consumer.
4. Compare original entries against the archive, test links and tooling, and review a rendered preview. Change guidance together with the layout. Keep this conversion in a separate diff so the archive can be reviewed independently.
