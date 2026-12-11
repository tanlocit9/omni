import { createReadStream } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { parseEnv } from 'node:util';

const defaultEndpoint = 'http://127.0.0.1:20128/v1/chat/completions';
const defaultModel = 'Codex';
const legacyRoles = ['backend', 'ui'];
const legacySystemPrompt =
  'Review the supplied Omni excerpts only. Return concise findings with evidence and uncertainties. Never claim to have read other files, run tools, or verified tests.';
const maxJobs = 8;
const maxInputBytes = 64 * 1024;
const maxPromptBytes = 24 * 1024;
const maxResponseBytes = 128 * 1024;
const timeoutMs = 45_000;
const modelPattern = /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/;

function validPrompt(value) {
  return (
    typeof value === 'string' &&
    value.trim().length > 0 &&
    Buffer.byteLength(value) <= maxPromptBytes
  );
}

function parseJob(role, value, allowedKeys, fallbackModel) {
  const model = value?.model === undefined ? fallbackModel : value.model;
  if (
    typeof role !== 'string' ||
    !/^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(role) ||
    !value ||
    typeof value !== 'object' ||
    Object.keys(value).some((key) => !allowedKeys.includes(key)) ||
    typeof model !== 'string' ||
    !modelPattern.test(model) ||
    !validPrompt(value.prompt) ||
    (Object.hasOwn(value, 'systemPrompt') && !validPrompt(value.systemPrompt))
  ) {
    throw new Error('Invalid job role, model, or prompt.');
  }
  return { role, model, prompt: value.prompt };
}

export function parseInput(text, fallbackModel = defaultModel) {
  let task;
  try {
    task = JSON.parse(text.replace(/^\uFEFF/, ''));
  } catch {
    throw new Error('Expected a UTF-8 JSON task.');
  }
  if (Array.isArray(task)) {
    if (!task.length || task.length > maxJobs) {
      throw new Error(`Expected 1 to ${maxJobs} jobs.`);
    }
    const roles = new Set();
    return task.map((value) => {
      const job = parseJob(
        value?.role,
        value,
        ['role', 'model', 'prompt', 'systemPrompt', 'skill', 'maxTokens'],
        fallbackModel
      );
      if (roles.has(job.role)) throw new Error('Job roles must be unique.');
      roles.add(job.role);
      if (value.skill !== undefined && (typeof value.skill !== 'string' || !/^[a-z][a-z0-9-]{0,63}$/.test(value.skill))) throw new Error('Invalid skill label.');
      if (value.maxTokens !== undefined && (!Number.isSafeInteger(value.maxTokens) || value.maxTokens < 1 || value.maxTokens > 8192)) throw new Error('Invalid maxTokens.');
      return { ...job, systemPrompt: value.systemPrompt ?? null, ...(value.skill === undefined ? {} : { skill: value.skill }), ...(value.maxTokens === undefined ? {} : { maxTokens: value.maxTokens }) };
    });
  }
  if (
    !task ||
    typeof task !== 'object' ||
    Object.keys(task).sort().join(',') !== 'backend,ui'
  ) {
    throw new Error('Expected a job array or the legacy backend/ui object.');
  }
  return legacyRoles.map((role) =>
    parseJob(role, task[role], ['model', 'prompt'])
  );
}

