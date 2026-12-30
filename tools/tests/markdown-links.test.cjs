const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { auditLinks, sourceFiles } = require('../markdown-links.cjs');

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'omni-markdown-links-'));
  t.after(() => fs.rmSync(root, { recursive: true }));
  return {
    root,
    put(file, text) {
      const absolute = path.join(root, file);
      fs.mkdirSync(path.dirname(absolute), { recursive: true });
      fs.writeFileSync(absolute, text);
    },
  };
}

test('resolves Markdown syntax and anchors, including duplicates and escaped URLs', (t) => {
  const { root, put } = fixture(t);
  put(
    'docs/Guide Name.md',
    [
      '# A *causal* `run` — [Tiếng Việt](../README.md)',
      '## Example',
      '## Example-1',
      '## Example',
      '<a id="explicit"></a>',
      "<a NAME='named'></a>",
      '- [self](#example)',
    ].join('\n')
  );
  put(
    'README.md',
    [
      '# Home',
      '[Reference][guide]',
      '[guide]: <docs/Guide Name.md#a-causal-run--ti%E1%BA%BFng-vi%E1%BB%87t>',
      '![Figure](./docs/diagram.svg#layer)',
      '[Duplicate](docs/Guide%20Name.md#example-2)',
      '[Explicit](/docs/Guide%20Name.md#explicit)',
      '<a href="docs/Guide%20Name.md#named">Named</a>',
      '[Directory](docs/)',
      '[Lines](docs/Guide%20Name.md#L1-L4)',
      '[Query string](docs/Guide%20Name.md?view=1#example)',
    ].join('\n')
  );
  put('docs/diagram.svg', '<svg/>');
  assert.deepEqual(auditLinks(root, ['README.md', 'docs/Guide Name.md']), []);
});

test('reports missing paths, incorrect casing, escaped roots, bad encoding and missing anchors', (t) => {
  const { root, put } = fixture(t);
  put('docs/Guide.md', '# Present');
  put(
    'README.md',
    [
      '[Missing](docs/missing.md)',
      '[Case mismatch](docs/guide.md)',
      '[Too far](../../outside.md)',
      '[Malformed](docs/%AB.md)',
      '[Anchor](docs/Guide.md#absent)',
      '[Self](#absent)',
    ].join('\n')
  );
  const findings = auditLinks(root, ['README.md']);
  assert.deepEqual(
    findings.map(({ file, line, issue }) => [file, line, issue]),
    [
      ['README.md', 1, 'missing local path'],
      ['README.md', 2, 'missing local path'],
      ['README.md', 3, 'missing local path'],
      ['README.md', 4, 'invalid URL encoding'],
      ['README.md', 5, 'missing Markdown anchor'],
      ['README.md', 6, 'missing Markdown anchor'],
    ]
  );
});

test('ignores examples in code and comments, external URLs and removed source files', (t) => {
  const { root, put } = fixture(t);
  put(
    'README.md',
    [
      '```md',
      '[Sample](gone.md)',
      '## Fake heading',
      '```',
      '',
      '`[Sample](gone.md)`',
      '<!-- <a href="gone.md">Commented sample</a> -->',
      '[Website](https://example.com/provider)',
      '[Protocol relative](//example.com/docs)',
      '[Mail](mailto:help@example.com)',
    ].join('\n')
  );
  assert.deepEqual(auditLinks(root, ['README.md', 'removed.md']), []);
});

test('includes tracked guidance and new docs but excludes a private untracked root prompt', (t) => {
  const { root, put } = fixture(t);
  execFileSync('git', ['init', '--quiet'], { cwd: root });
  put('README.md', '# Home');
  put('apps/component/README.md', '# Service');
  put('.agents/skills/sample/SKILL.md', '# Skill');
  put('docs/temporary-object.md', '# Ignored');
  put('.gitignore', 'docs/temporary-object.md\n');
  execFileSync(
    'git',
    ['add', '--', 'README.md', 'apps', '.agents', '.gitignore'],
    {
      cwd: root,
    }
  );
  put('docs/new-plan.md', '# New Plan');
  put('prompt.md', '[Private](missing.md)');
  assert.deepEqual(sourceFiles(root), [
    '.agents/skills/sample/SKILL.md',
    'README.md',
    'apps/component/README.md',
    'docs/new-plan.md',
  ]);
});
