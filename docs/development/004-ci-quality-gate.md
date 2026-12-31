# CI Quality Gate

Status: CI environment repair verified locally; hosted GitHub Actions evidence pending.

The workflows are [ci.yml](../../.github/workflows/ci.yml) and
[python-ci.yml](../../.github/workflows/python-ci.yml). CI runs on pushes to `main`
and `multi-phase`, PRs targeting `main`, and manual dispatch. Pushing only to `WIP`
does not trigger it. Manual dispatch requires a previous full commit SHA and selects
all stacks. New pushes cancel older runs for the same PR/ref. Runner jobs have
explicit timeouts, including the job inside the reusable Python workflow.

## Roadmap and documentation checks

The affected job runs `omni:roadmap-test --configuration=coverage`,
`omni:roadmap-check` and `omni:docs-links-check` before project selection.
These checks exercise registry generation and validation, reject stale output or dropped IDs relative to the immutable CI base and check
local Markdown paths and anchors. Use `nx run omni:roadmap` to
regenerate after changing an owning plan.

## Python runner compatibility - 2026-11-14

`affected`, `contracts` and the reusable Python verification job pin
`runs-on: ubuntu-24.04`. They install the workspace's exact Python 3.14.5;
the [published setup-python manifest](https://github.com/actions/python-versions/blob/main/versions-manifest.json)
provides Linux x64 builds for 24.04, but not 26.04, for that patch version.
GitHub's [ubuntu-latest migration](https://github.com/actions/runner-images/issues/14748)
can otherwise move these jobs onto an incompatible runner before tests start.
Other jobs retain their existing runner selection. Review this pin together with
the Python version and published build matrix when upgrading the CI environment.

This is a source-only CI environment fix. No hosted rerun, local test, lint, build
or formatting execution was performed for it. All four Python projects and
Ingestor integration inherit the reusable job's OS pin; root tooling and contracts
use the other two pinned jobs. Platform and Console runtime, Python application
logic, transport schemas, shared libraries, storage, database, Kafka and deployment
are unchanged. Existing workflow selection and quality gates remain intact.
Architecture, data, service and flow docs, ADRs and increment status need no update:
this change restores setup compatibility without changing runtime contracts.

Graph impact is unavailable for these unindexed workflow files; the affected
jobs and reusable-workflow callers were reconciled directly from source.

## Source-bound CI repair runner — 2026-11-01

For the bounded local repair runner, use
[`nx run omni:ci-fix`](../../tools/ci_fix.md). It validates a source-bound GitHub
jobs snapshot, plans without mutation by default, and runs declared Python
sync/lint/test/build targets with `--apply`. Each project uses an isolated locked
environment; unknown failures remain unresolved. This supplements CI policy and
check_result rather than bypassing the required hosted gate.

November 1 hosted run [41299947184](https://github.com/tanlocit9/omni/actions/runs/41299947184)
at `75e92f2` passed formatting, contracts, Java, Console, Analyzer, Query Service and
Ingestor publication integration. Ingestor unit tests failed eighteen async cases
because pytest-asyncio is a py-common dev dependency, not an Ingestor CI plugin;
switch those tests to the existing AnyIO marker. py-common failed nine Ruff
diagnostics before its tests/build. The repair does not add dependencies, ignore
lint, change workflow selection or equate shared-.venv success with package CI.

Local runner gate `CI-REPAIR-41299947184-75e92f2` PASS 9/9: isolated locked sync,
lint/test/build for both failed projects, plus py-common lint-fix. Ingestor passes
90 unit cases without pytest-asyncio; its two publication integration tests are
separate and already passed on the cited hosted run. py-common passes 200 cases
with five opt-in broker cases skipped; no broker rerun is claimed. Tooling tests
pass 32 cases. Local Python is 3.14.5 and uv is 0.10.3; the hosted workflow's pinned
uv/Ubuntu environment is not claimed to have rerun. Hosted green remains pending.

Blast radius: Platform, Analyzer, Query Service and Console runtime behavior is
unchanged; shared Python source changes are formatting/import organization only,
and Ingestor changes only async test markers. Contracts, Kafka messages, storage
paths/ownership, persistence, service credentials and deployment are unchanged.
The new root Nx target runs existing project targets and check_result. CI workflow
selection, locked dependency policy and failure gates remain intact. Plans/ADR/
architecture/data/service/agent rules need no changes beyond the linked DAG
verification follow-up: no runtime or ownership contract changes.

## CI environment repair — 2026-10-25

Both workflows set `NX_NO_CLOUD=true`, including the reusable Python workflow,
which does not inherit its caller's workflow environment. Checks do not require
private Nx Cloud workspace access; `nx.json` and workspace permissions are unchanged.
This avoids the separate Nx Cloud 401 without treating it as the Python build cause.

Python dependency sync still runs `sync-ci` with `uv sync --locked`. Lint, tests
and integration retain `UV_LOCKED=true`. Only Build runs
`env -u UV_LOCKED npx nx run <project>:build`: the Nx locked build exporter uses
`uv export --frozen`, and UV 0.8.13 rejects a simultaneous UV_LOCKED environment
variable even when set to `false`. Remove that variable for the build child;
do not remove the preceding freshness validation or unlock the test steps.

Local repair verification uses the CI-pinned UV 0.8.13: locked sync and build pass
for Query Service, Analyzer, Ingestor and py-common, together with the seven
CI-policy tests, owned-file format and static workflow review. Evidence is recorded
under `CI-FIX-20261025`; it is not a hosted CI pass. The earlier full Windows run
had 35/42 passing checks; contracts generation remains blocked by the local protoc
debug-runtime dependency and CRLF formatting. No contract fix or all-stack green
result is claimed by this environment repair.

Blast radius is CI orchestration for all selected stacks and the four Python
package builds. Platform, Analyzer, Ingestor, Query Service and Console application
source/runtime behavior are unchanged; shared contracts/libraries, Kafka, storage,
database, datasets, provider access and deployment are unchanged. CI/dependency
guidance and root release notes are updated; roadmap statuses and other canonical
architecture/service/agent documents need no edit for this environment-only repair.

## Selection and cross-service blast radius

The affected-detection job sets up Python 3.14.5 and runs `omni:tools-test`,
`omni:ci-policy-test` and `omni:format-test` before selecting stack jobs. The
uncached Python tooling target uses standard-library unittest discovery through
`tools/run-python.cjs`. Windows requires the workspace `.venv/Scripts/python.exe`
to bypass pyenv batch shims; other platforms prefer `.venv/bin/python` and fall
back to `python3` from the CI setup. No service dependencies are installed by this
launcher. Local `omni:verify` uses the same launcher and records
all three targets as required checks through `tools/check_result.py`, alongside
its existing service and integration checks. The Windows console flags are
platform-specific; the Ubuntu CI runner executes the portable runner tests.

The Python launcher uses `shell: false` and `windowsHide: true`. Contract generation,
generation determinism, baseline Git queries and formatter-test Git helpers also
request hidden Windows children. These are per-launch settings, not a guarantee
that an outer terminal or third-party subprocess will stay hidden. The 2026-10-19
launcher review passed its owner-approved local gate (`WINDOWS-TOOLING-20261019`):
changed-file format, 14 tooling tests via the direct Python launcher, 7 CI-policy
tests and 9 formatter tests. Contract generation/breaking commands and full verify
orchestration were not executed; the corresponding flags are statically inspected.
Controlled owner observation reproduced the flash with Nx Cloud enabled and found
no flash with it disabled for the same lightweight target and runner settings.
The recorder now supplies Windows-only child-environment defaults:
`NX_NO_CLOUD=true`, `NX_NATIVE_COMMAND_RUNNER=false` and `NX_TUI=false`. Explicit
caller values take precedence. Parent environment, repo cloud settings and
non-Windows CI remain unchanged. Three regression tests exercise defaults,
override preservation and unchanged non-Windows environment. This observation
does not establish that every third-party tool or launch path is flash-free.

The local targets passed on 2026-10-18: 11 tooling tests, 7 CI-policy tests and
9 formatter tests (`TOOLING-WORKFLOW-20261018`). This verifies the individual
targets locally; the updated GitHub Actions job and full `omni:verify` orchestration
have not been executed here.

Java formatting is available locally through `omni:format` / `platform:format`;
the existing `omni:format-test` CI step also covers Java routing regression cases.
This addition does not enable whole-repository Java format enforcement or alter
the root Prettier lint command. See [formatting scope](001-where-to-change.md#formatting-scope).

[ci-policy.cjs](../../tools/ci-policy.cjs) supplements Nx affected selection.
The graph currently does not index workflow/configuration files; its empty radius
is not evidence of isolation. Reconciliation uses the canonical
[system boundaries](../architecture/001-system-overview.md),
[ownership](001-where-to-change.md), [Kafka contracts](../contracts/001-kafka-contracts.md),
[data lake](../contracts/002-data-lake.md), [database](../contracts/003-database.md),
[job execution](../architecture/flows/001-job-execution.md) and
[deployment boundary](../operations/002-cloudflare-low-cost-deployment.md).

- Any backend application change (`apps/core`, `apps/analyzer`, `apps/ingestor`,
  `apps/query-service`) selects all stacks. Active JSON payloads and HTTP/storage
  boundaries can live in service-owned code, without an inferred Nx edge.
- Changes under `libs`, `configs`, `database`, `tools`, `.github`, root Compose
  files, or listed root dependency/Nx/TypeScript/format configuration select all
  stacks. This covers shared protobuf, Python helpers, topics, paths, migrations,
  environment settings, lockfiles and CI tooling.
- Nx reporting the root `omni` project also selects all stacks. Otherwise its
  selected projects are preserved, including Console-only selection. Documentation
  does not independently force every stack; Nx may still select them.
- This intentionally favors extra checks over missed consumers. Narrowing the
  policy requires evidence for the cross-service boundary being excluded.

Platform receives its existing build/test lifecycle; Analyzer, Ingestor, Query
Service and py-common receive lint/test/build; Console receives lint/typecheck/
test/build; contracts receive format/lint/breaking/generation/test checks.
Persistence and configuration changes select all stacks but do not independently
prove migration rollout, live storage compatibility or deployment safety.
No production service, Kafka schema, dataset owner/path, manifest, database model,
runtime setting or operation is modified by this CI change.

## Immutable contract baseline

PRs use `pull_request.base.sha`; pushes use `before`; dispatch uses its explicit
`baseline` input. The selected SHA must exist, be nonzero and differ from checkout
HEAD. It is independent of the Nx last-successful-run diff base.
[contracts-breaking.cjs](../../tools/contracts-breaking.cjs) compares against that
exact SHA, accepting the canonical or historical module location. Missing baseline
or schema fails rather than silently running `buf build`. There is no implicit
bootstrap exemption. Branch creation with a zero `before` SHA requires manual
dispatch using an existing baseline. No compatibility pass is available when no
previous contract module exists.

## Python dependencies and integration

Each Python project declares an uncached `sync-ci` target using `uv sync --locked`
with its package name. `UV_LOCKED=true` also applies to lint, tests and integration,
so implicit uv resolution must not update the lockfile. Build removes that variable
after sync validates freshness, because the Nx exporter passes `--frozen`.
`--frozen` alone would skip the manifest freshness check; it is insufficient for
detecting lockfile drift and never replaces the required locked sync.
Development sync targets are unchanged. Dependencies and `uv.lock` are unchanged.

The separate `ingestor-integration` job follows Ingestor selection and invokes the
existing `ingestor:test-integration` target. Current tests compose the handler and
immutable publisher with memory storage and provider doubles, covering READY-last
success and manifest failure preserving the prior READY pointer. They require no
external Kafka/MinIO/provider services. This is component integration evidence when
executed, not a live infrastructure or provider test. The unit job still excludes
this suite. Separate artifact names preserve both report sets.

## Required check and reports

`CI Quality Gate` always evaluates its dependencies. It requires affected detection
to succeed, validates selection outputs, requires every selected job (including
Ingestor integration) to succeed, and accepts skipped jobs only when unselected.
Failure, cancellation, missing outputs or unexpected skipping cannot produce a
successful gate. Branch protection must separately require this check in GitHub;
repository workflow source cannot establish that setting. It has not been inspected
or changed here.

Python and Java jobs attempt report upload even after failure, with 14-day retention.
Python preserves pytest HTML/JUnit and coverage outputs; Java preserves test results,
test HTML and JaCoCo reports. Missing artifacts warn and never prove coverage.
Console currently has no declared coverage/report target; this change does not
invent one. Aggregate coverage thresholds and attributable impacted-component
coverage enforcement remain follow-up work. This gate does not replace the
increment verification impact/source/test matrix or its 80% line/branch requirement.

## Verification and documentation evidence

[ci-policy.test.cjs](../../tools/tests/ci-policy.test.cjs) contains focused cases for
invalid/missing baselines, current/historical module lookup, shared/backend selection,
Console-only and docs-only selection, manual full selection, valid skips, detection
failure, malformed outputs, and required-job failure/cancellation/skip. The workflow
invokes them through `nx run omni:ci-policy-test`. These cases supplement the
existing publication integration suite.

On 2026-10-17, with owner approval, `npx.cmd nx run omni:ci-policy-test`
passed all 7 tests and `npx.cmd nx run ingestor:test-integration` passed both
publication tests (zero failures/skips). Windows used the `.cmd` shim because
PowerShell blocks `npx.ps1`. The successful policy rerun used `NX_NO_CLOUD=true`
after the initial process lingered on a blocked Nx Cloud connection. Integration
used a workspace-local `UV_CACHE_DIR` after access to the default cache was denied,
and `UV_LOCKED=true` to prevent lockfile updates; its command exited zero despite
an Nx Cloud connectivity warning. Pytest also reported one cache-write warning;
JUnit and HTML reports were generated. No numeric coverage was measured because
the integration target uses `--no-cov`. Workflow syntax, full stack checks and runner
behavior remain unverified; an actual Actions run is still required.

This is a bounded CI maintenance fix, not finalization of a roadmap increment.
The increment registry and numbered plans keep their current status and evidence.
Development navigation, documentation index, contract usage and release notes are
updated. Architecture, ADR, flows, Kafka, lake, database, deployment and service
responsibility documents need no edits because their contracts and behavior do not
change. `AGENTS.md`, `CLAUDE.md` and `.roo/rules` retain the existing Nx/approval
and evidence rules; CI source changes do not require new agent policy. Only the
focused local test results above are claimed. No full verification, CI, merge,
deployment, provider, production or increment-completion pass is claimed.
