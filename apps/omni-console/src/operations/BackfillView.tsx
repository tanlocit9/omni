import { useEffect, useRef, useState } from 'react';
import { BackfillForm } from './BackfillForm';
import { BackfillCalendar } from './calendar/BackfillCalendar';
import type { BackfillAccepted, BackfillDraft } from './types';

export function BackfillView({
  legacy,
  refreshToken,
  onAccepted,
  onRequest,
}: {
  legacy: boolean;
  refreshToken: number;
  onAccepted: (result: BackfillAccepted) => void;
  onRequest: (id: string) => void;
}) {
  const [showForm, setShowForm] = useState(false);
  const [draft, setDraft] = useState<BackfillDraft | null>(null);
  const draftDialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (draft && !draftDialog.current?.open) draftDialog.current?.showModal();
  }, [draft]);

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="m-0 text-sm font-medium text-console-accent">
            {legacy ? 'Work Operations' : 'Backfill'}
          </h2>
          <h3 className="m-0 mt-1 text-2xl font-semibold tracking-tight">
            Backfill Calendar
          </h3>
        </div>
        <button
          type="button"
          aria-expanded={showForm}
          className="rounded-md border-0 bg-console-accent px-4 py-2 font-semibold text-console-canvas"
          onClick={() => setShowForm((value) => !value)}
        >
          {showForm ? 'Close backfill form' : 'New backfill'}
        </button>
      </div>
      {showForm && <BackfillForm onAccepted={onAccepted} />}
      {draft && (
        <dialog
          className="calendar-draft-dialog"
          ref={draftDialog}
          aria-label="Confirm backfill"
          onCancel={(event) => {
            event.preventDefault();
            if (!event.currentTarget.querySelector('form[aria-busy="true"]'))
              setDraft(null);
          }}
        >
          <BackfillForm
            initialScope={draft}
            onCancel={() => setDraft(null)}
            onAccepted={(result) => {
              setDraft(null);
              onAccepted(result);
              requestAnimationFrame(() =>
                document
                  .getElementById('selected-backfill-request')
                  ?.scrollIntoView({ block: 'start' })
              );
            }}
          />
        </dialog>
      )}
      <BackfillCalendar
        refreshToken={refreshToken}
        onBackfill={setDraft}
        onRequest={(id) => {
          onRequest(id);
          requestAnimationFrame(() =>
            document
              .getElementById('selected-backfill-request')
              ?.scrollIntoView({ block: 'start' })
          );
        }}
      />
    </>
  );
}
