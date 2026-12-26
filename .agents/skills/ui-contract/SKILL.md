---
name: ui-contract
description: Review React and Tailwind code against an app's UI contract, bootstrap a project-specific contract, or fix confirmed deviations on request. Use for targeted checks of components, tokens, spacing, routes, and interaction states.
---

# UI Contract

1. Identify the app and requested scope. Read its repository instructions and
   any approved `UI-CONTRACT.md`, design-system rules, and route or state
   contracts. Use the [profile template](references/profile.md) when asked to
   bootstrap a contract. Record proposed rules and evidence gaps explicitly.
2. Run the bundled scanner from the target app root with Node 20 or later.
   Replace `<skill-dir>` with the installed skill directory and `src` with the
   frontend directory relative to the app root.

   ```sh
   node "<skill-dir>/scripts/run.mjs" review src
   node "<skill-dir>/scripts/run.mjs" rules react tailwind
   ```

   Use `rules` without arguments to list groups. Use `discover`, `duplicates`,
   or `routes` for focused inspection. Narrow the directory if results are
   truncated. See [tooling](references/extensions.md) for scanner coverage,
   installation, maintenance, and theme commands.
3. Verify each candidate against source and the app's approved rules. The CLI
   always uses bundled `contract.json`. Treat its numeric defaults and style
   rules as review prompts when the app has different or undocumented rules.
   Check token resolution, shared primitives, stable list identity, and user
   visible behavior. Use the [review guide](references/review.md) for state,
   accessibility, and architecture checks the scanner cannot establish.
4. In a review, report file and line, evidence, impact, applicable rule, and
   the smallest fix. Keep the app read-only. When asked to implement, fix
   confirmed deviations, preserve public URLs and API behavior unless the task
   changes them, and rerun the scoped scanner and relevant behavior checks.
   Report checks run and remaining uncertainty.

If the user explicitly requests an `agent-runner` review, use that skill where
available and follow its approval procedure. Run the local scan first, share
only the relevant rules and minimal redacted excerpts, and verify returned
findings against source. Continue locally if the runner is unavailable.
