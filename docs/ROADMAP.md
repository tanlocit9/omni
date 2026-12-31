# Omni roadmap

The delivery goal is trustworthy Vietnamese daily-market data, usable signals
and enough operational evidence to diagnose failures. The windows below group
outcomes. Use the [generated registry](plans/registry.md) for status, dependencies
and progress, and the owning plan for acceptance and evidence.

## Now

- Trust historical listings and dated EOD. [DAG](plans/DAG-dispatch-and-listings/README.md)
  owns VSDC history verification under DAG-11.
- Establish replay parity and verify version-aware query caching.
  [IND](plans/IND-indicators/README.md) owns IND-01 and independent IND-03.
- Verify Telegram delivery in [NOTIF](plans/NOTIF-notifications/README.md)
  and the sector pipeline in [CORE](plans/CORE-backend-stabilization/README.md).

## Next

- Use approved listing history for DAG-12. Measure same-symbol Indicator
  backfills under IND-02 after parity.
- Qualify the [single-host Compose stack](plans/DEP-portable-deployment/README.md)
  under DEP-04.
- Establish timing and throughput in [OPS](plans/OPS-operator-trust/README.md)
  before improving the dashboard and shell. OPS-03 Data Health has its own gate.

## Later

- Evaluate [MSI](plans/MSI-market-structure/README.md) replay on the isolated
  ACB scope. MSI-44 remains a proposal. Broader rollout requires owner approval.
- Qualify [discovery candidates](BACKLOG.md) with dated inputs and acceptance
  before requesting a delivery increment.

## Deferred

- [INTRA](plans/INTRA-intraday/README.md) is paused by owner decision. Resume
  provider verification or signal confirmation only after explicit reactivation.

- [TICK](plans/TICK-realtime/README.md), [LOG](plans/LOG-polyglot-logging/README.md)
  and [WRK](plans/WRK-worker-throughput/README.md) retain provider, approval and
  capacity gates. A separate writer and broad horizontal scale need measurements.
- [BFL](plans/BFL-backfill-ux/README.md) remains on hold. Reuse the graph and
  Calendar for approved date-range UX work.
- [Technical debt](technical-debt/README.md) tracks bounded correctness fixes.
  [Migration plans](migrations/README.md) govern retained transitions.

## Canonical hierarchy

Milestone → plan → increment → checklist. Each increment belongs to one
[plan](plans/README.md). Checklists share its ID and verification gate.

## Selection summary

Apply the [selection rules](governance/automation-rules.md#selection-rules).
The registry provides status, dependencies and module ownership. The planning
windows do not confer execution authority.

Preserve the [approved MVP tie order](archive/reviews/legacy-increment-registry.md#active-mvp-priority-order)
when otherwise eligible candidates share a priority. Check current locks,
dependencies and owner gates against the generated view before selection.

## Codex execution entry point

Start with [automation rules](governance/automation-rules.md) and
[cross-phase completion rules](governance/cross-phase-rules.md). Report the run
using the [daily report template](governance/templates/daily-report.md).

## Deferred follow-ups

See [Deferred](#deferred) and the [backlog](BACKLOG.md) for owner-gated work.
