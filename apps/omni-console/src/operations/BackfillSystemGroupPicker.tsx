import { useEffect, useState } from 'react';
import { getBackfillSystemGroups } from './api';
import type { BackfillSystemGroup } from './types';

export function BackfillSystemGroupPicker({
  selected,
  onSelect,
}: {
  selected: BackfillSystemGroup | null;
  onSelect: (group: BackfillSystemGroup | null) => void;
}) {
  const [retry, setRetry] = useState(0);
  const [catalog, setCatalog] = useState<
    BackfillSystemGroup[] | 'unavailable' | null
  >(null);

  useEffect(() => {
    const abort = new AbortController();
    Promise.resolve()
      .then(() => getBackfillSystemGroups(abort.signal))
      .then((groups) => {
        if (!abort.signal.aborted) setCatalog(groups);
      })
      .catch(() => {
        if (!abort.signal.aborted) setCatalog('unavailable');
      });
    return () => abort.abort();
  }, [retry]);

  if (catalog === 'unavailable') {
    return (
      <div role="alert">
        <p>Không tải được nhóm hệ thống.</p>
        <button
          type="button"
          onClick={() => {
            onSelect(null);
            setCatalog(null);
            setRetry((value) => value + 1);
          }}
        >
          Thử lại
        </button>
      </div>
    );
  }

  return (
    <label>
      <span>Nhóm hệ thống</span>
      <select
        value={selected?.id ?? ''}
        disabled={!catalog?.length}
        onChange={(event) =>
          onSelect(
            catalog?.find((item) => item.id === event.target.value) ?? null
          )
        }
      >
        <option value="">
          {catalog === null
            ? 'Đang tải nhóm…'
            : catalog.length
            ? 'Chọn nhóm'
            : 'Chưa có nhóm'}
        </option>
        {catalog?.map((group) => (
          <option key={group.id} value={group.id}>
            {group.name} ({group.memberCount} mã)
          </option>
        ))}
      </select>
    </label>
  );
}
