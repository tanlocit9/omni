import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import {
  copyFileSync,
  mkdirSync,
  mkdtempSync,
  rmSync,
  rmdirSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';
import { parseInput, runJobs } from './run.mjs';

const task = {
  backend: { model: 'provider/backend', prompt: 'backend fixture' },
  ui: { model: 'provider/ui', prompt: 'ui fixture' },
};
const jobs = parseInput(JSON.stringify(task));
const fixtureDirectory = mkdtempSync(join(tmpdir(), 'omni-agent-runner-'));
const scriptsDirectory = join(fixtureDirectory, 'scripts');
const entrypoint = join(scriptsDirectory, 'run.mjs');
const envFile = join(fixtureDirectory, '.env');
mkdirSync(scriptsDirectory);
copyFileSync(new URL('./run.mjs', import.meta.url), entrypoint);
after(() => {
  rmSync(envFile, { force: true });
  rmSync(entrypoint);
  rmdirSync(scriptsDirectory);
  rmdirSync(fixtureDirectory);
});

const cliEnv = { ...process.env };
for (const setting of ['API_KEY', 'MODEL', 'URL']) {
  delete cliEnv[`OMNI_MODEL_GATEWAY_${setting}`];
  delete cliEnv[`OMNI_9ROUTER_${setting}`];
}

test('preserves the legacy job format and accepts a Windows UTF-8 BOM', () => {
  assert.deepEqual(parseInput('\uFEFF' + JSON.stringify(task)), jobs);
  for (const candidate of [
    '{}',
    '{',
    JSON.stringify({ ...task, other: task.backend }),
    JSON.stringify({ ...task, backend: { ...task.backend, command: 'never' } }),
    JSON.stringify({ ...task, backend: { prompt: task.backend.prompt } }),
    JSON.stringify({ ...task, ui: { ...task.ui, model: 'invalid model' } }),
    JSON.stringify({ ...task, ui: { ...task.ui, prompt: 'é'.repeat(13_000) } }),
  ]) {
    assert.throws(() => parseInput(candidate));
  }
});

test('accepts independent roles and prompts and rejects invalid job lists', () => {
  const job = { role: 'summary', model: 'provider/model', prompt: 'Summarize.' };
  assert.deepEqual(parseInput(JSON.stringify([job])), [
    { ...job, systemPrompt: null },
  ]);
  const independentJobs = Array.from({ length: 8 }, (_, index) => ({
    ...job,
    role: `summary-${index}`,
    systemPrompt: `Focus on section ${index}.`,
  }));
  assert.deepEqual(parseInput(JSON.stringify(independentJobs)), independentJobs);
  for (const candidate of [
    [],
    [...independentJobs, job],
    [job, job],
    [{ ...job, role: 'invalid role' }],
    [{ ...job, model: null }],
    [{ ...job, systemPrompt: '   ' }],
    [{ ...job, systemPrompt: 'x'.repeat(24 * 1024 + 1) }],
    [{ ...job, endpoint: 'http://localhost' }],
  ]) {
    assert.throws(() => parseInput(JSON.stringify(candidate)));
  }
});

const fixtureEndpoint = 'https://gateway.example.invalid/router/v1/chat/completions';
const fixtureSettings = {
  OMNI_MODEL_GATEWAY_URL: fixtureEndpoint,
  OMNI_MODEL_GATEWAY_MODEL: 'local-model',
  OMNI_MODEL_GATEWAY_API_KEY: 'fixture-key',
};
const cliInput = JSON.stringify([
  { role: 'summary', prompt: 'user fixture', systemPrompt: 'system fixture' },
]);
const conflictingEnv = {
  ...cliEnv,
  OMNI_MODEL_GATEWAY_URL: 'http://localhost:3032/v1/chat/completions',
  OMNI_MODEL_GATEWAY_MODEL: 'shell-model',
  OMNI_MODEL_GATEWAY_API_KEY: 'shell-fixture-key',
  OMNI_9ROUTER_API_KEY: 'old-shell-fixture-key',
};

function writeSettings(settings) {
  writeFileSync(
    envFile,
    '\uFEFF' +
      Object.entries(settings)
        .map(([key, value]) => key + '="' + value + '"')
        .join('\r\n')
  );
}

function runCli(args = [], { input = cliInput, mockFetch } = {}) {
  const preloads = mockFetch
    ? ['--import', 'data:text/javascript,' + encodeURIComponent(mockFetch)]
    : [];
  return spawnSync(process.execPath, [...preloads, entrypoint, ...args], {
    encoding: 'utf8',
    input,
    env: conflictingEnv,
  });
}

test('requires the skill .env even when all settings exist in the shell', () => {
  rmSync(envFile, { force: true });
  for (const args of [[], ['--send']]) {
    const result = runCli(args);
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
    assert.match(result.stderr, /Missing agent-runner \.env file/);
  }
});

test('rejects missing, blank and invalid .env settings without exposing their values', () => {
  for (const [setting, value] of [
    ['OMNI_MODEL_GATEWAY_URL', undefined],
    ['OMNI_MODEL_GATEWAY_MODEL', undefined],
    ['OMNI_MODEL_GATEWAY_API_KEY', undefined],
    ['OMNI_MODEL_GATEWAY_API_KEY', ''],
    ['OMNI_MODEL_GATEWAY_API_KEY', 'secret-\u00e9'],
    ['OMNI_MODEL_GATEWAY_MODEL', 'invalid model'],
    ...[
      'gateway.example.invalid/v1/chat/completions',
      'ftp://gateway.example.invalid/v1/chat/completions',
      'http://user:pass@localhost/v1/chat/completions',
      'http://localhost/v1/chat/completions?token=secret',
      'http://localhost/v1/chat/completions#fragment',
      'http://localhost/v1/models',
    ].map((endpoint) => ['OMNI_MODEL_GATEWAY_URL', endpoint]),
  ]) {
    const settings = { ...fixtureSettings };
    if (value === undefined) delete settings[setting];
    else settings[setting] = value;
    writeSettings(settings);
    const result = runCli();
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
    assert.ok(result.stderr.includes(setting));
    assert.ok(!result.stderr.includes('secret'));
  }
});

test('dry-run takes gateway settings from the skill .env and hides the key and prompts', () => {
  writeSettings(fixtureSettings);
  const result = runCli();
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout.includes('fixture'), false);
  assert.deepEqual(JSON.parse(result.stdout), {
    mode: 'dry-run',
    endpoint: fixtureEndpoint,
    jobs: [
      {
        role: 'summary',
        model: 'local-model',
        promptBytes: 12,
        systemPromptBytes: 14,
      },
    ],
  });
});

