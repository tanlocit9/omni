# Roadmap workflow verification

The migration base is local merge `25eddf4` (main `d0c7e4c`, PR #50
`e269de2`). The registry remains reproducible from repository metadata.

## Scope and evidence

| Surface                                     | Impact and verification                                                                                                                                                                                                                                      |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Scheduling workflow                         | Reconcile 71 registered records against the baseline. Values are preserved except 16 documentation ownership paths that follow their moves. Derive 19 corrected reverse-edge rows from the unchanged forward dependencies.                                   |
| Plan and backlog                            | The 32 original plan documents map to 19 non-archived owning plans, eight archives and five references folded into existing plans. MSI has 50 unique unscheduled checkpoints. Discovery ideas stay in the backlog.                                           |
| Documentation and policy                    | Check relative Markdown paths and anchors, former paths, generated output, fixture coverage and scoped formatting. Preserve the actual structure, ownership and quality gates in AGENTS and the shared skills.                                               |
| Platform and Analyzer                       | MSI pilot exercised focused intake, publication and replay fixtures. PostgreSQL intake branch coverage was 78/100. The dispatcher and matched cross-service acceptance remain open. See [MSI evidence](../../../plans/MSI-market-structure/verification.md). |
| Ingestor                                    | Upstream EOD handoff and provider scope were reviewed. The documentation migration contains no Ingestor implementation changes.                                                                                                                              |
| Query Service and Console                   | MSI focused reader/API and Console suites passed in their recorded scopes. Skill regression runs covered the Console scanner and Agent Runner.                                                                                                               |
| Shared libraries, contracts and persistence | The proof/lineage and READY-last boundaries are unchanged. Only Markdown and planning tools moved. The env example edits update document references. No Kafka, schema, retained byte, migration or deployment behavior was edited.                           |
| CI and operations                           | Workspace targets run registry generation/validation, fixture coverage and the Markdown auditor before CI chooses projects. Existing application CI gates remain active.                                                                                     |

## Workflow exercises

- **Review MSI progress.** The catalog leads to the MSI summary, increment
  inventory and verification matrix. Local component success and the isolated
  replay cases retain their individual evidence scopes.
- **Select eligible work.** The snapshot has zero ready rows. Under the
  current static rules, P8-I1 is the first verification candidate with an
  autonomous mode and completed dependencies, subject to current module
  ownership and run authorization. P15-I1 is in progress with an owner gate.
- **Review architecture and verify MSI-44.** Reuse the single scoped trace
  through Platform, Analyzer, Query and Console. The case matrix distinguishes
  missing branch coverage, dispatcher and full matched-stack evidence. The
  checkpoint remains outside the runnable registry.
- **Add DIV to the backlog.** The proposed key appears in the discovery entry.
  The fixture verifies that an unscheduled checkpoint cannot enter the queue
  or satisfy a registered dependency.
- **Generate and check.** Run `nx run omni:roadmap`,
  `nx run omni:roadmap-check` and `nx run omni:docs-links-check`. The tests
  reject cycles, duplicate numeric identities, unknown dependencies, malformed
  status and stale output.
- **Finalize a fixture.** An isolated MSI-44 proposal runs through `INCOMPLETE`
  and `PASS` in the real result recorder. Registry output stays identical and
  continues to exclude MSI-44. The fixture does not create real replay evidence
  or an owner attestation. Separate recorder tests enforce owner review.
- **Preserve an increment.** A Git-backed fixture deletes an unreferenced ID,
  regenerates successfully and then fails CI's retention check. The cutover
  case also modifies the archive in the proposed change and confirms the
  comparison still uses the pre-cutover Git blob. Additions and
  superseding an existing row preserve history and pass.

Run the local [skill audit](skill-review.md) and the [source review](source-review.md)
alongside the recorded check results. The hosted check status is tracked
against the draft pull request head.
