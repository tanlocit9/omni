const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync, spawnSync } = require('node:child_process');
const test = require('node:test');
const { renderRegistry, run } = require('../roadmap.cjs');

const catalogHeader = [
  '| Key | Plan | Owner | Lifecycle |',
  '| --- | --- | --- | --- |',
].join('\n');
const incrementHeader = [
  '| id | title | status | priority | depends_on | owned_modules | execution_mode | requires_owner_decision | pr | last_verified_commit |',
  '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |',
].join('\n');
const checkpointHeader = [
  '| Checkpoint | Scope | Evidence |',
  '| --- | --- | --- |',
].join('\n');
const catalogRow = (key, slug, lifecycle = 'active') =>
  `| ${key} | [Example](${
    lifecycle === 'archived' ? '../archive/plans/' : ''
  }${key}-${slug}/README.md) | Platform | ${lifecycle} |`;

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'omni-roadmap-'));
  t.after(() => fs.rmSync(root, { recursive: true }));
  function write(file, contents) {
    const destination = path.join(root, file);
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.writeFileSync(destination, contents);
  }
  write(
    'docs/plans/README.md',
    `${catalogHeader}\n${catalogRow('MSI', 'market-structure')}\n`
  );
  write('docs/plans/MSI-market-structure/README.md', '# Example\n');
  return {
    root,
    write,
    setIncrements: (contents) =>
      write('docs/plans/MSI-market-structure/increments.md', contents),
    output: path.join(root, 'docs/plans/registry.md'),
  };
}

function record(id, options = {}) {
  const {
    title = 'Example',
    status = 'pending',
    priority = 'high',
    depends = '[]',
    modules = '[docs]',
    mode = 'autonomous',
    decision = 'false',
    pr = 'null',
    sha = 'null',
  } = options;
  return `| ${id} | ${title} | ${status} | ${priority} | ${depends} | ${modules} | ${mode} | ${decision} | ${pr} | ${sha} |`;
}

function roadmapCommand({ root, write }) {
  const script = 'tools/roadmap.cjs';
  write(
    script,
    fs.readFileSync(path.join(__dirname, '../roadmap.cjs'), 'utf8')
  );
  return (...args) =>
    spawnSync(process.execPath, [script, ...args], {
      cwd: root,
      encoding: 'utf8',
    });
}

function commitBaseline(root) {
  const git = (...args) =>
    execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
  git('init', '--quiet');
  git('-c', 'core.autocrlf=false', 'add', '--', 'docs');
  git(
    '-c',
    'user.name=Roadmap Fixture',
    '-c',
    'user.email=roadmap-fixture@example.invalid',
    '-c',
    'core.hooksPath=.git/no-hooks',
    'commit',
    '--quiet',
    '--no-gpg-sign',
    '-m',
    'Record fixture baseline'
  );
  return git('rev-parse', 'HEAD');
}

function assertExit(result, expected) {
  assert.equal(result.status, expected, result.error?.message || result.stderr);
}

test('deterministic registry derives reverse dependencies, progress and graph from scheduled records', (t) => {
  const { root, setIncrements } = fixture(t);
  const first = record('MSI-02', {
    status: 'completed',
    title: 'Historical A \\| B',
    pr: 'https://github.com/tanlocit9/omni/pull/50',
    sha: '25eddf4',
  });
  const second = record('MSI-10', { status: 'ready', depends: '[MSI-02]' });
  const third = record('MSI-51', { depends: '[MSI-02, MSI-10]' });
  const proposals = `${checkpointHeader}\n| MSI-44 | Correction replay | Hypothesis |\n`;
  const example =
    '```md\n' + incrementHeader + '\n' + record('MSI-99') + '\n```\n';
  setIncrements(
    [incrementHeader, third, second, first, '', proposals, example].join('\n')
  );
  const generated = renderRegistry(root);
  assert.match(generated, /Registered increments: 3\./);
  assert.match(generated, /\| `completed` \| 1 \|/);
  assert.match(
    generated,
    /\| MSI-02 \| Historical A \\\| B \| completed \| high \| \[\] \| \[MSI-10, MSI-51\]/
  );
  assert.ok(generated.indexOf('| MSI-02 |') < generated.indexOf('| MSI-10 |'));
  assert.ok(generated.indexOf('| MSI-10 |') < generated.indexOf('| MSI-51 |'));
  assert.match(generated, /increment_MSI_10 --> increment_MSI_51/);
  assert.match(generated, /\[MSI\]\(MSI-market-structure\/increments.md\)/);
  assert.doesNotMatch(generated, /MSI-44|MSI-99/);
  setIncrements(
    [incrementHeader, first, second, third, '', proposals].join('\n') + '\n'
  );
  assert.equal(renderRegistry(root), generated);
});

