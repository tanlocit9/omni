const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const catalogPath = 'docs/plans/README.md';
const registryPath = 'docs/plans/registry.md';
const preCutoverRegistryPath =
  'docs/plans/roadmap/implementation-increments.md';
const catalogColumns = ['key', 'plan', 'owner', 'lifecycle'];
const incrementColumns = [
  'id',
  'title',
  'status',
  'priority',
  'depends_on',
  'owned_modules',
  'execution_mode',
  'requires_owner_decision',
  'pr',
  'last_verified_commit',
];
const registryColumns = [...incrementColumns];
registryColumns.splice(5, 0, 'blocks');
const statuses = [
  'pending',
  'ready',
  'in_progress',
  'blocked',
  'verification_pending',
  'completed',
  'superseded',
];
const priorities = ['critical', 'high', 'medium', 'low'];
const modes = ['autonomous', 'approval_required', 'manual'];
const reservedKeys = ['SYS', 'TD', 'MIG', 'ADR', 'OW'];

function cells(line) {
  const trimmed = line.trim();
  if (!trimmed.startsWith('|') || !trimmed.endsWith('|')) return [];
  return trimmed
    .slice(1, -1)
    .split(/(?<=(?<!\\)(?:\\\\)*)\|/)
    .map((cell) => cell.trim());
}

