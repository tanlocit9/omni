import { platformRequest } from '../../api';

export type CalendarGoal = 'SYNC_INDICATORS' | 'SYNC_SIGNALS';

export interface CalendarFilter {
  month: string;
  goal: CalendarGoal;
  level: number;
  sectors: string[];
  systemGroupId?: string;
  targetDefinitionId?: string;
  bySector?: boolean;
}

export interface CalendarDay {
  day: string;
  expected: number;
  ready: number;
  preferExisting: number;
  refreshed: number;
  mixed: number;
  unknown: number;
  running: number;
}

export interface CalendarCoverage {
  snapshotAt: string;
  snapshotStale: boolean;
  observedAt: string;
  today: string;
  marketClosures?: string[];
  days: CalendarDay[];
  sectors?: { code: string; days: CalendarDay[] }[];
}

export interface CalendarAttempt {
  attemptId: string;
  workKey: string;
  jobType: string;
  service: string;
  stage: string;
  upstreamJobType?: string | null;
  since: string;
  requestId: string;
}

export interface CalendarDayDetail {
  attempts: CalendarAttempt[];
  truncated: boolean;
  missingSymbols?: string[];
  missingTruncated?: boolean;
}

function query(filter: CalendarFilter) {
  const params = new URLSearchParams({
    month: filter.month,
    goal: filter.goal,
  });
  if (filter.systemGroupId) {
    params.set('systemGroupId', filter.systemGroupId);
  } else {
    params.set('sectorLevel', String(filter.level));
    for (const code of filter.sectors) params.append('sectorCodes', code);
  }
  if (filter.targetDefinitionId)
    params.set('targetDefinitionId', filter.targetDefinitionId);
  return params;
}

export function readCoverage(filter: CalendarFilter, signal: AbortSignal) {
  const params = query(filter);
  if (filter.bySector) params.set('bySector', 'true');
  return platformRequest<CalendarCoverage>(
    `/api/v1/jobs/backfills/coverage?${params}`,
    { signal }
  );
}

export function refreshCalendarSnapshot() {
  return platformRequest<{
    status: 'INITIALIZED' | 'REFRESHED' | 'CURRENT' | 'BUSY';
  }>('/api/v1/jobs/backfills/coverage/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  });
}

export function readCalendarDay(
  filter: CalendarFilter,
  day: string,
  signal: AbortSignal
) {
  const params = query(filter);
  params.set('day', day);
  if (filter.bySector) params.set('includeMissing', 'true');
  return platformRequest<CalendarDayDetail>(
    `/api/v1/jobs/backfills/coverage/day?${params}`,
    { signal }
  );
}