test('catalog requires a unique valid key and a matching existing plan README', (t) => {
  const { root, write } = fixture(t);
  const active = catalogRow('MSI', 'market-structure');
  write(
    'docs/plans/README.md',
    `${catalogHeader}\n${active}\n${catalogRow('msi', 'market-structure')}\n`
  );
  assert.throws(() => renderRegistry(root), /duplicate plan key msi/);
  write(
    'docs/plans/README.md',
    `${catalogHeader}\n${catalogRow('OW', 'watch')}\n`
  );
  assert.throws(() => renderRegistry(root), /invalid or reserved plan key OW/);
  write(
    'docs/plans/README.md',
    `${catalogHeader}\n${catalogRow('DIV', 'dividends')}\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /missing docs\/plans\/DIV-dividends\/README.md/
  );
  write(
    'docs/plans/README.md',
    `${catalogHeader}\n${active.replace(
      'MSI-market-structure/',
      '../MSI-market-structure/'
    )}\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /needs a matching plan-folder README link/
  );
});

test('rejects an uncataloged owner and an archived plan with a scheduled table', (t) => {
  const { root, write } = fixture(t);
  const archived = 'docs/archive/plans/TEL-telegram';
  write(`${archived}/README.md`, '# Archived\n');
  assert.throws(
    () => renderRegistry(root),
    /owning plan is missing from the catalog/
  );
  write(
    `${archived}/increments.md`,
    `${incrementHeader}\n${record('TEL-01')}\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /owning plan is missing from the catalog/
  );
  write(
    'docs/plans/README.md',
    `${catalogHeader}\n${catalogRow('MSI', 'market-structure')}\n${catalogRow(
      'TEL',
      'telegram',
      'archived'
    )}\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /at most one scheduled table per active plan/
  );
  write(`${archived}/increments.md`, '# Historical checkpoints\n');
  assert.match(renderRegistry(root), /Registered increments: 0\./);
});

test('reserves unscheduled checkpoint IDs and enforces the owning namespace', (t) => {
  const { root, setIncrements } = fixture(t);
  setIncrements(`${incrementHeader}\n${record('DIV-01')}\n`);
  assert.throws(() => renderRegistry(root), /DIV-01 belongs to DIV, not MSI/);
  setIncrements(
    `${incrementHeader}\n${record(
      'MSI-44'
    )}\n\n${checkpointHeader}\n| MSI-044 | Example | Evidence |\n`
  );
  assert.throws(() => renderRegistry(root), /invalid increment ID MSI-044/);
  setIncrements(`${checkpointHeader}\n| MSI-00 | Example | Evidence |\n`);
  assert.throws(() => renderRegistry(root), /invalid increment ID MSI-00/);
  setIncrements(
    `${incrementHeader}\n${record('MSI-01')}\n${record('MSI-01')}\n`
  );
  assert.throws(() => renderRegistry(root), /duplicate increment ID MSI-01/);
});

test('accepts only canonical identifiers in scheduled and proposal tables', (t) => {
  const { root, setIncrements } = fixture(t);
  for (const id of ['P1-I0', 'MSI-1', 'MSI-00', 'MSI-001', 'MSI-0100']) {
    setIncrements(`${incrementHeader}\n${record(id)}\n`);
    assert.throws(() => renderRegistry(root), /invalid increment ID/);
    setIncrements(`${checkpointHeader}\n| ${id} | Example | Evidence |\n`);
    assert.throws(() => renderRegistry(root), /invalid increment ID/);
  }
  setIncrements(
    [incrementHeader, record('MSI-100'), record('MSI-99')].join('\n')
  );
  const generated = renderRegistry(root);
  assert.ok(generated.indexOf('| MSI-99 |') < generated.indexOf('| MSI-100 |'));
});