function markdownTables(markdown, schema, file) {
  const lines = markdown.split(/\r?\n/);
  const tables = [];
  let fence = '';
  for (let index = 0; index < lines.length; index += 1) {
    const marker = lines[index].match(/^ {0,3}(`{3,}|~{3,})(.*)$/);
    if (marker) {
      if (!fence) fence = marker[1];
      else if (marker[1].startsWith(fence) && !marker[2].trim()) fence = '';
      continue;
    }
    if (fence) continue;
    const columns = cells(lines[index]).map((cell) => cell.toLowerCase());
    const separator = cells(lines[index + 1] || '');
    if (
      !columns.length ||
      columns.length !== separator.length ||
      !separator.every((cell) => /^:?-{3,}:?$/.test(cell))
    ) {
      if (sameColumns(columns, schema)) {
        throw new Error(`${file}:${index + 1}: invalid table separator`);
      }
      continue;
    }
    const rows = [];
    index += 2;
    for (; index < lines.length; index += 1) {
      const row = cells(lines[index]);
      if (!row.length) {
        if (lines[index].includes('|')) {
          throw new Error(
            `${file}:${
              index + 1
            }: invalid table row, expected opening and closing pipes`
          );
        }
        break;
      }
      rows.push({ row, line: index + 1 });
    }
    index -= 1;
    tables.push({ columns, rows });
  }
  return tables;
}

function sameColumns(actual, expected) {
  return (
    actual.length === expected.length &&
    expected.every((column, index) => actual[index] === column)
  );
}

function checkedRow(row, columns, source) {
  if (row.length !== columns.length || row.some((cell) => !cell)) {
    throw new Error(`${source}: expected ${columns.length} nonempty columns`);
  }
  return Object.fromEntries(
    columns.map((column, index) => [column, row[index]])
  );
}

function readCatalog(root) {
  const matches = markdownTables(
    fs.readFileSync(path.join(root, catalogPath), 'utf8'),
    catalogColumns,
    catalogPath
  ).filter((table) => sameColumns(table.columns, catalogColumns));
  if (matches.length !== 1 || !matches[0].rows.length) {
    throw new Error(`${catalogPath}: expected one nonempty plan catalog`);
  }
  const keys = new Set();
  return matches[0].rows.map(({ row, line }) => {
    const source = `${catalogPath}:${line}`;
    const { key, plan, lifecycle } = checkedRow(row, catalogColumns, source);
    if (keys.has(key.toUpperCase())) {
      throw new Error(`${source}: duplicate plan key ${key}`);
    }
    if (!/^[A-Z]{2,5}$/.test(key) || reservedKeys.includes(key)) {
      throw new Error(`${source}: invalid or reserved plan key ${key}`);
    }
    keys.add(key);
    const link = /^\[[^\]]+\]\(([^)]+)\)$/.exec(plan)?.[1];
    const archived = lifecycle.toLowerCase() === 'archived';
    const prefix = archived ? '\\.\\./archive/plans/' : '';
    const location = new RegExp(
      `^${prefix}${key}-[a-z0-9]+(?:-[a-z0-9]+)*/README\\.md$`
    );
    if (!link || !location.test(link)) {
      throw new Error(
        `${source}: ${key} needs a matching plan-folder README link`
      );
    }
    const readme = path.posix.normalize(`docs/plans/${link}`);
    if (
      !fs.statSync(path.join(root, readme), { throwIfNoEntry: false })?.isFile()
    ) {
      throw new Error(`${source}: missing ${readme}`);
    }
    return {
      key,
      link,
      archived,
      paused: ['deferred', 'on hold'].includes(lifecycle.toLowerCase()),
      file: path.posix.join(path.posix.dirname(readme), 'increments.md'),
    };
  });
}

// Frozen cutover ranges, in the original registry's tie order. Never infer
// historical assignments from the proposed tree or an editable archive.
// Each tuple gives phase, first and last increment, plan key and first sequence.
const historicalIds = new Map();
for (const [phase, first, last, key, start] of [
  [0, 1, 2, 'CORE', 1],
  [1, 0, 4, 'CORE', 3],
  [2, 1, 3, 'PROTO', 1],
  [3, 1, 5, 'DATA', 1],
  [4, 1, 3, 'GUARD', 1],
  [5, 1, 4, 'DEP', 1],
  [6, 1, 4, 'QUERY', 1],
  [7, 1, 3, 'QUERY', 5],
  [8, 1, 5, 'NOTIF', 1],
  [9, 1, 5, 'INTRA', 1],
  [10, 0, 3, 'TICK', 1],
  [11, 1, 5, 'LOG', 1],
  [12, 1, 4, 'WRK', 1],
  [13, 1, 4, 'OPS', 1],
  [14, 1, 12, 'DAG', 1],
  [15, 1, 3, 'IND', 1],
]) {
  for (let i = first; i <= last; i++) {
    const sequence = String(start + i - first).padStart(2, '0');
    historicalIds.set(`P${phase}-I${i}`, `${key}-${sequence}`);
  }
}
const cutoverOrder = new Map(
  [...historicalIds.values()].map((id, index) => [id, index])
);

function identity(id, source) {
  const domain = /^([A-Z]{2,5})-(0[1-9]|[1-9]\d+)$/.exec(id);
  if (!domain) {
    throw new Error(`${source}: invalid increment ID ${id}`);
  }
  const [, key, number] = domain;
  return {
    key,
    number: BigInt(number),
    order: cutoverOrder.get(id) ?? cutoverOrder.size,
  };
}

function list(value, column, source) {
  if (!/^\[[^\[\]]*\]$/.test(value)) {
    throw new Error(`${source}: ${column} must be a bracketed list`);
  }
  const contents = value.slice(1, -1).trim();
  const elements = contents
    ? contents.split(',').map((entry) => entry.trim())
    : [];
  if (
    elements.some((entry) => !entry) ||
    elements.length !== new Set(elements).size
  ) {
    throw new Error(
      `${source}: ${column} contains an empty or duplicate entry`
    );
  }
  return elements;
}

function readIncrements(root, plans) {
  const registered = new Map();
  const reserved = new Map();
  const catalogFiles = new Set(plans.map((plan) => plan.file));
  for (const directory of ['docs/plans', 'docs/archive/plans']) {
    const entries = fs.existsSync(path.join(root, directory))
      ? fs.readdirSync(path.join(root, directory), { withFileTypes: true })
      : [];
    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      const folder = `${directory}/${entry.name}`;
      const file = `${folder}/increments.md`;
      const keyedPlan = /^[A-Z]{2,5}-/.test(entry.name);
      if (
        !catalogFiles.has(file) &&
        (fs.existsSync(path.join(root, file)) ||
          (keyedPlan && fs.existsSync(path.join(root, folder, 'README.md'))))
      ) {
        throw new Error(`${folder}: owning plan is missing from the catalog`);
      }
    }
  }
  for (const plan of plans) {
    const file = path.join(root, plan.file);
    if (!fs.existsSync(file)) continue;
    const tables = markdownTables(
      fs.readFileSync(file, 'utf8'),
      incrementColumns,
      plan.file
    );
    const scheduled = tables.filter((table) =>
      sameColumns(table.columns, incrementColumns)
    );
    if (scheduled.length > 1 || (plan.archived && scheduled.length)) {
      throw new Error(
        `${plan.file}: expected at most one scheduled table per active plan`
      );
    }
    for (const table of tables) {
      const approved = table === scheduled[0];
      if (
        !approved &&
        table.columns.some((column) =>
          incrementColumns.slice(4).includes(column)
        )
      ) {
        throw new Error(
          `${
            plan.file
          }: invalid scheduled increment columns, expected ${incrementColumns.join(
            ', '
          )}`
        );
      }
      for (const { row, line } of table.rows) {
        const source = `${plan.file}:${line}`;
        const id = row[0].replace(/^`([^`]+)`$/, '$1');
        if (!approved && !/^(?:[A-Z]{2,5}-\d|P\d+-I\d)/.test(id)) continue;
        const key = identity(id, source);
        if (key.key !== plan.key) {
          throw new Error(
            `${source}: ${id} belongs to ${key.key}, not ${plan.key}`
          );
        }
        if (reserved.has(id)) {
          throw new Error(
            `${source}: duplicate increment ID ${id}, first seen at ${reserved.get(
              id
            )}`
          );
        }
        reserved.set(id, source);
        if (!approved) continue;
        const record = checkedRow(row, incrementColumns, source);
        record.id = id;
        if (!statuses.includes(record.status))
          throw new Error(`${source}: invalid status ${record.status}`);
        if (!priorities.includes(record.priority))
          throw new Error(`${source}: invalid priority ${record.priority}`);
        if (!modes.includes(record.execution_mode))
          throw new Error(
            `${source}: invalid execution mode ${record.execution_mode}`
          );
        if (!['true', 'false'].includes(record.requires_owner_decision)) {
          throw new Error(
            `${source}: requires_owner_decision must be true or false`
          );
        }
        if (
          plan.paused &&
          !['completed', 'superseded'].includes(record.status) &&
          (['ready', 'in_progress'].includes(record.status) ||
            record.execution_mode === 'autonomous' ||
            record.requires_owner_decision !== 'true')
        ) {
          throw new Error(
            `${source}: paused plan ${plan.key} requires inactive work and an owner gate`
          );
        }
        if (!list(record.owned_modules, 'owned_modules', source).length) {
          throw new Error(`${source}: owned_modules cannot be empty`);
        }
        if (
          record.pr !== 'null' &&
          !/^https:\/\/github\.com\/[^/\s]+\/[^/\s]+\/pull\/[1-9]\d*$/.test(
            record.pr
          )
        ) {
          throw new Error(
            `${source}: pr must be a GitHub pull request URL or null`
          );
        }
        if (
          record.last_verified_commit !== 'null' &&
          !/^[a-f\d]{7,40}$/.test(record.last_verified_commit)
        ) {
          throw new Error(
            `${source}: last_verified_commit must be a Git SHA or null`
          );
        }
        const dependencies = list(record.depends_on, 'depends_on', source);
        registered.set(id, { ...record, key, source, dependencies, plan });
      }
    }
  }
  return registered;
}

function compareIds(first, second) {
  if (first.order !== second.order) return first.order - second.order;
  if (first.key !== second.key) return first.key < second.key ? -1 : 1;
  if (first.number === second.number) return 0;
  return first.number < second.number ? -1 : 1;
}

function validateDependencies(registered) {
  const visited = new Set();
  const chain = new Set();
  function visit(record) {
    if (chain.has(record.id)) {
      throw new Error(`Dependency cycle: ${[...chain, record.id].join(' → ')}`);
    }
    if (visited.has(record.id)) return;
    chain.add(record.id);
    for (const id of record.dependencies) {
      if (!registered.has(id)) {
        throw new Error(
          `${record.source}: ${record.id} depends on unknown or unscheduled increment ${id}`
        );
      }
      visit(registered.get(id));
    }
    if (
      (record.status === 'ready' || record.status === 'completed') &&
      record.dependencies.some(
        (id) => registered.get(id).status !== 'completed'
      )
    ) {
      throw new Error(
        `${record.source}: ${record.id} must have completed dependencies before ${record.status}`
      );
    }
    if (
      record.status === 'ready' &&
      (record.execution_mode !== 'autonomous' ||
        record.requires_owner_decision !== 'false')
    ) {
      throw new Error(
        `${record.source}: ${record.id} must have no execution or owner gate before ready`
      );
    }
    chain.delete(record.id);
    visited.add(record.id);
  }
  registered.forEach(visit);
}

function table(columns, rows) {
  return [
    '<!-- prettier-ignore -->',
    columns,
    columns.map(() => '---'),
    ...rows,
  ]
    .map((row) => (Array.isArray(row) ? `| ${row.join(' | ')} |` : row))
    .join('\n');
}

function renderRegistry(root) {
  const plans = readCatalog(root);
  const registered = readIncrements(root, plans);
  validateDependencies(registered);
  const records = [...registered.values()].sort((a, b) =>
    compareIds(a.key, b.key)
  );
  const blocks = new Map(records.map(({ id }) => [id, []]));
  const counts = Object.fromEntries(statuses.map((status) => [status, 0]));
  const sources = new Set();
  for (const record of records) {
    counts[record.status] += 1;
    sources.add(record.plan);
    for (const predecessor of record.dependencies)
      blocks.get(predecessor).push(record.id);
  }
  const node = (id) => `increment_${id.replace('-', '_')}`;
  return [
    '<!-- Generated by nx run omni:roadmap. Edit the owning plan, then regenerate. -->',
    '',
    '# Dependency-Ordered Increment Registry',
    '',
    'This view covers registered increments. Use the [plan catalog](README.md) for ownership and the [roadmap](../ROADMAP.md) for scheduling context. Dependencies come from the owning plans. The blocks column shows their reverse edges.',
    '',
    '## Progress',
    '',
    `Registered increments: ${records.length}.`,
    '',
    table(
      ['Status', 'Count'],
      statuses.map((status) => ['`' + status + '`', counts[status]])
    ),
    '',
    '## Increment registry',
    '',
    table(
      registryColumns,
      records.map((record) =>
        registryColumns.map((column) =>
          column === 'blocks'
            ? `[${blocks.get(record.id).join(', ')}]`
            : record[column]
        )
      )
    ),
    '',
    '## Owning increment records',
    '',
    ...[...sources].map(
      ({ key, link }) => `- [${key}](${path.posix.dirname(link)}/increments.md)`
    ),
    '',
    '## Dependency graph',
    '',
    '```mermaid',
    'flowchart TD',
    ...records.map(({ id }) => `  ${node(id)}["${id}"]`),
    ...records.flatMap(({ id, dependencies }) =>
      dependencies.map((dependency) => `  ${node(dependency)} --> ${node(id)}`)
    ),
    '```',
    '',
  ].join('\n');
}

function registryIds(markdown, source, historical = false) {
  const matches = markdownTables(markdown, registryColumns, source).filter(
    (table) => sameColumns(table.columns, registryColumns)
  );
  if (matches.length !== 1 || !matches[0].rows.length) {
    throw new Error(`${source}: expected one nonempty registry table`);
  }
  const seen = new Set();
  return matches[0].rows.map(({ row, line }) => {
    const location = `${source}:${line}`;
    const { id } = checkedRow(row, registryColumns, location);
    const canonical = historical ? historicalIds.get(id) ?? id : id;
    identity(canonical, location);
    if (seen.has(canonical)) {
      throw new Error(`${location}: duplicate registry ID ${canonical}`);
    }
    seen.add(canonical);
    return canonical;
  });
}

function checkRegistryRetention(root, baseline, current) {
  if (!/^(?!0{40}$)[0-9a-f]{40}$/.test(baseline)) {
    throw new Error('--retain-from requires a full nonzero Git commit SHA');
  }
  const git = (...args) =>
    execFileSync('git', args, {
      cwd: root,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
    });
  let previous;
  let source;
  try {
    git('cat-file', '-e', `${baseline}^{commit}`);
    const baselinePath = git(
      'ls-tree',
      '--name-only',
      baseline,
      '--',
      registryPath
    ).trim()
      ? registryPath
      : preCutoverRegistryPath;
    source = `${baseline}:${baselinePath}`;
    previous = git('show', source);
  } catch (error) {
    throw new Error(
      `Cannot read registry baseline ${source ?? baseline}: ${error.message}`
    );
  }
  const currentIds = new Set(registryIds(current, registryPath));
  const missing = registryIds(previous, source, true).filter(
    (id) => !currentIds.has(id)
  );
  if (missing.length) {
    throw new Error(
      `Dropped registered increments: ${missing.join(
        ', '
      )}. Preserve their IDs and record superseded work in the owning plans.`
    );
  }
}

function run(root, check, baseline) {
  const expected = renderRegistry(root);
  const output = path.join(root, registryPath);
  const current = fs.existsSync(output)
    ? fs.readFileSync(output, 'utf8').replace(/\r\n/g, '\n')
    : '';
  if (check && current !== expected) {
    throw new Error(
      `${registryPath} is missing or stale. Run nx run omni:roadmap.`
    );
  }
  if (baseline !== undefined) checkRegistryRetention(root, baseline, expected);
  if (!check && current !== expected) fs.writeFileSync(output, expected);
}

if (require.main === module) {
  try {
    const args = process.argv.slice(2);
    const check = args[0] === '--check';
    const retain = check && args.length === 3 && args[1] === '--retain-from';
    if (args.length && !(check && args.length === 1) && !retain) {
      throw new Error(
        'Usage: node tools/roadmap.cjs [--check [--retain-from <commit>]]'
      );
    }
    run(path.resolve(__dirname, '..'), check, retain ? args[2] : undefined);
    console.log(
      `${registryPath} ${args.length ? 'is current' : 'is generated'}.`
    );
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}

module.exports = { renderRegistry, run };
