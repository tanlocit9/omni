# AGENTS.md

Canonical repository policy. Start with [ownership](docs/development/001-where-to-change.md)
and the relevant documents in the [docs index](docs/README.md). Load the applicable
[shared skill](.agents/skills) for its procedure. Use the [review policy](.agents/references/review-policy.md)
to choose one primary workflow. Apply the [graph workflow](.agents/references/graph-workflow.md),
[evidence policy](.agents/references/evidence-policy.md) and
[direct migration policy](.agents/references/migration-policy.md) where applicable.

## Required workflow

- Use code-review-graph before unfamiliar implementation exploration and before
  changing shared contracts, APIs, Kafka messages, storage paths, dataset ownership,
  or shared configuration. Run change detection after edits. Reuse [current results](.agents/references/graph-workflow.md#reuse-existing-evidence)
  across skills for the same scope. Apply the primary workflow once.
- Every feature plan and increment verification must reconcile graph impact with
  architecture, flows, Kafka, data lake, database, deployment, service, and ownership
  docs. Report impacts or concrete no-impact reasons for Platform, Analyzer,
  Ingestor, Query Service, Console, shared contracts/libraries, persistence,
  configuration, tests, and operations. Confirm gaps in bounded, stale, or missing
  graph results by inspecting source and docs.

## Worktree inspection boundary

- Establish the Git baseline once before editing. Track owned paths, re-read files
  before editing, and preserve unrelated changes. Repeat broad status/diff only
  for external changes, Git-dependent work, or commit/push/PR boundaries.
- Inspect history, remotes, PRs, tags, identity, or CI only when relevant. Branches,
  commits, tags, pushes, and PRs require an explicit request or explicit roadmap
  automation. Never merge automatically. Keep agent state in ignored local caches
  and use Git as the authority for worktree state.

## Agent delegation

- When worthwhile, use the separate `cheap_worker` Codex process for bounded
  tests, local behavior-preserving refactors, and repetitive work. Follow the
  [worker command, prompt and review procedure](docs/development/003-codex-control-and-tooling.md#agent-delegation).
  Workers need self-contained prompts, non-overlapping ownership, acceptance
  criteria, and the same Nx and verification boundaries as the primary agent.
- The primary agent resolves owner decisions, owns integration and reviews worker
  changes and evidence. It handles cross-service, contract, Kafka, storage, and
  shared-configuration changes directly. If the worker is unavailable, continue
  locally and report the fallback.

## Nx command boundary

- From the workspace root, inspect unfamiliar projects with `nx show project <project>`
  and run declared targets via `nx run <project>:<target>`. Use an underlying tool
  only when no suitable target exists and state the exception.
- Use Python Nx targets for dependencies, sync, and execution. After dependency
  edits, run the project's `install` and then `lock` targets. Python targets run
  from the project directory with intentional `app` imports. `apps/core` is `platform`.
- Submit PowerShell-only syntax with `powershell -NoProfile -Command "..."`.
  Run plain Nx commands directly.

<!-- nx configuration start-->
<!-- Leave the start & end comments to automatically receive updates. -->

Use available Nx MCP tools for project/configuration inspection and current docs.
Read `node_modules/@nx/<plugin>/PLUGIN.md` when relevant and present.

<!-- nx configuration end-->

<a id="verification-approval-gate"></a>

## Verification authority and scope

- Authorized work includes necessary build, test, coverage, lint, format,
  `nx affected`, executable docs checks, and isolated integration/E2E. Start with
  focused Nx targets and expand as evidence or required gates justify. Routine
  checks need no separate command approval. Respect explicit read-only, no-test,
  docs-only, or owner-run limits. Format only owned files.
- Clean up only disposable fixtures, containers, and outputs owned by the run.
  Retained-data changes or migrations, business-job triggers, Kafka offset resets,
  schedule/service activation, deployment, and Git publication need their own
  authorization. Isolate test fixtures from retained services and follow sandbox
  approvals.

## Required task closeout

- Review the final scoped diff, run applicable checks after the last edit, and fix
  and rerun failures within scope. Record required commands and results via
  [`tools/check_result.py`](tools/check_result.py). Inspect failing logs as needed.
  Report failures, missing checks, and checks **not run**. When required, verify
  hosted CI on the final PR head. Static checks and graphs are separate from
  executed behavioral evidence.
- Keep unrelated failures outside repair scope. Report pending verification when
  required checks fail, are unavailable, or are reserved for the owner.

## Blast-radius and coverage verification

- Map changed and directly impacted production files, critical symbols, and
  acceptance criteria to executed tests. Cover applicable success, failure, retry,
  compatibility, concurrency, transaction, authorization, READY-last, lineage,
  and data-loss branches.
- Critical components need at least 80% line and 80% branch coverage or the
  stricter plan threshold. Use attributable component coverage. Without
  instrumentation, use an explicit feature/source/test matrix and focused executed
  tests, and report the limitation. Git and CI metadata provide traceability.

## Manual verification result handoff

- Consume owner-run records without rerunning their checks. Label the evidence
  source and read `python tools/check_result.py conclusion --increment <ID>`.
  `INCOMPLETE` stays `verification_pending`. `FAIL` cannot complete an increment.
  Follow the [owner-run procedure](.agents/skills/finalize-increment/references/owner-run-verification.md)
  for recording results and handling checks that need to be repeated.
- Use [finalize-increment](.agents/skills/finalize-increment/SKILL.md) for increment
  verification, finalization, and explicit owner attestation. Attestation needs a
  complete passing gate, reconciled impact, a source/test matrix, and any available
  coverage target/report in the gate. After explicit owner review, bind
  `owner_verified` to the exact summary and manifest with `check_result.py attest`.
  Attribution is optional and supplied by the owner. Completion still requires
  every applicable acceptance, documentation, dependency, delivery, deployment,
  provider, and runtime gate.

<a id="dataset-manifest-rule"></a>

## Contract and data guardrails

- Use [canonical protobuf](libs/contracts/proto). Keep generated files tool-owned,
  preserve field numbers, and reserve removed numbers and names. Review producers,
  consumers, schemas/config, tests, and [Kafka contracts](docs/contracts/001-kafka-contracts.md)
  together. Send logical dataset references in Kafka and build storage paths from
  [s3-paths.yaml](configs/shared/s3-paths.yaml).
- Write and validate Parquet before committing work proofs and eligible READY.
  Keep READY last and preserve the last accepted version on failure. Depend on
  authoritative metadata and exact `dataVersion` lineage. `dependsOnDatasets`
  governs readiness/currentness and `dependsOnJobs` provides traceability. Wait
  or defer dispatch for missing or stale inputs regardless of cron gaps.
- Apply [PostgreSQL-only readiness](docs/references/020-i10-postgres-only-cutover.md).
  Runtime factories reject legacy/shadow selection and a disabled PostgreSQL
  reader. Missing proof, API, or bytes must fail or wait. Keep retired JSON manifests
  out of active reads and publication. Use [ADR-008](docs/adr/008-postgres-output-readiness.md)
  for inventory/proof/byte checks, matched services, write safety, and bounded
  recovery. Read [TD-020](docs/technical-debt/020-session-runtime-operations.md)
  before assessing continuous rollout, recovery, or 12-hour schedule activation.
- DAG-10 READY covers exact registered canonical Parquet rows. Enroll via canonical
  `atomicWorkId` with day, parameters, frozen upstream attempts, and approved
  versions. Partition identity, registration, and snapshot acceptance cannot
  establish READY. Whole-file snapshots are optional for enrollment and missing
  exact-date EOD cannot establish no-trade. See the [identity handoff](docs/references/007-p14-i10-work-identity.md)
  for NULL-provenance baselines, unresolved gates, and deferred worker recovery
  and tracing.

## Repository boundaries

- Put reusable Python in [py-common](libs/py-common), language-neutral contracts in
  [contracts](libs/contracts), and application behavior in its owning service.
- Edit [externals](externals) only when explicitly in scope. Keep secrets out of
  commits and provider credentials/regions out of handlers. Reuse existing
  Kafka/infrastructure ports and helpers. Start long-running watchers only on request.
- Manual job triggering stays deferred under [TD-017](docs/technical-debt/017-manual-request-rejection-audit.md).
  Future approved entrypoints must use Platform claims, dependency guards,
  registered producers, and the outbox. Force, bypass, and browser-to-Kafka
  paths are prohibited.

## Plans and documentation

- Use a [Migration Plan](docs/governance/002-migration-plan-standard.md) for
  transitions of retained state, storage/provider, or deployed contracts that
  require coordinated cutover, verification or recovery. Register it under
  [docs/migrations](docs/migrations/README.md). Implementation completion, PR
  approval and roadmap automation do not authorize retained migration, cutover,
  rollback or decommissioning; obtain separate owner authorization for each
  retained operation. Keep migration lifecycle separate from increment status.

- Follow the [plan standard](docs/governance/001-implementation-plan-standard.md).
  Find priorities in the [roadmap](docs/ROADMAP.md) and resolve plan keys through the
  [catalog](docs/plans/README.md). Refer to plans by key and increments by
  `KEY-NN` in current documents. Preserve literal run names for historical evidence.
  Keep unapproved ideas in the [backlog](docs/BACKLOG.md).
- Edit scheduled metadata in the owning plan's `increments.md` and run
  `nx run omni:roadmap` to regenerate the [registry](docs/plans/registry.md).
  `nx run omni:roadmap-check` validates the generated view.
- Use [manage-plans](.agents/skills/manage-plans/SKILL.md) to synchronize approved
  changes across the owning plan, affected canonical docs and agent guidance.
  Put applicable evidence with the plan. Use [ReleaseNotes.md](ReleaseNotes.md)
  for delivered changes and operator actions. Record concrete reasons for
  reviewed areas needing no update.
- After docs edits, run graph change detection and complete the static audit in
  that skill. Resolve missing, inconclusive, or failed audits before claiming
  documentation sync or increment completion.