test('rejects unknown and proposal-only dependencies, cycles and improperly ready records', (t) => {
  const { root, setIncrements } = fixture(t);
  setIncrements(
    `${incrementHeader}\n${record('MSI-51', {
      depends: '[MSI-44]',
    })}\n\n${checkpointHeader}\n| MSI-44 | Example | Evidence |\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /unknown or unscheduled increment MSI-44/
  );
  setIncrements(
    [
      incrementHeader,
      record('MSI-01', { depends: '[MSI-51]' }),
      record('MSI-51', { depends: '[MSI-01]' }),
    ].join('\n')
  );
  assert.throws(
    () => renderRegistry(root),
    /Dependency cycle: MSI-01 → MSI-51 → MSI-01/
  );
  setIncrements(
    [
      incrementHeader,
      record('MSI-01'),
      record('MSI-51', { depends: '[MSI-01]', status: 'ready' }),
    ].join('\n')
  );
  assert.throws(() => renderRegistry(root), /must have completed dependencies/);
  setIncrements(
    `${incrementHeader}\n${record('MSI-51', {
      status: 'ready',
      mode: 'approval_required',
    })}\n`
  );
  assert.throws(() => renderRegistry(root), /no execution or owner gate/);
});

test('preserves evidence without scheduling work in paused plans', (t) => {
  const { root, write, setIncrements } = fixture(t);
  for (const lifecycle of ['deferred', 'on hold']) {
    write(
      'docs/plans/README.md',
      [catalogHeader, catalogRow('MSI', 'market-structure', lifecycle)].join(
        '\n'
      )
    );
    const gate = { mode: 'approval_required', decision: 'true' };
    for (const options of [
      { status: 'verification_pending' },
      { ...gate, status: 'in_progress' },
      { ...gate, decision: 'false' },
    ]) {
      setIncrements([incrementHeader, record('MSI-51', options)].join('\n'));
      assert.throws(() => renderRegistry(root), /paused plan MSI/);
    }
    setIncrements(
      [
        incrementHeader,
        record('MSI-50', { status: 'superseded' }),
        record('MSI-51', { ...gate, status: 'verification_pending' }),
      ].join('\n')
    );
    assert.match(renderRegistry(root), /Registered increments: 2\./);
  }
});

test('rejects incomplete row delimiters instead of truncating a table', (t) => {
  const { root, setIncrements } = fixture(t);
  const row = record('MSI-52');
  for (const broken of [row.slice(1), row.slice(0, -1)]) {
    setIncrements([incrementHeader, record('MSI-51'), broken].join('\n'));
    assert.throws(
      () => renderRegistry(root),
      /increments\.md:4: invalid table row/
    );
  }
});

test('requires completed dependencies even for manually delivered work', (t) => {
  const { root, setIncrements } = fixture(t);
  const dependent = record('MSI-52', {
    status: 'completed',
    depends: '[MSI-51]',
    mode: 'manual',
  });
  for (const status of ['in_progress', 'blocked', 'superseded', 'completed']) {
    setIncrements(
      [incrementHeader, record('MSI-51', { status }), dependent].join('\n')
    );
    if (status === 'completed') {
      assert.match(renderRegistry(root), /Registered increments: 2\./);
    } else {
      assert.throws(
        () => renderRegistry(root),
        /MSI-52 must have completed dependencies/
      );
    }
  }
});

test('rejects malformed metadata and mistyped or duplicate table schemas', (t) => {
  const { root, setIncrements } = fixture(t);
  const cases = [
    [{ status: 'done' }, /invalid status done/],
    [{ priority: 'soon' }, /invalid priority soon/],
    [{ mode: 'automatic' }, /invalid execution mode automatic/],
    [{ decision: 'yes' }, /requires_owner_decision must be true or false/],
    [{ depends: 'MSI-01' }, /depends_on must be a bracketed list/],
    [
      { depends: '[MSI-01, MSI-01]' },
      /depends_on contains an empty or duplicate entry/,
    ],
    [{ modules: '[]' }, /owned_modules cannot be empty/],
    [{ pr: 'http://example.com' }, /pr must be a GitHub pull request URL/],
    [{ sha: 'abc' }, /last_verified_commit must be a Git SHA/],
    [{ title: '' }, /expected 10 nonempty columns/],
  ];
  for (const [options, error] of cases) {
    setIncrements(`${incrementHeader}\n${record('MSI-51', options)}\n`);
    assert.throws(() => renderRegistry(root), error);
  }
  setIncrements(
    `${incrementHeader.replace('| status |', '| state |')}\n${record(
      'MSI-51'
    )}\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /invalid scheduled increment columns/
  );
  setIncrements(
    `${incrementHeader.replace('| --- |', '| - |')}\n${record('MSI-51')}\n`
  );
  assert.throws(() => renderRegistry(root), /invalid table separator/);
  setIncrements(
    `${incrementHeader}\n${record('MSI-51')}\n\n${incrementHeader}\n${record(
      'MSI-52'
    )}\n`
  );
  assert.throws(
    () => renderRegistry(root),
    /at most one scheduled table per active plan/
  );
});

