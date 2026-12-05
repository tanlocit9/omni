import { createReadStream } from 'node:fs';
import { pathToFileURL } from 'node:url';

const endpoint = 'http://127.0.0.1:20128/v1/chat/completions';
const roles = ['backend', 'ui'];
const maxInputBytes = 64 * 1024;
const maxPromptBytes = 24 * 1024;
const maxResponseBytes = 128 * 1024;
const timeoutMs = 45_000;

export function parseInput(text) {
  let task;
  try {
    task = JSON.parse(text.replace(/^\uFEFF/, ''));
  } catch {
    throw new Error('Expected a UTF-8 JSON task.');
  }
  if (
    !task ||
    typeof task !== 'object' ||
    Array.isArray(task) ||
    Object.keys(task).sort().join(',') !== 'backend,ui'
  ) {
    throw new Error('Expected exactly the backend and ui roles.');
  }
  return roles.map((role) => {
    const value = task[role];
    if (
      !value ||
      typeof value !== 'object' ||
      Object.keys(value).sort().join(',') !== 'model,prompt' ||
      typeof value.model !== 'string' ||
      !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/.test(value.model) ||
      typeof value.prompt !== 'string' ||
      !value.prompt.trim() ||
      Buffer.byteLength(value.prompt) > maxPromptBytes
    ) {
      throw new Error(`Invalid model or prompt for ${role}.`);
    }
    return { role, model: value.model, prompt: value.prompt };
  });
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

export async function runReviews(jobs, apiKey, fetchRequest = fetch) {
  return Promise.all(
    jobs.map(async ({ role, model, prompt }) => {
      const start = Date.now();
      const outcome = (fields) => ({
        role,
        requestedModel: model,
        durationMs: Date.now() - start,
        ...fields,
      });
      try {
        const response = await fetchRequest(endpoint, {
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
            max_tokens: 1200,
            messages: [
              {
                role: 'system',
                content:
                  'Review the supplied Omni excerpts only. Return concise findings with evidence and uncertainties. Never claim to have read other files, run tools, or verified tests.',
              },
              { role: 'user', content: prompt },
            ],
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
    } else {
      throw new Error('Usage: node review.mjs [--input task.json] [--send]');
    }
  }
  const jobs = parseInput(
    await readBounded(
      path ? createReadStream(path) : process.stdin,
      maxInputBytes
    )
  );
  if (!send) {
    console.log(
      JSON.stringify(
        {
          mode: 'dry-run',
          jobs: jobs.map(({ role, model, prompt }) => ({
            role,
            model,
            promptBytes: Buffer.byteLength(prompt),
          })),
        },
        null,
        2
      )
    );
    return;
  }
  const key = process.env.OMNI_9ROUTER_API_KEY?.trim();
  if (!key)
    throw new Error('Set OMNI_9ROUTER_API_KEY locally before using --send.');
  const results = await runReviews(jobs, key);
  console.log(JSON.stringify({ mode: 'send', results }, null, 2));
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