function parseEndpoint(value) {
  const parsed = URL.canParse(value) ? new URL(value) : null;
  if (
    !parsed ||
    !/^https?:\/\/[^/]/i.test(value) ||
    /[\s\\@?#]/.test(value) ||
    !parsed.pathname.endsWith('/chat/completions')
  ) {
    throw new Error('Expected a full HTTP(S) chat/completions URL.');
  }
  return parsed.href;
}

async function readBounded(stream, maxBytes) {
  const chunks = [];
  let size = 0;
  for await (const chunk of stream) {
    const bytes = Buffer.from(chunk);
    size += bytes.length;
    if (size > maxBytes)
      throw new Error('Input or response exceeds byte limit.');
    chunks.push(bytes);
  }
  return Buffer.concat(chunks).toString('utf8');
}

export async function runJobs(
  jobs,
  apiKey,
  fetchRequest = fetch,
  endpoint = defaultEndpoint
) {
  const url = parseEndpoint(endpoint);
  return Promise.all(
    jobs.map(async ({ role, model, prompt, systemPrompt = legacySystemPrompt, skill, maxTokens = 1200 }) => {
      const start = Date.now();
      const outcome = (fields) => ({
        role,
        requestedModel: model,
        ...(skill === undefined ? {} : { skill }),
        durationMs: Date.now() - start,
        ...fields,
      });
      try {
        const messages = [{ role: 'user', content: prompt }];
        if (systemPrompt) {
          messages.unshift({ role: 'system', content: systemPrompt });
        }
        const response = await fetchRequest(url, {
          method: 'POST',
          redirect: 'error',
          signal: AbortSignal.timeout(timeoutMs),
          headers: {
            Authorization: `Bearer ${apiKey}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            model,
            stream: false,
            max_tokens: maxTokens,
            messages,
          }),
        });
        if (!response.ok) {
          await response.body?.cancel();
          return outcome({
            status: 'failed',
            error: `http_${response.status}`,
          });
        }
        const data = JSON.parse(
          await readBounded(response.body, maxResponseBytes)
        );
        const choice = data.choices?.[0];
        const content = choice?.message?.content;
        if (
          choice?.finish_reason !== 'stop' ||
          typeof content !== 'string' ||
          !content.trim()
        ) {
          return outcome({ status: 'failed', error: 'incomplete_reply' });
        }
        const reportedModel =
          typeof data.model === 'string' ? data.model : null;
        const totalTokens = Number.isSafeInteger(data.usage?.total_tokens)
          ? data.usage.total_tokens
          : null;
        return outcome({ status: 'ok', reportedModel, totalTokens, content });
      } catch (error) {
        return outcome({
          status: 'failed',
          error:
            error?.name === 'TimeoutError'
              ? 'timeout'
              : 'request_or_response_error',
        });
      }
    })
  );
}

async function main(args) {
  let send = false;
  let path;
  for (let index = 0; index < args.length; index++) {
    if (args[index] === '--send' && !send) {
      send = true;
    } else if (
      args[index] === '--input' &&
      !path &&
      args[index + 1] &&
      !args[index + 1].startsWith('--')
    ) {
      path = args[++index];
    } else if (args[index] === '--endpoint') {
      throw new Error('Set OMNI_MODEL_GATEWAY_URL in the agent-runner .env file.');
    } else {
      throw new Error(
        'Usage: node run.mjs [--input task.json] [--send]'
      );
    }
  }
  const envFile = await readFile(
    new URL('../.env', import.meta.url),
    'utf8'
  ).catch((error) => {
    if (error.code === 'ENOENT') {
      throw new Error('Missing agent-runner .env file. Create it from .env.example and fill in the gateway settings.');
    }
    throw new Error('Unable to read the agent-runner .env file.');
  });
  const localEnv = parseEnv(envFile.replace(/^\uFEFF/, ''));
  const gatewaySetting = (setting) => {
    const name = `OMNI_MODEL_GATEWAY_${setting}`;
    const legacyName = `OMNI_9ROUTER_${setting}`;
    const value = (localEnv[name] ?? localEnv[legacyName])?.trim();
    if (!value) throw new Error(`Set ${name} in the agent-runner .env file.`);
    return value;
  };
  const url = gatewaySetting('URL');
  const model = gatewaySetting('MODEL');
  const key = gatewaySetting('API_KEY');
  if (!modelPattern.test(model)) {
    throw new Error('Set a valid OMNI_MODEL_GATEWAY_MODEL in the agent-runner .env file.');
  }
  if (!/^[\x21-\x7e]+$/.test(key)) {
    throw new Error('Set a valid OMNI_MODEL_GATEWAY_API_KEY in the agent-runner .env file. The key must use printable ASCII without spaces.');
  }
  let endpoint;
  try {
    endpoint = parseEndpoint(url);
  } catch (error) {
    throw new Error(`Invalid OMNI_MODEL_GATEWAY_URL in the agent-runner .env file. ${error.message}`);
  }
  const jobs = parseInput(
    await readBounded(
      path ? createReadStream(path) : process.stdin,
      maxInputBytes
    ),
    model
  );
  const allowedModels = new Set([model, ...(localEnv.OMNI_MODEL_GATEWAY_ALLOWED_MODELS ?? '').split(',').map((v) => v.trim()).filter(Boolean)]);
  if ([...allowedModels].some((v) => !modelPattern.test(v))) throw new Error('Invalid OMNI_MODEL_GATEWAY_ALLOWED_MODELS.');
  if (jobs.some((job) => !allowedModels.has(job.model))) {
    throw new Error('Job models must match OMNI_MODEL_GATEWAY_MODEL or OMNI_MODEL_GATEWAY_ALLOWED_MODELS in the agent-runner .env file.');
  }
  if (!send) {
    console.log(
      JSON.stringify(
        {
          mode: 'dry-run',
          endpoint,
          jobs: jobs.map(
            ({ role, model, prompt, systemPrompt = legacySystemPrompt, skill, maxTokens }) => ({
              role,
              model,
              ...(skill === undefined ? {} : { skill }),
              ...(maxTokens === undefined ? {} : { maxTokens }),
              promptBytes: Buffer.byteLength(prompt),
              systemPromptBytes: systemPrompt ? Buffer.byteLength(systemPrompt) : 0,
            })
          ),
        },
        null,
        2
      )
    );
    return;
  }
  const results = await runJobs(jobs, key, fetch, endpoint);
  console.log(JSON.stringify({ mode: 'send', endpoint, results }, null, 2));
  if (results.some(({ status }) => status !== 'ok')) process.exitCode = 1;
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main(process.argv.slice(2)).catch((error) => {
    // Do not print input contents, provider response bodies or credentials.
    console.error(
      error?.code ? 'Unable to read the task input.' : error.message
    );
    process.exitCode = 2;
  });
}
