import { useCallback, useState } from 'react';
import { BackfillView } from './BackfillView';
import { DiagnosticsView } from './DiagnosticsView';
import { RequestsView } from './RequestsView';
import { WorkProvenance } from './WorkProvenance';
import type { BackfillAccepted } from './types';

export type WorkView = 'work' | 'backfill' | 'requests' | 'diagnostics';

export function WorkOperations({
  view = 'work',
  requestId,
  onRequestChange,
}: {
  view?: WorkView;
  requestId?: string | null;
  onRequestChange?: (requestId: string | null) => void;
} = {}) {
  const [accepted, setAccepted] = useState<BackfillAccepted | null>(null);
  const [refreshToken, setRefreshToken] = useState(0);
  const [localRequestId, setLocalRequestId] = useState<string | null>(null);
  const [inspectedWork, setInspectedWork] = useState<{
    id: string;
    view: WorkView;
    requestId: string | null;
  } | null>(null);
  const selectedRequestId =
    requestId === undefined ? localRequestId : requestId;
  const legacy = view === 'work';
  const resetRequestWork = useCallback(() => setInspectedWork(null), []);
  const selectedWork =
    inspectedWork?.view === view &&
    (legacy || inspectedWork.requestId === selectedRequestId)
      ? inspectedWork.id
      : null;

  function selectRequest(id: string | null) {
    if (id !== selectedRequestId && !legacy) setInspectedWork(null);
    if (onRequestChange) onRequestChange(id);
    else setLocalRequestId(id);
  }

  function selectWork(id: string) {
    setInspectedWork({ id, view, requestId: selectedRequestId });
  }

  function acceptBackfill(result: BackfillAccepted) {
    setAccepted(result);
    setRefreshToken((value) => value + 1);
    selectRequest(result.requestId);
  }

  return (
    <section className="work-operations" aria-label="Work operations">
      {(legacy || view === 'backfill') && (
        <BackfillView
          legacy={legacy}
          refreshToken={refreshToken}
          onAccepted={acceptBackfill}
          onRequest={selectRequest}
        />
      )}
      {(legacy || view === 'requests') && (
        <RequestsView
          refreshToken={refreshToken}
          acceptedRequestId={accepted?.requestId}
          selectedRequestId={selectedRequestId}
          selectRequest={selectRequest}
          onInspectWork={selectWork}
        />
      )}
      {(legacy || view === 'diagnostics') && (
        <DiagnosticsView
          refreshToken={refreshToken}
          selectedRequestWork={legacy ? selectedWork : null}
          onResetRequestWork={resetRequestWork}
          onSelectRequest={selectRequest}
        />
      )}
      {view === 'requests' && selectedWork && (
        <WorkProvenance
          atomicWorkId={selectedWork}
          onSelectRequest={selectRequest}
          onSelectWork={selectWork}
        />
      )}
    </section>
  );
}