test('rejects CLI endpoint and task model overrides', () => {
  writeSettings(fixtureSettings);
  const otherModel = JSON.stringify([
    { role: 'summary', prompt: 'Summarize.', model: 'other-model' },
  ]);
  for (const [args, input, error] of [
    [['--endpoint', fixtureEndpoint], cliInput, /OMNI_MODEL_GATEWAY_URL/],
    [['--unknown'], cliInput, /Usage/],
    [[], otherModel, /Job models must match/],
    [[], JSON.stringify(task), /Job models must match/],
  ]) {
    const result = runCli(args, { input });
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
    assert.match(result.stderr, error);
  }
});

test('send uses the remote endpoint, model and credential from the skill .env', () => {
  writeSettings(fixtureSettings);
  const mockFetch = [
    'globalThis.fetch = async (url, request) => {',
    '  if (url !== ' + JSON.stringify(fixtureEndpoint) + ' ||',
    "      request.headers.Authorization !== 'Bearer fixture-key' ||",
    "      JSON.parse(request.body).model !== 'local-model') {",
    "    throw new Error('Unexpected request');",
    '  }',
    "  return Response.json({choices: [{finish_reason: 'stop', message: {content: 'Done'}}]});",
    '};',
  ].join('\n');
  const result = runCli(['--send'], { mockFetch });
  assert.equal(result.status, 0, result.stderr || result.stdout);
  assert.equal(result.stdout.includes('fixture-key'), false);
  assert.equal(JSON.parse(result.stdout).results[0].requestedModel, 'local-model');
});

test('preserves previous variable names within the skill .env', () => {
  writeSettings({
    OMNI_9ROUTER_URL: fixtureEndpoint,
    OMNI_9ROUTER_MODEL: 'existing-model',
    OMNI_9ROUTER_API_KEY: 'fixture-key',
  });
  const preview = runCli();
  assert.equal(preview.status, 0, preview.stderr);
  const plan = JSON.parse(preview.stdout);
  assert.equal(plan.endpoint, fixtureEndpoint);
  assert.equal(plan.jobs[0].model, 'existing-model');
});

