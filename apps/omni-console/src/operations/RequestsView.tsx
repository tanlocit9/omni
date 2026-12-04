import { RequestList } from './RequestList';
import { RequestDetail } from './RequestDetail';

export function RequestsView({
  refreshToken,
  acceptedRequestId,
  selectedRequestId,
  selectRequest,
  onInspectWork,
}: {
  refreshToken: number;
  acceptedRequestId?: string;
  selectedRequestId: string | null;
  selectRequest: (id: string | null) => void;
  onInspectWork: (id: string) => void;
}) {
  return (
    <>
      <RequestList
        refreshToken={refreshToken}
        acceptedRequestId={acceptedRequestId}
        onSelectRequest={selectRequest}
      />
      {selectedRequestId && (
        <div id="selected-backfill-request">
          <RequestDetail
            key={selectedRequestId}
            requestId={selectedRequestId}
            onClose={() => selectRequest(null)}
            onInspectWork={onInspectWork}
          />
        </div>
      )}
    </>
  );
}
