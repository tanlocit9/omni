# UI Contract Tooling

## Distribution and maintenance

Maintain the source at `.agents/skills/review-frontend` in Omni. Update `contract.json` and corresponding checks together. From the skill directory, run `node --test scripts/run.test.mjs`.

Standalone installs include the scanner guide and tools only. From a trusted Omni checkout or unpacked release root, run

    node .agents/skills/review-frontend/scripts/install.mjs /path/to/consumer
    node .agents/skills/review-frontend/scripts/install.mjs /path/to/consumer --update

The latter also installs if missing. It stages a complete replacement, retaining the old skill outside skills in .agents/.ui-backup-*/previous. Keep backups out of commits. To roll back move the active skill aside and restore previous as .agents/skills/review-frontend. Reload agent discovery or start a new session. Installation never edits app code. For review and fixes in one task invoke "$review-frontend standardize this app, fix confirmed findings and rerun tests". Avoid modifying the installed copy.

## Coverage
Commands take a directory within cwd and optional limit 1–100 per section. Discovery counts PascalCase declarations in JSX/TSX/Vue/Svelte, CSS variable names and literal path declarations. Duplicate groups compare trimmed files normalized for CRLF or repeated names. Groups show up to four examples. Routes checks same-line path properties and attributes, skipping parameter segments for casing. Absolute patterns normalize parameter names for potential collisions. Nested scope, file-based routers, dynamic paths, singular nouns, comments and generated code require manual verification. Discovery, duplicates and routes skip .test., .spec. and .stories. files. Audit skips those files and flags color literals, possible query secrets, numeric maxLength and fetch in shared/ui. Scans skip hidden entries, dependencies under node_modules, vendor, build, dist, coverage, symlinks and files over 1 MiB. Supported extensions are JS/TS with optional JSX, CSS/SCSS, Vue, Svelte and HTML. Findings are heuristics. Inspect before editing.

## Extensions
Local ui-contract.json rules and checks are ignored. Only theme reads optional palettes, e.g. {"themes":{"ocean":{"color-console-canvas":"#102030","color-console-accent":"#92deff"}}}. Run theme ocean to preview and theme ocean --write to create theme-ocean.css exclusively. Unknown names use a sample palette. Match tokens to the app, import after base styles, set data-theme="ocean", verify computed styles, contrast and keyboard focus.

Add trusted scripts/commands/<name>.mjs in Omni exporting default function run(args, config) returning an object. Use lowercase kebab-case and reserve list. Include tests. Contract groups guide agent review, only implemented checks run automatically.
