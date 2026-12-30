# Codex Control and Tooling Plan

**Status:** Proposed  
**Assessment date:** 2026-08-14  
**Scope:** Codex skills, MCP integrations, and supporting developer-tool prerequisites for the Omni repository.

## Purpose

This document defines the smallest useful Codex extension set for operating Omni safely and consistently. It separates reusable workflow knowledge, which belongs in skills, from live tool or service access, which belongs in MCP or an existing connector.

The goal is stronger repository navigation, change-impact analysis, CI control, and roadmap execution without bypassing Omni's existing Nx entry points, contract ownership rules, review gates, or owner decisions.

## Current Baseline

Omni already has a strong control foundation:

- Nx is the canonical entry point for project operations.
- [AGENTS.md](../../AGENTS.md) defines repository-wide agent policy. Editor
  entrypoints load it and may add editor-specific guidance.
- docs/plans/roadmap/automation-rules.md defines selection, branch, draft-PR, verification, and stop rules.
- Java/Spring Platform, Python data services, Kafka, PostgreSQL, and MinIO/S3-compatible storage have explicit ownership boundaries.
- The connected GitHub integration can inspect repositories, pull requests, reviews, and GitHub Actions state.

The assessment also found these gaps:

1. AGENTS.md requires code-review-graph before unfamiliar code exploration and impact-sensitive changes.
2. Draft PR #9 records that code-review-graph tools were not exposed in its execution environment, so repository and contract analysis fell back to manual inspection.
3. The assessed Codex host reported no locally configured MCP servers.
4. The separate product vault can lag behind the canonical repository roadmap and implementation evidence.
5. Broad infrastructure MCP access would add mutation paths that are not governed by Omni's Nx targets or contract rules.

## Operating Principles

1. Use skills for repeatable procedures and repository-specific judgment.
2. Use MCP only for capabilities that require live structured access or persistent code intelligence.
3. Prefer repository-scoped configuration over global configuration.
4. Scope write-capable tools to authorized work and narrow allow lists. Necessary
   verification follows AGENTS.md without separate per-command approval; retained
   data, runtime activation and publication keep their explicit authorization boundaries.
5. Treat GitHub, repository source, tests, and CI as implementation evidence; treat the product vault as a synchronized summary.
6. Do not add an MCP when existing Codex shell, Nx, or GitHub capabilities already provide the required control surface.
7. Do not merge automatically. Omni's roadmap automation leaves pull requests as drafts until acceptance criteria and CI pass.

## Agent Delegation

