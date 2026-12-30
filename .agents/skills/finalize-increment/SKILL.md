---
name: finalize-increment
description: Verify or finalize an Omni increment, including after a runner handoff or checks run by the owner. Check impact, attributable coverage, and the recorded gate. When asked to finalize, synchronize roadmap evidence and only commit with explicit authorization. Record owner attestation only after explicit owner review.
---

# Finalize Increment

Use the same skill for verification and finalization:

- **Verify** runs or reconciles the required checks and reports the gate, impact,
  and coverage. A verification-only request does not authorize roadmap edits or
  a commit.
- **Finalize** verifies the final changes, then synchronizes documentation and
  roadmap evidence when the gate and required evidence support it. Only commit
  when explicitly requested, and only push or open a PR with separate authorization.

When starting from a runner handoff, reconcile its TODOs, findings, changed files,
and reported checks against the actual workspace and recorded evidence. Runner
output alone cannot establish an executed check or owner attestation.

Follow the repository workflow and verification policy in
[`AGENTS.md`](../../../AGENTS.md). If the owner runs the checks, follow
[owner-run verification](references/owner-run-verification.md) to consume their
results. A result-only handoff can report the compact conclusion directly.

Use the [evidence policy](../../references/evidence-policy.md) for attribution. The acceptance gates below apply in addition.

## Required Inputs

Before acting, derive the scope and checks from the task, canonical plan and
declared Nx targets. Ask only for missing owner decisions, ambiguous scope or
commit details when a commit is actually requested:

1. increment ID;
2. explicit intended file scope;
3. complete required check list, with one supported `kind/name` pair and exact
   command for each check;
4. commit message when committing is requested;
5. verification scope and any explicit user restrictions; and
6. explicit authorization to create the commit when committing is requested.

For an explicit owner-attestation request, use the
[coverage and attestation reference](references/verification.md). Owner review is
required for attestation and does not gate routine verification.

Supported check kinds are `test`, `lint`, `build`, `format`, `integration`, and
`other`. Do not choose, remove, weaken, invent, or silently omit required checks.
The authorized increment work includes its necessary verification under AGENTS.md;
no separate command-list approval is required. Do not expand the task's scope or
infer commit permission from verification permission or a commit message alone.

## Workflow

### 1. Establish the worktree boundary once

At the beginning, capture one repository-wide baseline from the workspace root:

```text
git status --short
git diff --name-status
git diff --cached --name-status
```

Classify every baseline change as:

- **owned**: already identified by the owner as part of this increment, or created
  by the agent for this increment within the intended scope;
- **unrelated**: pre-existing, out of scope, generated unexpectedly, or otherwise
  not clearly owned by this increment.

Cache this classification. Never stage, restore, format, alter, or commit unrelated
changes, including unrelated changes that were already staged. Re-read an existing
file before modifying it and preserve concurrent/user edits. Do not repeat broad
status or diff inspection until the commit boundary unless an external change is
suspected. Stop immediately and ask the owner if an unexpected change appears or
ownership cannot be determined.

### 2. Resolve checks without guessing

Inspect the relevant Nx configuration before proposing or running project commands:

```text
nx show project <project>
```

Use only targets actually defined for that project and invoke them only as:

```text
nx run <project>:<target>
```

Do not guess target names and do not substitute direct tools when a suitable target
exists. If no lint or format target exists, do not invent one or silently omit a
required check. State a justified underlying-tool exception and its exact intended-file
scope under AGENTS.md. Ask only when the alternative exceeds the authorized task. If the check is not required, report it as not
applicable outside the required `check_result` manifest; never add a fake passing or
N/A run to satisfy the manifest.