test('check is read-only and generation validates the input before replacing output', (t) => {
  const { root, setIncrements, output } = fixture(t);
  assert.throws(() => run(root, true), /missing or stale/);
  run(root, false);
  const previous = fs.readFileSync(output, 'utf8');
  setIncrements(`${incrementHeader}\n${record('MSI-51')}\n`);
  assert.throws(() => run(root, true), /missing or stale/);
  assert.equal(fs.readFileSync(output, 'utf8'), previous);
  run(root, false);
  run(root, true);
  const current = fs.readFileSync(output, 'utf8');
  assert.notEqual(previous, current);
  setIncrements(
    `${incrementHeader}\n${record('MSI-51', { status: 'done' })}\n`
  );
  assert.throws(() => run(root, false), /invalid status/);
  assert.equal(fs.readFileSync(output, 'utf8'), current);
});

test('CLI writes and checks fixtures with exiting failures for stale output and invalid arguments', (t) => {
  const repo = fixture(t);
  const { setIncrements } = repo;
  const command = roadmapCommand(repo);
  assert.match(command('--invalid').stderr, /Usage:/);
  assert.equal(command().status, 0);
  assert.equal(command('--check').status, 0);
  setIncrements(`${incrementHeader}\n${record('MSI-51')}\n`);
  const stale = command('--check');
  assert.equal(stale.status, 1);
  assert.match(stale.stderr, /stale/);
});

test('checks committed IDs after regeneration and allows additions or supersession', (t) => {
  const repo = fixture(t);
  const command = roadmapCommand(repo);
  repo.setIncrements(`${incrementHeader}\n${record('MSI-51')}\n`);
  assertExit(command(), 0);
  const base = commitBaseline(repo.root);

  repo.setIncrements(
    [
      incrementHeader,
      record('MSI-51', { status: 'superseded' }),
      record('MSI-52'),
    ].join('\n')
  );
  const stale = command('--check', '--retain-from', base);
  assertExit(stale, 1);
  assert.match(stale.stderr, /stale/i);
  assertExit(command(), 0);
  assert.doesNotThrow(() => run(repo.root, true, base));

  repo.setIncrements(`${incrementHeader}\n${record('MSI-52')}\n`);
  assertExit(command(), 0);
  assertExit(command('--check'), 0);
  const deletion = command('--check', '--retain-from', base);
  assertExit(deletion, 1);
  assert.match(deletion.stderr, /MSI-51/);
});

