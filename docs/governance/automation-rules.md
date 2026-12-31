# Roadmap Automation Rules

These rules apply only to explicitly requested roadmap execution or scheduled
roadmap automation; they are not the default workflow for ordinary local tasks.
They make the roadmap executable by a scheduled Codex agent without granting
authority to merge, weaken quality gates, or make material product decisions.

During roadmap execution, establish branch, HEAD, pull-request, and worktree state
once, cache that baseline for the current run, and reuse it until an operation or
external change can invalidate it. Reconcile again only before branch creation,
commit, push, pull-request updates, CI evidence capture, or final reporting. Any
persistent cache must be ignored, advisory, and validated against Git at those
boundaries.

## Source of truth

- [Migration plans](../migrations/README.md) own retained-state transitions,
  not increment scheduling. Never select or execute a migration, retained
  cutover, recovery or decommission through roadmap automation alone.

- [Roadmap](../ROADMAP.md) groups outcomes and [backlog](../BACKLOG.md) holds
  proposals. The [catalog](../plans/README.md) reserves plan keys.
- The owning plan's `increments.md` owns status, scope references, dependencies,
  module ownership and delivery metadata.
- The [generated registry](../plans/registry.md) is the global execution view.
  [Cross-phase completion rules](cross-phase-rules.md) govern acceptance.

Current source and verified behavior take precedence when recording factual baseline. Do not silently override an agreed architecture decision; mark the contradiction as an owner decision.

## Base branch and reconciliation

- Use `main` as the canonical planning baseline and integration branch.
- Create increment branches from the latest successful `main` commit after reconciling open branches and pull requests.
- Never depend on a temporary planning branch after its pull request has merged or the branch has been deleted.
- Re-read the registry after every merge before selecting new work.

## Increment lifecycle metadata

Use the scheduled table columns in the owning plan. The `blocks` column in the
global view is derived from `depends_on`.

<!-- prettier-ignore -->
| id | title | status | priority | depends_on | owned_modules | execution_mode | requires_owner_decision | pr | last_verified_commit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

Run `nx run omni:roadmap` after edits, then `nx run omni:roadmap-check`.
CI also passes `--retain-from <base commit SHA>` to the check so that
regenerating the view cannot hide a removed or renamed ID. For historical Git baselines only, the check translates the original IDs
using the frozen ranges in [the generator](../../tools/roadmap.cjs). Current
records and dependencies use only catalog keys. Keep a
superseded row with its original ID. Use `null` for absent Git evidence. Keep proposal tables outside the scheduled
metadata and record acceptance and evidence next to the owning plan.

Apply the [delivery identifier convention](001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans).
Only registry rows are eligible for selection. A proposal using an
`MSI-*` ID becomes eligible through the same approval, status and dependency
checks as any other increment. `OW-*` and `TD-*` references link to
delivery rows and carry no execution authority on their own.

Allowed status values:

| Status                 | Meaning                                                                                                                               |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `pending`              | Known work, but dependencies are not complete or readiness has not been verified.                                                     |
| `ready`                | Dependencies are completed, no owner decision blocks implementation, and acceptance criteria are objective.                           |
| `in_progress`          | Implementation work is actively owned; branch or pull-request metadata is optional traceability rather than the semantic owner.       |
| `blocked`              | Work cannot proceed without owner input, external access, or resolved contradiction.                                                  |
| `verification_pending` | Implementation exists, but blast-radius reconciliation, attributable coverage, required checks, or acceptance evidence is incomplete. |
| `completed`            | Acceptance criteria, blast-radius review, attributable coverage, required checks, docs, and applicable runtime evidence are recorded. |
| `superseded`           | Replaced by another increment or plan with a recorded reason.                                                                         |

Allowed execution modes:

| Mode                | Meaning                                                                                           |
| ------------------- | ------------------------------------------------------------------------------------------------- |
| `autonomous`        | Agent may implement within documented architecture.                                               |
| `approval_required` | Owner must approve a proposed decision before implementation.                                     |
| `manual`            | Requires credentials, production access, destructive operations, or work outside agent authority. |

## Selection rules

The active MVP boundary is the existing daily/EOD pipeline, usable Telegram operational and signal notifications, and basic operator controls. Work marked `superseded` by the 2026-09-05 MVP audit is tracked in [`docs/technical-debt/004-post-mvp-roadmap-work.md`](../technical-debt/004-post-mvp-roadmap-work.md) and cannot be selected without a new owner decision. Correctness, data-loss, credential, and unsafe-operation defects remain eligible MVP work even when related hardening is deferred.

1. Continue an `in_progress` increment with an identified implementation owner and bounded scope.
2. Continue a `verification_pending` increment whose implementation exists but impact, coverage, required checks, or acceptance evidence is incomplete.
3. Otherwise select the highest-priority `ready` increment whose dependencies are `completed`.
4. Prefer correctness, CI, test infrastructure, contracts, and data integrity before UI or analytical features.
5. If priority is equal, use any explicit order recorded by the roadmap. For ties within a plan, choose the lowest sequence. Across plans, use generated registry order. Converted records retain their original order, followed by new records sorted by key and sequence.
6. Never select `blocked`, `approval_required`, `manual`, `superseded`, or dependency-incomplete work.
7. Exclude deferred and on-hold plans in the [catalog](../plans/README.md) from selection and module locks. Preserve their evidence and dependencies. Reactivation requires owner approval.
8. Treat increments touching the same owned module as conflicting unless the roadmap explicitly proves isolation.

## Readiness propagation

After completing or reconciling an increment, evaluate every direct dependent currently marked `pending`.

Promote a dependent to `ready` only when:

