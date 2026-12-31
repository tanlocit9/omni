# UI Contract Review Guide

## Establish the contract
1. Identify the target app, platform, revision, user task and route. Read applicable repository instructions, approved decisions, design system, project UI contract, build targets and tests. Look for UI-CONTRACT.md near the app. Resolve conflicting sources explicitly. Distinguish approved rules, observed conventions and proposals. Never promote one screen's behavior to project policy by repetition alone.
2. Sample a mature flow and a contrasting flow where possible. Trace input → owner → request or local operation → mapping → render → user intent → recovery. Record paths and lines. Inspect tokens, components, state types, real errors and tests. If only designs are available, mark code boundaries unverified.
3. Record project names, token values, domain semantics, and verification commands in the [project profile](profile.md). For an existing profile, report relevant gaps or changes. If evidence is missing, state the assumption and how to verify it.

## Evaluate both layers together
- Design system. Map each region to existing components, variants, semantic tokens and layout conventions. Specify hierarchy, overflow, narrow layouts, text enlargement, keyboard/focus or native navigation, accessible names and non-color feedback. Reuse before extracting. Justify exceptions such as data-driven chart palettes.
- Tailwind. Resolve theme values from config, `@theme`, and CSS variables. Inspect `cn`, `clsx`, `cva`, conditional classes and responsive or dark variants before deciding whether an arbitrary value can use an existing semantic utility.
- Architecture. Identify who owns navigation, filters, selection, transient focus, data, authorization and mutations. Keep business decisions with their authoritative owner. Map transport values to display semantics at a named boundary. Shared presentation receives display data and emits intents. Local interaction state may stay local. A small pure mapping can suffice. Do not prescribe a new store, framework or file per layer.
- For each independent region, specify valid input states and impossible combinations. Empty requires successful resolution for the current identity. Distinguish missing from zero. Model stale, partial, unavailable and refreshing only where supported. Specify what stays visible during retry, identity change and out-of-order completion. Do not infer completion from acceptance. For consequential actions describe scope, confirmation or undo, repeat submission, failure and focus recovery.
- Pair every material rule with a test or review procedure. Assert both required and forbidden output in the same region. Prefer existing checks. Use automated restrictions only for mechanically identifiable violations. Baseline legacy exceptions with scope and removal trigger.

## Review operational workflows

Use the checks that match the changed workflow.

- **Navigation and layout.** Use a link with a real destination for navigation
  and a button for in-page actions. Verify direct load, reload, legacy links,
  malformed paths, and back/forward. When tabs reveal groups of links, keep
  keyboard focus, selected group, and active page coherent after navigation.
  Check first/last tab, hidden panels and focus after remount. Test a resizable
  or collapsible sidebar with pointer and keyboard, at narrow widths, and with
  stored preferences. Ensure the toggle and resize handle stay reachable and
  the handle stays within its bounds.
  For client-side routing, intercept only ordinary primary activation. Keep
  browser link actions available and share URL construction between link
  targets and in-app navigation.
- **Lists, filters, and polling.** Define result identity from the view,
  filters, time window and page or cursor. Reset pagination when identity
  changes, discard late responses, and render rows, totals and navigation only
  for the intended scope. Show any retained data as stale or refreshing.
  Distinguish an empty result from an empty page after the dataset shrinks.
  Put stale labels beside retained summaries as well as rows. Test filter
  changes from a later page, a failed refresh, and recovery.
- **Operational metrics.** State the unit, time window, sample or global
  scope, denominator and measurement coverage near the metric. Distinguish
  elapsed time from measured execution time, and recorded waits from current
  waits. Use stable row identities in sorted or polled tables. Test zero
  separately from missing data, an empty or truncated sample, and a zero or
  missing denominator before rendering ratios or progress indicators. Keep
  measurement coverage tied to the interval it qualifies.
- **Date ranges and review actions.** Derive effective bounds from the domain
  date and server constraints. Show the exact effective range and selection
  scope before confirmation. Test inclusive boundaries, leap dates, future
  limits, reversed ranges, and reset on scope change. Verify that preview or
  review leaves submission to the authorized action and carries the exact
  scope displayed in the preview.
- **Loading and controls.** Reuse the app's semantic styles for warnings and
  actions. Keep visible status text and announce meaningful transitions for
  loading, refreshing, waiting for input, and failure. Respect reduced-motion
  preferences. Check table scrolling and form control reachability on narrow
  screens.

## Deliver
- Proposal → project profile, evidenced gaps, smallest pilot, migration sequence and non-goals. Label draft rules.
- Review → prioritize misleading or blocked workflows before cosmetic drift. Give evidence, impact, rule, minimal fix and reproduction. Separate risks from confirmed behavior. Do not score unknowns as failures.
- Implementation → change the smallest vertical slice, add regression checks, run scoped project targets and review the diff. Test actual interactions and relevant viewports when available. Report what ran, what remains unverified and rollback.
- Apply only the state and presentation rules that fit the target surface. A project with no shared library can name existing local patterns.
