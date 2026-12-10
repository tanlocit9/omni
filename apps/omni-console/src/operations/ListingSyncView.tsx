import { useRef, useState } from 'react';

import { platformRequest } from '../api';

export function ListingSyncView() {
  const [busy, setBusy] = useState(false);
  const [requestId, setRequestId] = useState<string | null>(null);
  const [error, setError] = useState('');
  const pendingKey = useRef<string | null>(null);

  async function sync() {
    if (busy) return;
    setBusy(true);
    setError('');
    setRequestId(null);
    try {
      pendingKey.current ??= crypto.randomUUID();
      const result = await platformRequest<{ requestId: string }>(
        '/api/v1/jobs/listing-sync',
        { method: 'POST', headers: { 'Idempotency-Key': pendingKey.current } }
      );
      pendingKey.current = null;
      setRequestId(result.requestId);
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Could not queue the listing sync.'
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="listing-sync-heading" className="max-w-3xl">
      <h2
        id="listing-sync-heading"
        className="m-0 text-2xl font-semibold tracking-tight"
      >
        Listings
      </h2>
      <p className="mt-2 text-console-muted">
        Fetch listing records and exchange transfers from VSDC.
      </p>
      <button
        type="button"
        disabled={busy}
        onClick={() => void sync()}
        className="rounded-md border-0 bg-console-accent px-4 py-2 font-semibold text-console-canvas disabled:opacity-50"
      >
        {busy ? 'Queuing…' : 'Sync Listings'}
      </button>
      {requestId && (
        <p role="status" className="break-all text-sm">
          Sync queued. Request ID {requestId}
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-red-300">
          {error}
        </p>
      )}
    </section>
  );
}
