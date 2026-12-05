import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { parseInput, runReviews } from './review.mjs';

const task = {
  backend: { model: 'provider/backend', prompt: 'backend fixture' },
  ui: { model: 'provider/ui', prompt: 'ui fixture' },
};
const jobs = parseInput(JSON.stringify(task));
const entrypoint = fileURLToPath(new URL('./review.mjs', import.meta.url));

test('validates only two bounded jobs and supports a Windows UTF-8 BOM', () => {
  assert.deepEqual(parseInput('\uFEFF' + JSON.stringify(task)), jobs);
  for (const candidate of [
    '{}',
    '{',
    JSON.stringify({ ...task, other: task.backend }),
    JSON.stringify({ ...task, backend: { ...task.backend, command: 'never' } }),
    JSON.stringify({ ...task, ui: { ...task.ui, model: 'invalid model' } }),
    JSON.stringify({ ...task, ui: { ...task.ui, prompt: 'é'.repeat(13_000) } }),
  ]) {
    assert.throws(() => parseInput(candidate));
  }
});

test('dry-run entrypoint never prints prompts or requires a key', () => {
  const result = spawnSync(process.execPath, [entrypoint], {
    encoding: 'utf8',
    input: JSON.stringify(task),
    env: { ...process.env, OMNI_9ROUTER_API_KEY: '' },
  });
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout.includes('fixture'), false);
  assert.deepEqual(
    JSON.parse(result.stdout).jobs.map((x) => x.model),
    [task.backend.model, task.ui.model]
  );
});

test('send without a key and unknown arguments fail closed', () => {
  for (const option of ['--send', '--endpoint']) {
    const result = spawnSync(process.execPath, [entrypoint, option], {
      encoding: 'utf8',
      input: JSON.stringify(task),
      env: { ...process.env, OMNI_9ROUTER_API_KEY: '' },
    });
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
  }
});

test('starts both requests before either finishes and returns partial results', async () => {
  const deferred = [];
  const calls = [];
  const pending = runReviews(jobs, 'fixture-not-a-key', (url, request) => {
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
    const [result] = await runReviews(jobs.slice(0, 1), 'fixture', fixture);
    assert.equal(result.status, 'failed');
    assert.equal(result.error, expected);
  }
});
