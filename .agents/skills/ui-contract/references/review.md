# UI Contract

Follow the target workspace’s AGENTS.md and applicable local instructions. When working in Omni, follow its graph and Nx workflow. Pair with review-changes for a scoped code review when available. Resolve profile.md relative to this skill. Resolve project rules and UI-CONTRACT.md in the target app, even when this skill was installed globally.

Respond in the user's language. Match the requested scope. For review or proposal, leave the target repository unchanged. For implementation, preserve existing behavior outside scope.

## Establish the contract
1. Identify the target app, platform, revision, user task and route. Read applicable repository instructions, approved decisions, design system, project UI contract, build targets and tests. Look for UI-CONTRACT.md near the app. Resolve conflicting sources explicitly. Distinguish approved rules, observed conventions and proposals. Never promote one screen's behavior to project policy by repetition alone.
2. Sample a mature flow and a contrasting flow where possible. Trace input → owner → request or local operation → mapping → render → user intent → recovery. Record paths and lines. Inspect tokens, components, state types, real errors and tests. If only designs are available, mark code boundaries unverified.
3. For bootstrap, fill [the project template](profile.md) from evidence. Keep project names, token values, frameworks, domain semantics and commands in the project profile. For an existing profile, report only relevant changes. Never import a previous project's defaults. If evidence is missing, state the assumption and a way to verify it.

## Evaluate both layers together
- Design system. Map each region to existing components, variants, semantic tokens and layout conventions. Specify hierarchy, overflow, narrow layouts, text enlargement, keyboard/focus or native navigation, accessible names and non-color feedback. Reuse before extracting. Justify exceptions such as data-driven chart palettes.
- Architecture. Identify who owns navigation, filters, selection, transient focus, data, authorization and mutations. Keep business decisions with their authoritative owner. Map transport values to display semantics at a named boundary. Shared presentation receives display data and emits intents. Local interaction state may stay local. A small pure mapping can suffice. Do not prescribe a new store, framework or file per layer.
- For each independent region, specify valid input states and impossible combinations. Empty requires successful resolution for the current identity. Distinguish missing from zero. Model stale, partial, unavailable and refreshing only where supported. Specify what stays visible during retry, identity change and out-of-order completion. Do not infer completion from acceptance. For consequential actions describe scope, confirmation or undo, repeat submission, failure and focus recovery.
- Pair every material rule with a test or review procedure. Assert both required and forbidden output in the same region. Prefer existing checks. Use automated restrictions only for mechanically identifiable violations. Baseline legacy exceptions with scope and removal trigger.

## Deliver
- Proposal → project profile, evidenced gaps, smallest pilot, migration sequence and non-goals. Label draft rules.
- Review → prioritize misleading or blocked workflows before cosmetic drift. Give evidence, impact, rule, minimal fix and reproduction. Separate risks from confirmed behavior. Do not score unknowns as failures.
- Implementation → change the smallest vertical slice, add regression checks, run scoped project targets and review the diff. Test actual interactions and relevant viewports when available. Report what ran, what remains unverified and rollback.
- Check portability before finishing. A static page should not acquire polling states. A native app should not inherit DOM or CSS requirements. A project with no shared library can name existing local patterns.
