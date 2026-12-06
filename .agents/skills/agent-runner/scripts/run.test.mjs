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

const cliEnv = { ...process.env, OMNI_9ROUTER_API_KEY: '' };
delete cliEnv.OMNI_9ROUTER_MODEL;
delete cliEnv.OMNI_9ROUTER_URL;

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

test('dry-run entrypoint never prints prompts or requires a key', () => {
  const result = spawnSync(process.execPath, [entrypoint], {
    encoding: 'utf8',
    input: JSON.stringify(task),
    env: cliEnv,
  });
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout.includes('fixture'), false);
  const preview = JSON.parse(result.stdout);
  assert.equal(preview.endpoint, 'http://127.0.0.1:20128/v1/chat/completions');
  assert.deepEqual(
    preview.jobs.map((x) => x.model),
    [task.backend.model, task.ui.model]
  );
});

test('dry run reports a custom endpoint and prompt sizes without exposing text', () => {
  const endpoint = 'http://localhost:8787/router/v1/chat/completions';
  const input = JSON.stringify([
    {
      role: 'summary',
      model: 'provider/model',
      prompt: 'user fixture',
      systemPrompt: 'system fixture',
    },
  ]);
  const result = spawnSync(
    process.execPath,
    [entrypoint, '--endpoint', endpoint],
    { encoding: 'utf8', input, env: cliEnv }
  );
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout.includes('fixture'), false);
  assert.deepEqual(JSON.parse(result.stdout), {
    mode: 'dry-run',
    endpoint,
    jobs: [
      {
        role: 'summary',
        model: 'provider/model',
        promptBytes: 12,
        systemPromptBytes: 14,
      },
    ],
  });
});

test('invalid endpoints, missing keys and unknown arguments fail closed', () => {
  for (const args of [
    ['--send'],
    ['--endpoint'],
    ['--unknown'],
    ['--endpoint', 'https://example.invalid/v1/chat/completions'],
    ['--endpoint', 'http://localhost.evil.invalid/v1/chat/completions'],
    ['--endpoint', 'http://user:pass@localhost/v1/chat/completions'],
    ['--endpoint', 'http://localhost/v1/chat/completions?token=secret'],
    ['--endpoint', 'http://localhost/v1/chat/completions#fragment'],
    ['--endpoint', 'http://localhost/v1/models'],
  ]) {
    const result = spawnSync(process.execPath, [entrypoint, ...args], {
      encoding: 'utf8',
      input: JSON.stringify(task),
      env: cliEnv,
    });
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
    assert.equal(result.stderr.includes('secret'), false);
  }
});

test('loads the skill .env and supports shell and per-run overrides', () => {
  const endpoint = 'http://localhost:3030/v1/chat/completions';
  const input = JSON.stringify([
    { role: 'default', prompt: 'First' },
    { role: 'explicit', model: 'explicit-model', prompt: 'Second' },
  ]);
  writeFileSync(
    envFile,
    '\uFEFF' +
      [
        'OMNI_9ROUTER_API_KEY="fixture-key"',
        'OMNI_9ROUTER_MODEL=local-model',
        `OMNI_9ROUTER_URL=${endpoint}`,
      ].join('\r\n')
  );

  const env = { ...cliEnv };
  delete env.OMNI_9ROUTER_API_KEY;
  const preview = spawnSync(process.execPath, [entrypoint], {
    encoding: 'utf8',
    input,
    env,
  });
  assert.equal(preview.status, 0, preview.stderr);
  assert.equal(preview.stdout.includes('fixture-key'), false);
  const plan = JSON.parse(preview.stdout);
  assert.equal(plan.endpoint, endpoint);
  assert.deepEqual(plan.jobs.map(({ model }) => model), [
    'local-model',
    'explicit-model',
  ]);

  const override = 'http://localhost:3031/v1/chat/completions';
  const fakeFetch = `globalThis.fetch = async (url, request) => {
    if (url !== ${JSON.stringify(override)} ||
        request.headers.Authorization !== 'Bearer fixture-key') {
      throw new Error('Unexpected request');
    }
    return Response.json({
      choices: [{ finish_reason: 'stop', message: { content: 'Done' } }],
    });
  };`;
  const sent = spawnSync(
    process.execPath,
    [
      '--import',
      `data:text/javascript,${encodeURIComponent(fakeFetch)}`,
      entrypoint,
      '--endpoint',
      override,
      '--send',
    ],
    {
      encoding: 'utf8',
      input,
      env: {
        ...env,
        OMNI_9ROUTER_MODEL: 'shell-model',
        OMNI_9ROUTER_URL: 'http://localhost:3032/v1/chat/completions',
      },
    }
  );
  assert.equal(sent.status, 0, sent.stderr || sent.stdout);
  assert.equal(sent.stdout.includes('fixture-key'), false);
  assert.deepEqual(
    JSON.parse(sent.stdout).results.map(({ requestedModel }) => requestedModel),
    ['shell-model', 'explicit-model']
  );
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