- every increment in `depends_on` is `completed`;
- `execution_mode` is `autonomous`;
- `requires_owner_decision` is `false`;
- objective acceptance criteria and verification commands exist;
- no active plan with an `in_progress` or `verification_pending` increment conflicts with its owned modules.

Do not promote approval-required or manual work. Record every status promotion in the owning increment table and regenerate the view. Update [ReleaseNotes.md](../../ReleaseNotes.md) for delivered changes and operator actions.

## Branch and pull request traceability

When Git delivery is used, prefer one branch and one draft pull request per increment. Branches, commits, and pull requests identify delivery history; they do not prove behavioral coverage and are not required to establish semantic completion unless the increment explicitly includes a Git/CI delivery acceptance criterion.

Branch format:

```text
codex/<increment-id>-<short-slug>
```

Examples:

```text
codex/MSI-44-correction-replay
codex/DIV-03-historical-dividends
```

Rules:

- Search the current branch list and open local/remote PR metadata once during
  reconciliation; repeat it only if the cached baseline may be stale or before
  creating a branch.
- Continue an existing draft PR when it owns the selected increment.
- Do not create multiple PRs for the same increment.
- Do not mix unrelated increments in one PR.
- Do not merge to `main` automatically.
- Record the PR URL and current head commit in increment metadata when they exist; otherwise leave them `null` without treating that absence as a coverage failure.
- Keep the PR draft until acceptance criteria and its configured CI checks pass.

## Implementation, impact, coverage, and CI repair loop

For each scheduled run:

1. Reconcile the selected increment with the latest source state once and cache the result for the run.
2. Implement only its documented scope.
3. Run code-review-graph impact analysis on implemented source files, then reconcile Platform, Analyzer, Ingestor, Query Service, Console, shared contracts/libraries, persistence, configuration, tests, and operations against canonical documentation. Record impacts or concrete no-impact reasons.
4. Build an impact-to-test matrix mapping each changed or directly impacted production file/symbol and each acceptance criterion to executed focused tests.
5. Collect attributable line and branch coverage for critical components. The default minimum is 80% line and 80% branch coverage unless the increment declares a stricter threshold or records an instrumentation limitation that keeps verification pending.
6. Run targeted Nx test/coverage checks first, followed by required contract, migration, lint, build, or broader checks.
7. Push and inspect configured CI when a draft PR exists. CI is an additional execution environment, not a replacement for impact or coverage evidence.
8. Repair attributable failures without weakening tests, thresholds, or acceptance criteria.
9. Repeat for at most three implementation/check attempts in one scheduled run.
10. If still failing, preserve available delivery state, mark the increment `in_progress`, `verification_pending`, or `blocked` as appropriate, and record the exact impact, coverage, or check gap.

The agent must never make CI pass by deleting meaningful tests, weakening assertions or acceptance criteria, adding unjustified ignores/skips/sleeps/retries, disabling security or quality checks, hiding failures with unconditional success handling, or changing unrelated production behavior.

Classify CI failures as:

- attributable implementation defect;
- flaky or infrastructure failure;
- pre-existing failure;
- missing secret or external dependency;
- unclear and requiring owner review.

## Plan-update authority

The executing agent may:

- update factual implementation status;
- attach impact analysis, coverage, test, branch, PR, commit, and CI evidence;
- clarify non-material wording;
- add concrete downstream test, migration, observability, compatibility, or operational follow-up discovered during implementation;
- mark stale items completed when acceptance criteria are verified by reconciled blast radius and attributable executed-test coverage.

The executing agent must not autonomously:

- weaken or remove acceptance criteria;
- redefine the product goal;
- introduce a breaking contract or destructive migration;
- reorder major phases without evidence;
- silently expand the selected increment;
- approve its own material architecture proposal;
- mark work completed without verification evidence.

## Agent-added follow-up format

```text
Agent-added follow-up
Discovered during: <increment/PR>
Reason: <concrete evidence>
Impact: <scope, dependency, risk>
Approval: not-required | owner-required
```

Material changes remain Proposed until the owner approves them.

## Daily report contract

Every scheduled execution must produce:

```markdown
# Omni Daily Implementation Report

## Status

COMPLETED | IN_PROGRESS | BLOCKED | NO_ELIGIBLE_PLAN

## Selected work

- Plan key:
- Increment:
- Selection reason:
- Plan source:

## Delivery

- Branch:
- Draft PR:
- Commits:
- Main files changed:

## Verification

- Targeted tests:
- Integration/contract tests:
- Build and formatting:
- GitHub CI:
- CI attempts:

## Decisions

- Decisions made within existing architecture:
- Owner decisions required:

## Risks and blockers

- ...

## Roadmap changes

- Progress updates:
- Follow-ups added or proposed:
- Reason and impact:

## Recommended next action

- ...
```

## Stop conditions

Stop and request owner input instead of guessing when:

- two plans encode materially conflicting architecture decisions;
- correct phase order changes product or data-contract strategy;
- an acceptance criterion implies a destructive migration;
- source behavior contradicts a deliberate documented decision;
- a plan depends on unavailable infrastructure or credentials;
- a migration may affect retained data and its impact or recovery is unresolved;
- plan consolidation would require implementing product code to determine the answer.

## Owner-gated follow-ups — 2026-10-07

TICK/LOG/WRK are deferred under [TD-011](../technical-debt/011-deferred-observability-capacity-and-realtime.md). Preserve statuses as evidence, but never select or promote these increments while execution_mode is approval_required or requires_owner_decision is true. Dependency completion alone is insufficient. Reactivate one bounded slice only after an explicit owner decision; concrete correctness/security fixes may receive a separate active increment.
