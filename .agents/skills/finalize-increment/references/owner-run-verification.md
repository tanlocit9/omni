# Owner-Run Verification

Use this procedure when the owner chooses to run checks and asks Codex to
consume the results. Follow the [repository verification policy](../../../../AGENTS.md#manual-verification-result-handoff).
Read only the scoped gate and preserve the owner's choice of who runs the checks.

## Record the required checks

Resolve the increment ID and complete required check list from the request,
canonical plan and declared targets. Ask only for missing information that
cannot be resolved. If the required manifest has not been recorded, have the
owner initialize it and record the checks through the
[owner command guide](../../../../docs/development/002-manual-verification-handoff.md).

Prefer wrapping each check with `tools/check_result.py run` so its exit code is
recorded. For a check already run, use the guide's log-import procedure with
the original exit code when known. Keep the full required check list and
preserve any existing records. Log parsing without an exit code can leave a
result unknown.

If the owner has already handed over results, read them immediately. If the
checks are still pending, wait for the owner to say they are recorded.

## Read and apply the conclusion

```text
python tools/check_result.py conclusion --increment <ID>
```

- `PASS` establishes owner-supplied check evidence for the scoped gate.
- `FAIL` leaves the gate failing. Diagnose only within authorized scope.
- `INCOMPLETE` means a required result is missing or unknown. Report
  `verification_pending`.
- `INVALID` means the owner needs to correct the recorded evidence.

Use the compact conclusion by default. Read only relevant check records or logs
when authorized failure diagnosis needs them. Rely on results only when they
apply to the required commands and final changed scope. If a relevant edit
invalidates an owner-run result, identify the checks the owner needs to rerun.
Keep owner-supplied results distinct from checks the agent ran and from
[explicit owner attestation](verification.md).

For a result-only handoff, report the compact conclusion, evidence source, and
remaining blockers. If roadmap or documentation updates were requested, pass
the recorded evidence to [plan management](../../manage-implementation-plans/SKILL.md)
and update only affected documents. For a finalize request, continue through
[Finalize Increment](../SKILL.md) and check all applicable completion gates.
Keep raw logs out of roadmap documents.
