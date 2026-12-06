export function formatResultValue(value: unknown): string {
  if (typeof value === 'object') {
    return JSON.stringify(value, (_, nested: unknown) =>
      typeof nested === 'bigint' ? nested.toString() : nested
    );
  }
  return String(value);
}