test('cutover reads the pre-migration Git blob and rejects deletion even if the archive changes', (t) => {
  const repo = fixture(t);
  const command = roadmapCommand(repo);
  const legacyPath = 'docs/plans/roadmap/implementation-increments.md';
  const archive = 'docs/archive/reviews/legacy-increment-registry.md';
  const emptyBase = commitBaseline(repo.root);
  const plans = ['CORE', 'QUERY', 'TICK', 'DAG'];
  repo.write(
    'docs/plans/README.md',
    [
      catalogHeader,
      catalogRow('MSI', 'market-structure'),
      ...plans.map((key) => catalogRow(key, 'example')),
    ].join('\n')
  );
  for (const key of plans) {
    repo.write(`docs/plans/${key}-example/README.md`, '# Example\n');
  }
  const assign = (key, ...ids) =>
    repo.write(
      `docs/plans/${key}-example/increments.md`,
      [incrementHeader, ...ids.map((id) => record(id))].join('\n')
    );
  assign('CORE', 'CORE-03', 'CORE-02', 'CORE-01');
  assign('QUERY', 'QUERY-05');
  assign('TICK', 'TICK-01');
  assign('DAG', 'DAG-12');
  repo.setIncrements(`${incrementHeader}\n${record('MSI-52')}\n`);
  assertExit(command(), 0);
  const generated = fs.readFileSync(repo.output, 'utf8');
  assert.deepEqual(
    [...generated.matchAll(/^\| ([A-Z]+-\d+) \|/gm)].map((match) => match[1]),
    ['CORE-01', 'CORE-02', 'CORE-03', 'QUERY-05', 'TICK-01', 'DAG-12', 'MSI-52']
  );
  repo.write(archive, '# Historical registry in the proposed change\n');
  assert.throws(
    () => run(repo.root, true, emptyBase),
    /Cannot read registry baseline.*implementation-increments\.md/
  );

  repo.write(legacyPath, '# Historical registry\n\nThe table is missing.\n');
  fs.unlinkSync(repo.output);
  const malformedBase = commitBaseline(repo.root);
  assertExit(command(), 0);
  assert.throws(
    () => run(repo.root, true, malformedBase),
    /expected one nonempty registry table/
  );

  const header = [
    '| id | title | status | priority | depends_on | blocks | owned_modules | execution_mode | requires_owner_decision | pr | last_verified_commit |',
    '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |',
  ];
  const archivedId =
    '| P1-I0 | Fixture | completed | high | [] | [] | [docs] | autonomous | false | null | null |';
  const retainedId =
    '| MSI-52 | Example | pending | high | [] | [] | [docs] | autonomous | false | null | null |';
  const archiveRows = [
    'P0-I1',
    'P0-I2',
    'P1-I0',
    'P7-I1',
    'P10-I0',
    'P14-I12',
  ].map((id) => archivedId.replace('P1-I0', id));
  repo.write(legacyPath, [...header, ...archiveRows, retainedId].join('\n'));
  // The pre-cutover commit contains no generated registry.
  fs.unlinkSync(repo.output);
  const base = commitBaseline(repo.root);
  fs.unlinkSync(path.join(repo.root, legacyPath));
  assertExit(command(), 0);
  assertExit(command('--check', '--retain-from', base), 0);

  // The generated registry also existed on branches before the ID cutover.
  repo.write(
    'docs/plans/registry.md',
    [...header, archivedId, retainedId].join('\n')
  );
  const generatedBase = commitBaseline(repo.root);
  assertExit(command(), 0);
  assertExit(command('--check', '--retain-from', generatedBase), 0);
  for (const [other, reason] of [
    ['CORE-03', /duplicate registry ID CORE-03/],
    ['P1-I5', /invalid increment ID P1-I5/],
  ]) {
    repo.write(
      'docs/plans/registry.md',
      [...header, archivedId, archivedId.replace('P1-I0', other)].join('\n')
    );
    const invalid = commitBaseline(repo.root);
    assertExit(command(), 0);
    assert.throws(() => run(repo.root, true, invalid), reason);
  }
  assign('CORE', 'CORE-01', 'CORE-02');
  repo.write(archive, [...header, retainedId].join('\n'));
  assertExit(command(), 0);
  assertExit(command('--check'), 0);
  const deletion = command('--check', '--retain-from', base);
  assertExit(deletion, 1);
  assert.match(deletion.stderr, /Dropped registered increments: CORE-03/);
});

test('retention check rejects a ref, the zero object ID and an unknown commit', (t) => {
  const repo = fixture(t);
  const command = roadmapCommand(repo);
  repo.setIncrements(`${incrementHeader}\n${record('MSI-51')}\n`);
  assertExit(command(), 0);
  const base = commitBaseline(repo.root);
  assertExit(command('--check', '--retain-from', base), 0);
  for (const invalid of ['HEAD', '0'.repeat(40)]) {
    assert.throws(
      () => run(repo.root, true, invalid),
      /requires a full nonzero Git commit SHA/
    );
  }
  assert.throws(
    () => run(repo.root, true, 'f'.repeat(40)),
    /Cannot read registry baseline/
  );
});
