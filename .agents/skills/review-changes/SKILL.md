---
name: review-changes
description: Inspect a bounded diff for concrete regressions affecting current callers, correctness or safety. Use review-architecture for design decisions and review-frontend for Console UX.
---

# Review Changes

Follow the [review policy](../../references/review-policy.md). Limit findings to the requested comparison and directly affected behavior.

## Diff checks

1. Establish the exact comparison and run [change detection](../../references/graph-workflow.md) unless the matching result is already available. Fill caller gaps using the [source trace](../explore-codebase/SKILL.md#source-trace).
2. Review changed and directly impacted behavior against source/configuration and
   canonical ownership/contracts. Explicitly follow applicable HTTP/Kafka/storage,
   persistence, retry, transaction, authorization and concurrency boundaries;
   bounded graph hops cannot prove other services unaffected.
3. Investigate concrete risks and inspect relevant tests. Graph tests_for links,
   test-file presence and test names are discovery evidence only. Distinguish
   executed results/attributable coverage from unexecuted expectations. Run checks
   only when authorized and use declared Nx targets.
4. Report actionable findings in severity order with file/line, trigger, impact
   and evidence. Recommend focused regression cases where a risk lacks proof.
   Avoid speculative defects and generic cleanup unrelated to the requested scope.

Return the regression evidence to the calling workflow. For standalone reviews, use the reporting rules below.

## Standalone review

If no actionable defect is found, say so and state material review/verification
limits. Give a merge recommendation only when requested; never merge automatically.
Use the audit-only workflow in [manage-plans](../manage-plans/SKILL.md)
for a documentation audit and [finalize-increment](../finalize-increment/SKILL.md) for the
complete increment acceptance/coverage gate. A code review does not replace either.
