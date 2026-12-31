# Shared workflow review

Reviewed the 11 shared skill entrypoints at the local PR #50 integration base
`25eddf4` and the workflow edits on `refactor/roadmap-workflow-migration`.
The [tooling guide](../../../development/003-codex-control-and-tooling.md#shared-repository-skills)
lists the current entrypoints. The [review policy](../../../../.agents/references/review-policy.md)
assigns one primary workflow to each deliverable.

## Tool and workflow boundaries

- `.agents/skills` contains all 11 repository entrypoints. This checkout had
  no `.claude`, `.roo` or `.codex` skill tree. Local Codex skill inventory
  exposed a general `frontend-skill` and system skills, with no matching Omni
  entrypoint names. Use `review-frontend` for this repository's Console contract
  and scanner evidence. The PR #50 installer dry run recorded potential graph
  skill collisions in Claude and Codex. Those previewed installs are historical
  evidence; this audit did not install them.
- The code-review-graph CLI reported `2.4.0.1`. Workspace VS Code configuration
  pins the same version, and local Codex config has a graph server entry. Git
  uses its default hooks directory, where an active `pre-commit` hook invokes
  graph update and change detection. These observations describe local setup.
  This migration leaves editor config, user skills and hooks untouched.
- `explore-codebase` supplies a source trace. `review-changes` supplies checks
  for a concrete diff. `review-architecture` and `review-frontend` apply their
  domain criteria to the trace and diff. `manage-plans` returns a documentation
  audit to the primary workflow and consumes current acceptance evidence from
  `finalize-increment`. That return path does not rerun verification or create
  another registry. `design-ui-mockup` can consult frontend constraints and draft
  locally, with `agent-runner` available for approved gateway jobs.
- `manage-plans` resolves the plan key and owning increment before consulting
  the generated view. Proposals remain outside the scheduling table. An
  authorized evidence update writes to the owning plan, regenerates metadata
  when it changes, and updates release notes only for delivered changes or
  operator actions. Existing acceptance, coverage and attestation gates apply.

## MSI-44 walkthrough

Resolve [MSI](../../../plans/MSI-market-structure/README.md) and its correction replay
checkpoint first. Reuse the pilot source trace from `25eddf4`. Graph entries for
`MarketStructureEodIntake` identify the Platform path. Checked source connects
`VersionedEodReady` to replay admission, V32 lineage, and the isolated dispatcher.
The Analyzer publication worker/writer, Query exact-version reader, and Console
scanner and request detail complete the review boundary. At the Platform layer,
`GraphWorkRequestsPostgresTest` exercises controlled replay with a simulated worker
completion. Source and graph evidence cover the cross-service structure while
acceptance depends on executed evidence for the owning plan. This walkthrough
records review reuse. It creates no schedule entry, owner attestation or live
correction replay.

The scoped Console scanner reviewed 10 Market Structure files and returned zero
rule candidates, duplicate groups or route findings within that scan. Browser
behavior and accessibility were outside this scanner run. The portable Node
regressions passed 18/18 across Agent Runner and UI scanner. Their temporary fixture
routes use mocked gateway behavior. No gateway send, retained operation or
application runtime change was part of the workflow review.

The local `ROADMAP-SKILL-REVIEW` check record also covers all 11 skill metadata
headers, both editor manifests, 67 internal shared link and anchor targets, and
the scoped diff. The standalone Node test and scanner commands were used because
the Nx project exposes no matching skill targets. Cross-repository links and
final graph detection belong to the integration verification.