[AGENTS.md](../../AGENTS.md#agent-delegation) owns delegation, shared-worktree
coordination and permission rules. Delegate bounded test-writing,
behavior-preserving local refactors and repetitive work to the OSS worker when
worthwhile. Launch it as a separate Codex process, not a native subagent:

```text
codex exec --profile cheap_worker --cd <repo-root> --sandbox workspace-write "<task>"
```

On Windows, use the npm CLI's `codex.cmd` launcher when PowerShell blocks
`codex.ps1`. Select the existing user-level profile and keep the same sandbox:

```powershell
codex.cmd exec --profile cheap_worker --cd <repo-root> --sandbox workspace-write "<task>"
```

If startup fails, check the launcher, access to the user-level profile, and
whether the provider's credential variable is present in the launching process.
A successful gateway model-list response confirms authentication for that
endpoint and route visibility only. Worker execution needs separate evidence.

The primary agent owns scope, architecture, decomposition, integration and review.
Resolve decisions requiring owner approval before delegating implementation.
Cross-service, contract, Kafka, storage and shared-configuration changes remain
with the primary agent.

The worker has no conversation context. Each task prompt must include:

- the goal and acceptance criteria;
- owned files and files it must not touch;
- applicable contract/data guardrails and the Nx command boundary;
- verification scope, relevant declared Nx targets and any explicit restrictions.
  The worker may choose necessary checks within that scope under AGENTS.md;
  restricted or unexecuted checks are reported as **not run**.

Parallel workers need independent tasks and non-overlapping write ownership in
the shared worktree. Do not create branches, worktrees or commits for workers
without an explicit request. Inspect every worker diff against ownership and
contract rules before accepting it; distinguish worker-reported results from
checks executed by the primary agent.

Keep profiles, models, providers and credentials in host configuration. If
`cheap_worker` is unavailable because the profile is missing, the proxy is down
or an API key is missing, continue locally and report the fallback. A configured
profile alone does not prove a successful invocation. This documentation update
does not verify host setup or worker execution.

### Agent Runner

Use the [`agent-runner`](../../.agents/skills/agent-runner/SKILL.md) skill
to estimate work locally and run scoped text jobs through an approved model
gateway. Estimates can be requested on their own. Each text job can
supply its own system prompt. The skill's local `.env` is required and supplies
the API key, model route and gateway URL. See the
[runner configuration](../../.agents/skills/agent-runner/SKILL.md#configure-the-model-gateway).
The runner defaults to a network-free dry run. When `--send` is enabled,
the gateway can forward prompts to upstream providers. For reviews, Codex
prepares the excerpts and verifies the findings against local evidence.

## Worktree Inspection Boundary

Follow [AGENTS.md](../../AGENTS.md#worktree-inspection-boundary) when coordinating
local edits:

- Establish Git state once when edits are expected; cache that baseline and track
  owned files. Repeat repository-wide status/diff only for detected external
  changes, Git-dependent tasks or commit/push/PR boundaries.
- Re-read files before editing and preserve unrelated user and agent changes.
- Inspect history, remotes, PRs, tags, commit identity and CI only when relevant.
- Create branches, commits, tags, pushes or PRs only when explicitly requested or
  under an explicit roadmap-automation invocation. Never merge automatically.
- Keep persistent agent state in ignored local caches; it is advisory, not Git
  authority.

Delegation and worktree guidance follow the
[verification policy](../../AGENTS.md#verification-authority-and-scope).
Authorized work includes necessary build, test, coverage, lint, format, `nx affected`,
documentation and isolated integration/E2E checks through declared Nx targets.
Separate per-command approval is not required. Respect explicit read-only/no-test/
manual-verification limits, format only intended files and preserve unrelated work.
Disposable test fixtures are allowed; destructive retained-data operations,
business-job triggers, runtime activation, deployment and Git publication still
require authorization. Record actual results; static inspection is not executed
test evidence and test permission is not owner attestation.

## Shared Repository Skills

Choose one primary skill from the [review policy](../../.agents/references/review-policy.md).
Follow [graph discovery](../../.agents/references/graph-workflow.md), [evidence](../../.agents/references/evidence-policy.md) and [migration](../../.agents/references/migration-policy.md) rules as needed.

- [explore-codebase](../../.agents/skills/explore-codebase/SKILL.md) locates paths. [debug-issue](../../.agents/skills/debug-issue/SKILL.md) investigates failures. [refactor-safely](../../.agents/skills/refactor-safely/SKILL.md) changes structure.
- [review-changes](../../.agents/skills/review-changes/SKILL.md) checks diffs. [review-architecture](../../.agents/skills/review-architecture/SKILL.md) owns design and Mermaid diagrams.
- [review-frontend](../../.agents/skills/review-frontend/SKILL.md) covers Console UX and the [UI scanner](../../.agents/skills/review-frontend/references/ui-contract.md). [design-ui-mockup](../../.agents/skills/design-ui-mockup/SKILL.md) creates prototypes.
- [manage-plans](../../.agents/skills/manage-plans/SKILL.md) handles roadmap decisions. [finalize-increment](../../.agents/skills/finalize-increment/SKILL.md) verifies acceptance.
- [manage-python](../../.agents/skills/manage-python/SKILL.md) handles Ruff and packages. [agent-runner](../../.agents/skills/agent-runner/SKILL.md) handles estimates and approved model jobs.

[`CLAUDE.md`](../../CLAUDE.md) imports `AGENTS.md` for Claude Code versions and
settings that need an explicit import. Keep shared Nx and workflow guidance in
`AGENTS.md`. See the [Claude Code instruction loading docs](https://code.claude.com/docs/en/memory#agentsmd).

Canonical repository skills live in [`.agents/skills`](../../.agents/skills).
Roo Code 3.54.0 discovers these skills directly when Omni is opened as the
workspace root. Add or update shared skills in that directory so Roo Code and
Codex read the same `SKILL.md` files. Keep editor-specific guidance in its rule
files. A same-name project skill under `.roo/skills` or `.roo/skills-<mode>`
can override the shared skill in Roo Code, so keep shared workflows in the
canonical directory. See the [Roo Code skills documentation](https://roocodeinc.github.io/Roo-Code/features/skills/).
`.agent` remains ignored generated/local state.

The 2026-10-24 migration reconciled both Zoo skills: `manual-verification-handoff`
was byte-identical to its shared copy; `update-implementation-plans` already had
a shared version aligned with current registry, coverage and documentation gates.
The shared versions remain authoritative and the old local copies are removed.
The handoff skill references root `ReleaseNotes.md`, not the absent historical
`roadmap/execution-log.md` path. Other `.roo` rules/configuration are retained.

The subsequent Claude migration adds four distinct shared skills: `debug-issue`,
`explore-codebase`, `refactor-safely` and `review-changes`. No name or exact-content
collision exists with the eight existing shared skills. Their scopes remain
separate: observed defect diagnosis, read-only navigation, requested structural
refactoring and read-only code review. Code review does not replace documentation
consistency or increment acceptance verification. The migrated entrypoints use
lowercase hyphenated names and `SKILL.md`, discover available graph tools, respect
the repository verification gate and avoid rigid tool-call/output quotas.
The old Claude skill copies are removed while other Claude configuration is
retained. This migration brought the shared total to 12.

This documentation/skill-location change affects agent workflow only. Platform,
Analyzer, Ingestor, Query Service, Console, contracts/libraries, persistence,
runtime configuration, datasets, deployment and operations have no behavior change.
No build/test/lint/format or executable skill validator was run for this migration;
inspection is static and does not reuse prior application checks as migration proof.

Use the read-only [`omni:jobs-backlog` CLI guide](../../tools/jobs_backlog.md)
for a combined execution/outbox and Kafka snapshot. Omni Console Diagnostics
shows current PostgreSQL counts when refreshed. Grafana shows Kafka lag trends.

## Recommended Controls

| Priority | Control               | Type                 | Decision                                               | Primary value                                                                                                          |
| -------- | --------------------- | -------------------- | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| 1        | code-review-graph     | MCP plus local index | Install now                                            | Semantic search, dependency tracing, impact radius, and post-change detection across Java and Python                   |
| 1        | Nx AI integration     | Skills plus Nx MCP   | Configure now                                          | Workspace graph awareness, valid target discovery, affected-project analysis, Nx Cloud CI context, and task monitoring |
| 2        | manage-plans          | Repository skill     | Verify now                                             | Execute the existing roadmap protocol consistently                                                                     |
| 2        | omni-vault-sync       | Repository skill     | Create now                                             | Detect and reconcile drift between canonical GitHub evidence and the product vault                                     |
| 3        | security-threat-model | Curated skill        | Install before portable deployment or Console exposure | Repository-grounded trust boundaries, assets, abuse paths, and mitigations                                             |
| Later    | Playwright            | Curated skill        | Add with the Omni Console phase                        | Browser-driven user-flow verification and screenshots                                                                  |
| Later    | Sentry                | Curated skill        | Add only after Sentry adoption                         | Read-only production error and health inspection                                                                       |

## Immediate Control 1: code-review-graph

### How the graph and Omni skills work together

Follow the [graph workflow](../../.agents/references/graph-workflow.md) for structural queries and the [review policy](../../.agents/references/review-policy.md) for workflow ownership. CLI and MCP are interfaces to the graph. Select one for the evidence needed. The graph does not select an increment or issue a design verdict.

For example, when reviewing MSI-44, start with an existing source trace if current. Otherwise resolve `MarketStructureEodIntake` by qualified path if the class and constructor share a name. Confirm Platform wiring in source, then inspect the Kafka binding and Analyzer consumer separately. A bounded Java result cannot rule out Python effects. Use the same trace for the ADR assessment and any requested diagram. Only inspect Console behavior if relevant.

### Avoid duplicate skill installation

In a local dry run with code-review-graph 2.4.0.1 the Claude installer proposed four same-name skills under `.claude/skills` (explore-codebase, review-changes, debug-issue, refactor-safely). The Codex installer proposed a general graph skill in the user's skill directory. These are potential collisions. Inspect the current machine before drawing conclusions about installed copies.

When configuring a new integration, check the installed CLI help and preview the intended platform. For example:

```sh
code-review-graph install --platform codex --dry-run --no-skills --no-instructions --no-hooks
```

For Claude use `--platform claude`. In this example `--no-skills` avoids generating extra workflows, `--no-instructions` leaves repository guidance alone and `--no-hooks` skips installing hooks. Review config changes before installation. Existing hooks and files are unaffected by this preview. If an editor discovers another copy, check the resolved skill path and use the Omni instructions under `.agents/skills` for this repo. Do not delete local or user-level copies as part of a review.

### Setup boundary

- Install a real Python 3.10-or-newer tool runtime; use uv or an isolated tool environment rather than mixing the MCP server into an Omni application environment.
- Configure code-review-graph for Codex from the Omni repository checkout.
- Keep its graph database and generated local state out of source control unless the tool's documented integration explicitly requires a tracked file.
- Pin the adopted tool version after validation so scheduled runs do not change behavior unexpectedly.
- Build the graph from the repository root and verify Java, Python, SQL, and configuration coverage relevant to Omni.
- Ensure the server is available in the Codex environment that performs roadmap automation, not only in an editor-specific session.

### Windows console diagnosis — 2026-10-19

Prefer direct workspace `.venv/Scripts/python.exe -u` for agent-run Python scripts;
`-u` controls buffering, not console visibility. Root tooling/verification targets
use `tools/run-python.cjs` to avoid bare `python` resolving through pyenv `.bat`
shims. Gradle, formatter and check-result launchers already hide their own Windows
children; contract launchers now request the same behavior.

The inspected installed code-review-graph runtime invokes Git through
`subprocess.run` without a Windows creation flag. Its MCP launch command is also
outside the repository tooling launchers. Hidden-parent settings do not establish
that those subprocesses or the outer terminal stay hidden. Treat this as a remaining
candidate until the visible window is attributed to a process; process-tree
inspection currently returns Access denied. Do not claim the symptom fixed solely
from flags in source. No third-party package or global MCP/Python configuration
is modified by this repository review.

Subsequent controlled owner observation found that direct PowerShell, Python and
Node did not flash, while the lightweight Nx target did. Disabling Nx Cloud for
that target removed the observed flash; a temporary diagnostic hook also recorded
Cloud client Git/machine-info subprocesses without `windowsHide`. Hiding Node
children alone had not removed the symptom. This identifies a reproducible Nx
Cloud launch-path trigger, without claiming exact window PID attribution.

Agent verification should use `tools/check_result.py` through direct workspace
Python, with a non-profile shell where supported. Its Windows child environment
defaults to `NX_NO_CLOUD=true`, `NX_NATIVE_COMMAND_RUNNER=false`, `NX_TUI=false`;
explicit caller overrides are retained. These defaults are confined to recorded
commands and descendants; they do not disable cloud in repository configuration
or Ubuntu CI. Direct Nx/MCP commands that bypass repository launchers retain their
own launch behavior. Temporary hooks are diagnostic only, not a required runtime.

### Shared CLI output and process defaults

[cli_output.py](../../tools/cli_output.py) owns aligned tables, status colors and
explicit UTF-8 stream setup for human output. It has no import-time console effects;
Windows ANSI uses the console API instead of launching an empty shell. Redirected
output stays uncolored unless FORCE_COLOR is set; NO_COLOR takes precedence.
jobs_backlog keeps its JSON, duration/range and problem-filter contracts. Coverage
checkers and ci_fix offer opt-in `--table`; their default machine lines, thresholds,
exit codes and check_result compact conclusions remain compatible.

[process_utils.py](../../tools/process_utils.py) and
[process-options.cjs](../../tools/process-options.cjs) share the same Windows-local
quiet-Nx policy across Python/Node launchers. Environment copies retain explicit
overrides; existing CI-repair isolation still explicitly disables Nx Cloud.
Immediate children use CREATE_NO_WINDOW/windowsHide; required batch-file shells,
argv, cwd, streamed logs and signal/exit handling remain in their owners. Helpers
perform no executable probes and add no subprocesses. They cannot control the outer
terminal, MCP server or third-party descendants; visible-window suppression still
requires owner observation.

Scope is repository tooling: Platform, Analyzer, Ingestor, Query Service and Console
application behavior, contracts/libraries, persistence and deployment are unchanged.
Shared tooling affects local command execution and root verification configuration;
added tests target output compatibility, thresholds, failure propagation and child
options. Execution remains pending for this refactor; test presence is not a pass.
Run `nx run omni:tools-test`, `nx run omni:tools-process-test` and
`nx run omni:format-test` only under the verification approval gate. The new process
test is also included in the root `verify` manifest. No service build, live provider,
database/Kafka call, watcher or runtime activation is needed for this change.

### Workspace formatting scope

`nx run omni:format` defaults to all tracked files plus non-ignored untracked
files, even when the worktree is clean. `--all` remains an explicit alias;
`--changed` (or the compatible `--all=false`) selects only staged, unstaged and
untracked files. Conflicting mode flags fail instead of selecting an ambiguous scope.
Prettier handles supported text formats, Platform
Java uses its dedicated formatter, and the four Python application/library roots
retain their Ruff lint-fix/format/check pipeline. Ignore rules and root/path checks
apply before routing; generated and external trees are not formatting targets.
Maintain exclusions in [.prettierignore](../../.prettierignore), including `.agent`,
`.agents`, other local agent/editor directories, generated contracts, dependencies,
build outputs, reports and caches. These exclusions apply before Java/Python routing
as well as to Prettier. The command uses Git inventory, not recursive traversal of
ignored local directories; it does not format every file present on disk.

Root `tools/**/*.py` and `.pyi` now route to `nx run omni:tools-format`, using
`tools/run-python.cjs` and the existing workspace Ruff installation with
[tools/ruff.toml](../../tools/ruff.toml). This target formats selected files only;
it does not introduce lint autofixes, install dependencies or change application
Ruff policies. Direct invocation defaults to changed tooling files; an internal
`OMNI_FORMAT_FILES` JSON array can supply a bounded explicit selection. Missing
Ruff or formatter failure fails the command rather than silently skipping tools.

This review changes local tooling/configuration and formatting regression tests.
Platform, Analyzer, Ingestor, Query Service, Console, transport contracts, shared
runtime libraries, persistence, Kafka, storage paths and deployment behavior remain
unchanged. Architecture, ADR, service/data/flow docs and increment statuses need no
update because no runtime contract or activation changes. Graph results were stale
and did not index root tooling; direct target/launcher/test inspection supplies the
impact assessment rather than treating an empty graph radius as proof.

### Required verification

The setup is accepted when Codex can:

1. locate a known Java scheduler class and a known Python Kafka consumer through semantic search;
2. trace the impact of a shared Kafka payload or storage-path change;
3. identify affected callers, producers, consumers, tests, and documentation;
4. run change detection against a branch or working-tree diff;
5. refresh the graph after edits without requiring a full manual rebuild.

## Immediate Control 2: Nx AI Integration

Omni uses Nx 22.7.8, so its native AI integration should be evaluated before adding a separate general-purpose workspace MCP.

Run the non-mutating configuration audit first:

- npx nx configure-ai-agents --check=all

Then configure Codex from a dedicated branch:

- npx nx configure-ai-agents --agents=codex

Review the generated diff carefully. The command may update AGENTS.md, CLAUDE.md, MCP configuration, or skill directories. Preserve Omni's existing PowerShell, contract, storage, roadmap, and verification rules. Generated generic guidance must not replace project-specific policy.

The intended result is:

- Nx workspace-exploration and task-execution skills;
- valid project and target discovery rather than invented commands;
- affected-project and dependency-graph awareness;
- Nx MCP connectivity for Nx Cloud CI, task monitoring, and current Nx documentation;
- continued use of nx run project:target as the execution boundary.

## Repository Skill: manage-plans

Use the existing skill at:

.agents/skills/manage-plans/SKILL.md

The skill should activate when the owner asks Codex to continue, implement, reconcile, or report on the Omni roadmap. It should reference canonical repository documents rather than duplicate their full content.

Required workflow:

1. Read docs/plans/roadmap/README.md, implementation-increments.md, automation-rules.md, cross-phase-rules.md, and the selected phase file.
2. Reconcile main, existing branches, open pull requests, and CI before selecting work.
3. Continue in-progress or verification-pending work before selecting a new increment.
4. Refuse blocked, approval-required, manual, superseded, dependency-incomplete, or conflicting work.
5. Use code-review-graph before unfamiliar exploration and for impact-sensitive changes.
6. Inspect Nx project targets and run targeted checks before affected checks.
7. Use one branch and one draft pull request per increment.
8. Attempt implementation and attributable CI repair at most three times per scheduled run.
9. Never weaken tests, acceptance criteria, security checks, or contract guarantees to obtain a green result.
10. Produce the canonical daily implementation report and record evidence changes.
11. Stop for owner input at the conditions defined in automation-rules.md.
12. Never merge automatically.

## Repository Skill: omni-vault-sync

Use the existing skill at:

.agents/skills/omni-vault-sync/SKILL.md

This skill should activate when the owner asks to synchronize product notes, evidence, milestones, or public-sharing status.

Required workflow:

1. Read the latest default-branch commit, roadmap registry, root [`ReleaseNotes.md`](../../ReleaseNotes.md), merged pull requests, and successful CI evidence.
2. Compare those facts with the Omni product-vault Roadmap, Implementation Evidence, Milestones, and related summaries.
3. Report drift before writing.
4. Update only factual summaries and evidence links; do not move canonical technical decisions out of the repository.
5. Preserve the distinction between source present, locally verified, CI evidenced, and production verified.
6. Do not mark a milestone complete from source presence alone.
7. Update public-sharing drafts only after their milestone evidence changes.
8. Run link/path validation for changed vault documentation.

If the vault is not mounted or writable in the execution environment, the skill should emit a structured drift report rather than guessing or silently skipping synchronization.

## Existing GitHub Integration

The connected GitHub plugin already covers repository metadata, branches, pull requests, reviews, comments, and workflow inspection. Do not install a second general GitHub MCP unless a documented capability gap appears.

GitHub CLI remains a useful local prerequisite for workflows that explicitly depend on gh authentication or local branch-to-PR discovery, but it should complement rather than duplicate the connected GitHub integration.

## Deferred Skills

### security-threat-model

Install before Phase 5 portable deployment or Phase 6 Omni Console exposes additional trust boundaries. The threat model should cover:

- external market-data providers and licensing constraints;
- Platform APIs and future Console authentication;
- Kafka producer and consumer boundaries;
- PostgreSQL operational state and migrations;
- MinIO/S3-compatible datasets, manifests, and credentials;
- Telegram delivery;
- CI, dependency supply chain, generated protobuf output, and secrets.

### Playwright

Add when a browser-facing Omni Console exists. Use it to verify operator journeys such as job observation, dataset inspection, analysis execution, and failure recovery. It is not useful for the current backend-only product boundary.

### Sentry

Add only after Sentry is selected and instrumented. Until then, define observability through application logs, metrics, health checks, and existing runtime tools rather than installing an unused service-specific skill.

## Controls Not Recommended Now

Do not add the following by default:

- a second GitHub MCP;
- generic filesystem or shell MCP servers;
- write-capable PostgreSQL, Kafka, MinIO, or S3 administration MCPs;
- a Docker MCP gateway solely to execute commands already owned by Nx targets;
- production credentials in MCP configuration;
- tools that mutate roadmap state, merge pull requests, delete data, or run migrations without approval.

Direct data-plane or control-plane MCP access can bypass the repository's ownership rules. If runtime inspection later requires an MCP, prefer a purpose-built read-only server with:

- environment allow lists;
- read-only credentials;
- explicit project or database scope;
- tool allow lists;
- write approvals enabled;
- audit logging;
- no access to production secrets from untrusted branches.

## Project-Scoped Codex Configuration

Prefer a trusted, repository-scoped .codex/config.toml for Omni-specific MCP servers. Keep user-wide configuration limited to tools that genuinely apply to every repository.

For each server:

- set an explicit working directory;
- use a pinned command or package version;
- forward only required environment variables;
- enable only required tools;
- require startup when repository rules depend on the server;
- prompt for writes or disable write tools entirely;
- set bounded startup and tool timeouts;
- never store secrets directly in tracked configuration.

## Rollout Order

1. Work from an actual Omni checkout rather than the product-vault directory.
2. Install missing developer prerequisites required by the repository, including Docker for Compose-based local infrastructure and an isolated Python/uv tool runtime for code-review-graph.
3. Configure and verify code-review-graph.
4. Run the Nx AI configuration audit.
5. Apply Nx Codex integration on a review branch and reconcile generated guidance with existing rules.
6. Verify manage-plans against the current registry.
7. Create and test omni-vault-sync.
8. Install security-threat-model before deployment exposure expands.
9. Add Playwright and Sentry only when their product phases and runtime dependencies exist.

## Acceptance Criteria

The tooling rollout is complete when:

- Codex lists code-review-graph and Nx MCP as enabled for the Omni project;
- graph tools work across representative Java and Python paths;
- Nx skills discover real projects and targets without bypassing Nx;
- generated agent guidance preserves all existing Omni-specific rules;
- a shared-contract test change produces an impact report and appropriate affected checks;
- Codex can inspect draft-PR CI and report failures with branch and commit identity;
- the roadmap operator selects only eligible work and always leaves a draft PR;
- the vault-sync skill detects a deliberately introduced roadmap mismatch;
- no duplicate GitHub integration or broad infrastructure write surface is introduced;
- no credentials are committed;
- installation and rollback instructions are documented.

## Risks and Mitigations

| Risk                                                       | Mitigation                                                                      |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Generated Nx guidance overwrites repository-specific rules | Configure on a branch, review the full diff, and preserve canonical Omni policy |
| Graph data becomes stale                                   | Enable documented incremental refresh and verify status at session start        |
| MCP tools expand mutation authority                        | Use project scope, tool allow lists, read-only credentials, and write approvals |
| Skills duplicate canonical roadmap prose                   | Link to canonical documents and keep skills procedural                          |
| Vault summaries become a second source of truth            | Repository evidence always wins; sync after verified changes                    |
| Tool upgrades change automation behavior                   | Pin validated versions and upgrade through reviewable pull requests             |
| Too many skills dilute triggering accuracy                 | Install only phase-relevant skills with narrow descriptions                     |

## References

- [Agent and Development Rules](../../AGENTS.md)
- [Roadmap Automation Rules](../plans/roadmap/automation-rules.md)
- [Roadmap](../plans/roadmap/README.md)
- [Draft PR #9](https://github.com/tanlocit9/omni/pull/9)
- [OpenAI Codex skills](https://developers.openai.com/codex/skills)
- [OpenAI Codex MCP](https://developers.openai.com/codex/mcp)
- [Nx AI setup](https://nx.dev/docs/getting-started/ai-setup)
- [Nx MCP reference](https://nx.dev/docs/reference/nx-mcp)
- [code-review-graph](https://code-review-graph.com/)
- [OpenAI curated skills](https://github.com/openai/skills/tree/main/skills/.curated)