test('sends each job with the explicit route or Codex by default', async () => {
  const endpoint = 'https://[::1]:8787/router/chat/completions';
  const input = JSON.stringify([
    { role: 'a', model: 'provider/a', prompt: 'First', systemPrompt: 'Custom' },
    { role: 'b', prompt: 'Second' },
  ]);
  const calls = [];
  const fakeFetch = (url, request) => {
    assert.equal(url, endpoint);
    assert.equal(request.redirect, 'error');
    calls.push(JSON.parse(request.body));
    return Response.json({
      choices: [{ finish_reason: 'stop', message: { content: 'Done' } }],
    });
  };
  const results = await runJobs(
    parseInput(input),
    'fixture',
    fakeFetch,
    endpoint
  );
  assert.deepEqual(results.map(({ role, status }) => [role, status]), [
    ['a', 'ok'],
    ['b', 'ok'],
  ]);
  assert.deepEqual(calls.map(({ model, messages }) => [model, messages]), [
    [
      'provider/a',
      [
        { role: 'system', content: 'Custom' },
        { role: 'user', content: 'First' },
      ],
    ],
    ['Codex', [{ role: 'user', content: 'Second' }]],
  ]);
});

test('starts both requests before either finishes and returns partial results', async () => {
  const deferred = [];
  const calls = [];
  const pending = runJobs(jobs, 'fixture-not-a-key', (url, request) => {
    calls.push({ url, request });
    return new Promise((resolve) => deferred.push(resolve));
  });
  assert.equal(calls.length, 2);
  for (const [index, { url, request }] of calls.entries()) {
    const job = jobs[index];
    const body = JSON.parse(request.body);
    assert.equal(url, 'http://127.0.0.1:20128/v1/chat/completions');
    assert.equal(request.redirect, 'error');
    assert.equal(body.model, job.model);
    assert.equal(body.messages[1].content, job.prompt);
    assert.equal(Object.hasOwn(body, 'tools'), false);
  }
  deferred[1](new Response('do not leak this body', { status: 429 }));
  deferred[0](
    Response.json({
      choices: [
        { finish_reason: 'stop', message: { content: 'check contract' } },
      ],
      model: 'actual-model',
      usage: { total_tokens: 43 },
    })
  );
  const [backend, ui] = await pending;
  assert.equal(backend.status, 'ok');
  assert.equal(backend.reportedModel, 'actual-model');
  assert.equal(backend.totalTokens, 43);
  assert.equal(ui.error, 'http_429');
  assert.equal(JSON.stringify(ui).includes('do not leak'), false);
  assert.equal(calls.length, 2);
});

test('truncated, invalid, oversized and timed-out replies are not successes', async () => {
  for (const [fixture, expected] of [
    [
      () =>
        Response.json({
          choices: [
            { finish_reason: 'length', message: { content: 'partial' } },
          ],
        }),
      'incomplete_reply',
    ],
    [() => new Response('invalid JSON'), 'request_or_response_error'],
    [() => new Response('x'.repeat(132_000)), 'request_or_response_error'],
    [
      () => {
        throw new DOMException('fixture', 'TimeoutError');
      },
      'timeout',
    ],
  ]) {
    const [result] = await runJobs(jobs.slice(0, 1), 'fixture', fixture);
    assert.equal(result.status, 'failed');
    assert.equal(result.error, expected);
  }
});

 test('supports allowlisted mixed routes and bounded skill output', () => {
  writeSettings({...fixtureSettings, OMNI_MODEL_GATEWAY_ALLOWED_MODELS: 'provider/ui,provider/reasoning'});
  const input = JSON.stringify([{role:'mockup',skill:'ui-mockup-designer',model:'provider/ui',prompt:'HTML fixture',maxTokens:4096},{role:'review',model:'provider/reasoning',prompt:'Review'}]);
  const preview = runCli([], {input});
  assert.equal(preview.status,0,preview.stderr);
  assert.equal(JSON.parse(preview.stdout).jobs[0].maxTokens,4096);
  assert.equal(JSON.parse(preview.stdout).jobs[0].skill,'ui-mockup-designer');
  assert.throws(()=>parseInput(JSON.stringify([{role:'x',prompt:'x',maxTokens:8193}])));
  assert.throws(()=>parseInput(JSON.stringify([{role:'x',prompt:'x',skill:'../x'}])));
  const mockFetch = "globalThis.fetch = async (_, request) => { const b=JSON.parse(request.body); if(b.model==='provider/ui' && b.max_tokens!==4096) throw Error('budget'); return Response.json({choices:[{finish_reason:'stop',message:{content:'Done'}}]}); };";
  const sent=runCli(['--send'],{input,mockFetch});
  assert.equal(sent.status,0,sent.stderr||sent.stdout);
  assert.equal(JSON.parse(sent.stdout).results[0].skill,'ui-mockup-designer');
});
