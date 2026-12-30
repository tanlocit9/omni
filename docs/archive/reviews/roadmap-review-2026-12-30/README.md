# Omni roadmap review · 2026-12-30

Working papers for a local source review. No scheduling, completion, runtime or migration decision changes here.

1. [Frozen roadmap](baseline.md) — what main recorded at d0c7e4c.
2. [Discussion delta](delta.md) — what to check, extend or merge.
3. [Simplification proposal](simplification.md) — sample landing page, plan boundaries and shorter release notes.
4. [Plan keys](plan-keys.md) — allocation, IDs and naming examples.
5. [Plan 031 pilot](MSI-pilot.md) — follow MSI-44 through the proposed layout.

## Direct migration rule

Apply throughout this review, the pilot, subsequent plans and their agent instructions. Carry this rule into the plan template and repository guidance during conversion.

- **No backward compatibility required.** Migrate directly. Update all active callers, links, tests, templates and automation in the same change. Remove old paths, aliases, shims, dual readers and fallback formats. Do not request a compatibility review or issue warnings for changes with no data impact.
- **Warn only for data impact.** Before a change that affects or could affect data, describe the dataset or persisted state, affected range and consumers, possible loss, reinterpretation or recomputation, validation and recovery. If uncertain about data effects, state what must be checked. Examples include persisted schema, Parquet identity, Kafka offsets and retained proof versions.
- A data warning does not require maintaining the old implementation. Follow the migration process for retained changes. This documentation PR does not authorize modifying retained data or deploying services.

## Execution record

The local integration work consumed PR #50 at `e269de2` on top of
`d0c7e4c`. The material in this folder records the input decisions and audit
evidence. Start current work from the [roadmap](../../../ROADMAP.md) and
[plan catalog](../../../plans/README.md).

- [Source review](source-review.md) covers plan ownership and remaining gates.
- [Skill review](skill-review.md) covers overlap, evidence reuse and local checks.
- [Migration verification](verification.md) records the inventory and workflow exercises.
- [MSI verification](../../../plans/MSI-market-structure/verification.md)
  contains the component and isolated PostgreSQL results from the pilot.