Select and record the complete command list from the increment's requirements
and declared Nx targets. Use the [coverage reference](references/verification.md#2-prove-blast-radius-and-increment-specific-code-coverage)
to reconcile graph impact, derive the feature/source/test matrix, and include
the available coverage target/report in the required gate. Run necessary checks
from the workspace root within the authorized scope. Respect explicit
no-test/manual/static-only limits.

Initialize the manifest once with the complete required list before recording
any agent-run check:

```text
python tools/check_result.py init --increment <ID> --require <kind/name> [--require <kind/name> ...]
```

### 3. Format only intended files

When format is in scope, use a declared project format target if it can be
restricted to owned files. If no suitable target exists, use a justified
underlying-tool exception with an explicit file list:

```text
python tools/check_result.py run --increment <ID> --kind format --name <name> -- npx prettier --write <intended-file-1> <intended-file-2>
```

Compare format effects with the cached baseline and stop without
staging or committing if any unrelated file changes. Verify the post-format scope.

### 4. Record and reconcile every required check

For owner-run verification, use the
[recorded conclusion](references/owner-run-verification.md#read-and-apply-the-conclusion)
without rerunning the owner's checks. For agent-run verification, execute each
in-scope command through the recorder:

```text
python tools/check_result.py run --increment <ID> --kind <kind> --name <name> -- nx run <project>:<target>
```

For a justified underlying-tool exception where no suitable Nx target exists:

```text
python tools/check_result.py run --increment <ID> --kind <kind> --name <name> -- <command> <explicit-scope>
```

Then read only the compact result:

```text
python tools/check_result.py conclusion --increment <ID>
```

Read the compact result first. For authorized failure diagnosis, inspect only the
relevant check records or logs. Reuse results only when attributable to the
required command and final changed scope. After a relevant edit, rerun affected
agent-run checks and identify any owner-run checks that need fresh results.
Never stage or commit ignored evidence under `.agent/`.

Interpret the result conservatively:

- `PASS`: reconcile attributable impact and coverage. For verification-only,
  report the evidence and remaining gates. Continue to finalization only if
  requested and all applicable prerequisites are satisfied;
- `FAIL`: diagnose and fix failures within the authorized scope. Rerun affected
  agent-run checks or wait for updated owner-run results. Report unresolved failures;
- `INCOMPLETE`: stop, report `verification_pending`, and do not commit;
- `INVALID`: stop, request corrected evidence, and do not commit.

### 5. Synchronize documentation and update roadmap evidence after PASS

After `PASS`, authorized finalization sends the recorded gate, impact matrix
and remaining decisions to the [synchronization workflow](../manage-plans/SKILL.md#workflow).
Record applicable acceptance evidence with the owning plan. Change its increment
metadata only when the applicable completion gates and authority permit it, then
regenerate the registry. A proposed checkpoint stays outside the execution queue
until scheduling is separately approved.
Consume its post-edit change detection and static audit for the same final diff.
Verification alone stops before synchronization. Reassess affected checks if the diff changes.
A missing, inconclusive, or failing audit
blocks the commit, documentation synchronization, and increment completion.

Record only evidence actually present. An agent-run local `PASS` is local check
evidence; it is not CI, manual, deployed, or live-environment evidence. Never claim
CI/manual/live evidence, acceptance completion, or full increment completion unless
that evidence and all applicable requirements are present.

### 6. Stage and commit only owned changes

At the commit boundary, compare the worktree with the cached baseline and ownership
classification. Stop on unexpected, ambiguous, generated, secret-bearing, or
out-of-scope changes. Stage each owned path explicitly; never use `git add .`,
`git add -A`, directory-wide staging, or broad pathspecs:

```text
git add -- <owned-file-1> <owned-file-2>
git diff --cached --name-status
git diff --cached
git diff --cached --check
```

If unrelated files were staged at baseline, do not unstage or alter them and do not
commit until the owner separates them or explicitly establishes a safe ownership
boundary. Inspect the complete staged diff and confirm it contains only owned,
intended files, no secrets or credentials, and no unintended generated artifacts.
Do not commit if `git diff --cached --check` fails.

Only with explicit commit authorization, create a normal commit using the supplied
message:

```text
git commit -m "<commit-message>"
```

Never amend. Never push, create a tag, open a pull request, or modify remote state
unless separately requested.

### 7. Clean up disposable work from this run

After recording the final results, remove only temporary files and fixtures
created by this run whose contents are no longer needed. Track their exact paths
at creation time and use the owning tool's cleanup command for disposable
containers or other resources. Keep required check records, logs, attestations,
coverage reports, and artifacts referenced by verification or roadmap evidence.
Preserve scratch data needed to diagnose a failed or incomplete check. Leave
pre-existing files, shared caches, retained services, and unrelated worktrees
outside routine finalization cleanup.

## Stop Conditions

Stop, preserve the worktree, and report the blocker when any of these occurs:

- required inputs are missing or a necessary action exceeds the authorized scope;
- `check_result` concludes `FAIL`, `INCOMPLETE`, or `INVALID`;
- documentation synchronization, post-edit graph change detection, or the
  static document audit is missing or unresolved;
- a required check is unavailable and no suitable in-scope alternative exists;
- attributable impact, coverage, or other applicable finalization evidence is missing;
- formatting touches a file outside the intended scope;
- unexpected or ambiguously owned changes appear;
- staged content includes unrelated files, secrets, credentials, or unintended
  generated artifacts; or
- the cached baseline cannot support a safe owned-only commit.

Do not convert a blocker into success by changing the manifest, acceptance criteria,
required checks, or evidence wording.

## Completion Report

Keep the final report concise:

```text
Increment: <ID>
Conclusion: <PASS|FAIL|INCOMPLETE|INVALID> (<local or owner-supplied evidence>)
Checks: <kind/name=result; ...>
Impact and coverage: <feature/source/test matrix, measured coverage and limits>
Owner attestation: <status, if requested>
Formatted: <explicit paths, not applicable, or not run>
Roadmap evidence: <updated paths or none>
Commit: <hash and message, not authorized, or not created>
Cleanup: <scratch paths removed and any cleanup blockers, when applicable>
Excluded/unrelated changes: <paths preserved or none>
Blockers: <none or concise reason>
```

Do not reproduce raw logs. State explicitly that no push or pull request was created
unless one was separately requested and completed.
