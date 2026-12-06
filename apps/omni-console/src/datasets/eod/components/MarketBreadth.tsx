import { useCallback } from 'react';

import { WidgetStateView } from '../../../dashboard/shared/WidgetStateView';
import type { DatasetWidgetProps, WidgetState } from '../../../dashboard/types';
import { useWidgetRequest } from '../../../dashboard/useWidgetRequest';
import { getMarketBreadth } from '../api';
import type { MarketBreadthResponse } from '../types';

const exchange = 'HOSE';

function comparableCount({
  advancing,
  declining,
  unchanged,
}: MarketBreadthResponse['metrics']): number {
  return advancing + declining + unchanged;
}

export function MarketBreadth({ definition }: DatasetWidgetProps) {
  const request = useCallback(
    (signal: AbortSignal) => getMarketBreadth(signal, exchange),
    []
  );
  const toState = useCallback(
    (data: MarketBreadthResponse): WidgetState<MarketBreadthResponse> => {
      const provenance = {
        effectiveDataDate: data.effectiveDataDate,
        generatedAt: data.generatedAt,
        dataVersions: data.dataVersions,
      };
      if (data.metrics.total === 0 && !data.truncated) {
        return {
          status: 'empty',
          message: 'No EOD rows exist for the effective date.',
          provenance,
        };
      }
      if (
        data.truncated ||
        comparableCount(data.metrics) < data.metrics.total ||
        data.metrics.total < Object.keys(data.dataVersions).length
      ) {
        return { status: 'partial', data, provenance };
      }
      return {
        status: 'ready',
        data,
        stale: false,
        provenance,
      };
    },
    []
  );
  const { state, refresh } = useWidgetRequest(request, toState);

  return (
    <WidgetStateView
      definition={definition}
      state={state}
      onRefresh={refresh}
      controls={<p className="muted">Exchange {exchange}</p>}
      renderReady={(data) => (
        <>
          {data.truncated && (
            <p className="muted">The query returned a limited set of rows.</p>
          )}
          {data.metrics.total < Object.keys(data.dataVersions).length && (
            <p className="muted">
              {data.metrics.total} rows returned from{' '}
              {Object.keys(data.dataVersions).length} catalog partitions for
              this date.
            </p>
          )}
          {comparableCount(data.metrics) < data.metrics.total && (
            <p className="muted">
              Comparable prices for {comparableCount(data.metrics)} of{' '}
              {data.metrics.total} returned rows.
            </p>
          )}
          <dl className="breadth-metrics">
            <div className="positive">
              <dt>Advancing</dt>
              <dd>{data.metrics.advancing}</dd>
            </div>
            <div className="negative">
              <dt>Declining</dt>
              <dd>{data.metrics.declining}</dd>
            </div>
            <div>
              <dt>Unchanged</dt>
              <dd>{data.metrics.unchanged}</dd>
            </div>
          </dl>
        </>
      )}
    />
  );
}
