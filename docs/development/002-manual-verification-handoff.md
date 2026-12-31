# Manual Verification Handoff

Use `tools/check_result.py` when an owner wants to run lint, tests, or builds manually
and let an agent consume only a compact conclusion. Artifacts and raw logs are stored
under the ignored `.agent/check-results/<increment>/` directory.
Ask [`finalize-increment`](../../.agents/skills/finalize-increment/SKILL.md) to
consume the recorded results. Its
[owner-run procedure](../../.agents/skills/finalize-increment/references/owner-run-verification.md)
covers the handoff and any requested increment closeout.

## Define required checks

Define the complete gate before running checks. A passing unlisted check cannot make
an increment pass.

```powershell
python tools/check_result.py init --increment DATA-05 --require test/analyzer-tests --require lint/analyzer-lint
```

Supported kinds are `test`, `lint`, `build`, `format`, `integration`, and `other`.
Check names and increment IDs may contain letters, numbers, dots, underscores, and
hyphens.

## Wrap a manually selected command

The owner chooses and invokes every command. The tool streams output, saves a raw
log, records the exit code, and returns the same exit code.

```powershell
python tools/check_result.py run --increment DATA-05 --kind test --name analyzer-tests -- nx run analyzer:test
python tools/check_result.py run --increment DATA-05 --kind lint --name analyzer-lint -- nx run analyzer:lint
```

Exit-code evidence is authoritative. The tool does not select checks or run commands
unless explicitly invoked with `run`.

## Import an existing log

Save logs inside the increment's log directory:

```powershell
New-Item -ItemType Directory -Force .agent/check-results/DATA-05/logs | Out-Null
nx run analyzer:test *> .agent/check-results/DATA-05/logs/analyzer-tests.log
$code = $LASTEXITCODE
python tools/check_result.py import-log --increment DATA-05 --kind test --name analyzer-tests --format nx --exit-code $code --log .agent/check-results/DATA-05/logs/analyzer-tests.log
```

When an exit code is unavailable, omit `--exit-code`. The fallback parser supports
`nx`, `pytest`, and `eslint`. Parsing is conservative: an empty, truncated,
contradictory, or unrecognized log is `unknown`, never a pass. The `generic` format
requires an exit code.

## Produce the conclusion

```powershell
python tools/check_result.py summarize --increment DATA-05
python tools/check_result.py conclusion --increment DATA-05
```

The agent normally runs only `conclusion`, which rebuilds `summary.json` and emits
one line:

```text
PASS DATA-05 required=2 pass=2 fail=0 unknown=0 missing=0 sources=exit_code
```

Conclusion rules:

- `PASS`: every required check has a passing latest result.
- `FAIL`: at least one required check has a failing latest result.
- `INCOMPLETE`: at least one required check is missing or unknown, with no failure.
- `INVALID`: the manifest, records, names, paths, or files are invalid.

Exit codes are `0` for pass, `2` for incomplete, `3` for failure, and `4` for invalid
input. Prior attempts remain in `runs.jsonl`; the newest record for each required
check determines the conclusion. If a recorded log is changed or removed, its result
becomes unknown.

Raw logs should be inspected only for explicit failure diagnosis. Roadmap evidence
must describe a passing result as owner-supplied rather than agent-verified.

## Verify an increment and record owner verification

After the complete gate returns `PASS`, the owner may explicitly attest that they
reviewed it only when increment-specific code coverage proves the changed behavior was
executed. Before attestation, record a coverage matrix:

```text
feature/acceptance criterion -> changed source files or symbols -> executed tests -> passing check
```

The matrix must cover success, failure, retry, compatibility, concurrency, and other
safety-critical branches when they are part of the increment. A broad suite PASS,
source presence, test-file presence, static graph reachability, or unexecuted coverage
report is insufficient. If the project provides a coverage target/report, include it
in the required `check_result` gate and apply its documented threshold. When no
instrumentation exists, focused executed tests must still be attributable to every
changed source path and acceptance criterion.

Attestation is optional and does not rerun checks:

```powershell
python tools/check_result.py attest --increment DATA-05 --confirm I-VERIFIED
python tools/check_result.py attestation --increment DATA-05
```

The first command writes ignored local `owner_verified` evidence containing the
timestamp, required-manifest hash, and exact summary hash. Verifier ID is not required;
the optional legacy `--verified-by` records attribution only when the owner supplies it.
The second command
revalidates those bindings before an agent consumes the attestation. Do not edit
`attestation.json` manually.

Owner attestation is blocked when the impact/source/test coverage matrix is missing or
incomplete. It is invalid when the latest gate stops passing, the required-check
manifest changes, the summary changes, or optional attribution/confirmation is malformed. It
never substitutes for missing blast-radius reconciliation, coverage, checks,
acceptance criteria, dependency completion, documentation synchronization, migration,
deployment, provider, live-runtime, or production evidence. Commit, PR, merge, and CI
metadata remain traceability unless explicitly required by the increment. Use
[`finalize-increment`](../../.agents/skills/finalize-increment/SKILL.md) when asking
an agent to verify an increment, finalize it, or record explicit owner attestation.
