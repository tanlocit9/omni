import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';

import { listDatasets, type DatasetManifest } from './api';
import { DatasetExplorer } from './components/DatasetExplorer';
import { JobsPanel } from './components/JobsPanel';
import { SqlConsole } from './components/SqlConsole';
import { DashboardPage } from './dashboard/DashboardPage';
import { ListingSyncView } from './operations/ListingSyncView';
import { WorkOperations, type WorkView } from './operations/WorkOperations';

type View =
  | 'explorer'
  | 'sql'
  | 'jobs'
  | 'dashboard'
  | 'sector-scanner'
  | 'listing-import'
  | WorkView;

function isWorkView(view: View): view is WorkView {
  return (
    view === 'work' ||
    view === 'backfill' ||
    view === 'requests' ||
    view === 'request-detail' ||
    view === 'diagnostics'
  );
}

const enableSectorDemo = import.meta.env.DEV;
const SectorScannerPage = enableSectorDemo
  ? lazy(async () => {
      const { SectorScannerPage } = await import(
        './market-structure/SectorScannerPage'
      );
      return { default: SectorScannerPage };
    })
  : null;
const QuerySectorScannerPage = enableSectorDemo
  ? lazy(async () => {
      const { QuerySectorScannerPage } = await import(
        './market-structure/QuerySectorScannerPage'
      );
      return { default: QuerySectorScannerPage };
    })
  : null;

const navigationGroups: {
  label: string;
  items: { id: View; label: string }[];
}[] = [
  {
    label: 'Operations',
    items: [
      { id: 'requests', label: 'Requests' },
      { id: 'backfill', label: 'Backfill' },
      { id: 'listing-import', label: 'Listings' },
      { id: 'jobs', label: 'Job Definitions' },
      { id: 'diagnostics', label: 'Diagnostics' },
      { id: 'work', label: 'Work Operations' },
    ],
  },
  {
    label: 'Data',
    items: [
      { id: 'explorer', label: 'Dataset Explorer' },
      { id: 'sql', label: 'SQL Console' },
    ],
  },
  {
    label: 'Market',
    items: [
      { id: 'dashboard', label: 'Market Review' },
      ...(enableSectorDemo
        ? [{ id: 'sector-scanner' as const, label: 'Sector Scanner' }]
        : []),
    ],
  },
];
const navigation = navigationGroups.flatMap((group) => group.items);

function readRoute(): {
  view: View;
  requestId: string | null;
  queryScanner: boolean;
} {
  const params = new URLSearchParams(window.location.search);
  const [, path, id] = window.location.pathname.split('/');
  const route = path || params.get('view');
  let requestId = params.get('requestId')?.trim() || null;
  if (path === 'requests' && id) {
    try {
      requestId = decodeURIComponent(id);
    } catch {
      requestId = null;
    }
  }
  const view =
    route === 'request-detail' || (route === 'requests' && requestId)
      ? requestId
        ? 'request-detail'
        : 'requests'
      : navigation.find((item) => item.id === route)?.id ??
        (requestId ? 'work' : 'dashboard');
  return {
    view,
    requestId,
    queryScanner: view === 'sector-scanner' && params.get('source') === 'query',
  };
}

function SectionTabs({
  current,
  navigate,
}: {
  current: View;
  navigate: (view: View) => void;
}) {
  const [selected, setSelected] = useState(() =>
    navigationGroups.findIndex((group) =>
      group.items.some((item) => item.id === current)
    )
  );
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  return (
    <nav aria-label="Console sections" className="console-navigation">
      <div className="section-tabs" role="tablist" aria-label="Menu groups">
        {navigationGroups.map(({ label }, index) => (
          <button
            type="button"
            key={label}
            role="tab"
            id={'tab-' + label}
            ref={(el) => {
              tabs.current[index] = el;
            }}
            aria-controls={'menu-' + label}
            aria-selected={selected === index}
            tabIndex={selected === index ? 0 : -1}
            onClick={() => setSelected(index)}
            onKeyDown={(event) => {
              const n = navigationGroups.length;
              const target = (
                {
                  Home: 0,
                  End: n - 1,
                  ArrowRight: (index + 1) % n,
                  ArrowLeft: (index + n - 1) % n,
                } as Record<string, number>
              )[event.key];
              if (target === undefined) return;
              event.preventDefault();
              setSelected(target);
              tabs.current[target]?.focus();
            }}
          >
            {label}
          </button>
        ))}
      </div>
      {navigationGroups.map((group, index) => (
        <div
          key={group.label}
          role="tabpanel"
          id={'menu-' + group.label}
          aria-labelledby={'tab-' + group.label}
          hidden={selected !== index}
          className="console-navigation-group"
        >
          {group.items.map((item) => (
            <button
              type="button"
              key={item.id}
              className={current === item.id ? 'active' : ''}
              aria-current={current === item.id ? 'page' : undefined}
              onClick={() => navigate(item.id)}
            >
              {item.label}
            </button>
          ))}
        </div>
      ))}
    </nav>
  );
}

export function App() {
  const [route, setRoute] = useState(readRoute);
  const { view, requestId, queryScanner } = route;
  const navigationView = view === 'request-detail' ? 'requests' : view;
  const explicitNavigation = useRef(
    window.location.pathname !== '/' ||
      new URLSearchParams(window.location.search).has('view') ||
      new URLSearchParams(window.location.search).has('requestId')
  );
  const navigate = (nextView: View, nextRequestId: string | null = null) => {
    explicitNavigation.current = true;
    const url = new URL(window.location.href);
    url.searchParams.delete('view');
    url.pathname =
      nextView === 'request-detail' && nextRequestId
        ? '/requests/' + encodeURIComponent(nextRequestId)
        : '/' + nextView;
    if (nextRequestId && nextView !== 'request-detail')
      url.searchParams.set('requestId', nextRequestId);
    else url.searchParams.delete('requestId');
    if (nextView !== 'sector-scanner') url.searchParams.delete('source');
    window.history.pushState(null, '', url);
    setRoute(readRoute());
  };
  const [manifest, setManifest] = useState<DatasetManifest | null>(null);
  const selectManifest = useCallback(
    (selected: DatasetManifest | null) => setManifest(selected),
    []
  );

  useEffect(() => {
    const onPopState = () => {
      explicitNavigation.current = true;
      setRoute(readRoute());
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    if (explicitNavigation.current) return;
    let current = true;
    listDatasets()
      .then((datasets) => {
        if (current && datasets.length === 0 && !explicitNavigation.current) {
          setRoute({ view: 'explorer', requestId: null, queryScanner: false });
        }
      })
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, []);

  return (
    <div className="app-shell min-h-screen bg-console-canvas">
      <header className="flex min-h-18 items-center gap-3.5 border-0 border-b border-solid border-console-line bg-console-panel px-(--page-gutter) py-3">
        <div className="brand-mark">O</div>
        <div>
          <h1>Omni Console</h1>
          <p>Operations · Metadata · Query</p>
        </div>
        <div className="environment">
          <span />
          PRIVATE
        </div>
      </header>
      <SectionTabs
        key={navigationView}
        current={navigationView}
        navigate={navigate}
      />
      <div className="console-content mx-auto w-full min-w-0 max-w-[1720px] px-(--page-gutter) pt-6 pb-10 [@media(max-width:760px)]:pt-4 [@media(max-width:760px)]:pb-7.5">
        {view === 'explorer' && (
          <DatasetExplorer
            onSelect={selectManifest}
            onOpenWork={() => navigate('work')}
          />
        )}
        {view === 'sql' && <SqlConsole manifest={manifest} />}
        {view === 'jobs' && <JobsPanel onOpenWork={() => navigate('work')} />}
        {view === 'listing-import' && <ListingSyncView />}
        {isWorkView(view) && (
          <WorkOperations
            view={view}
            requestId={requestId}
            onRequestChange={(id) =>
              navigate(
                view === 'work' ? 'work' : id ? 'request-detail' : 'requests',
                id
              )
            }
          />
        )}
        {view === 'dashboard' && <DashboardPage />}
        {SectorScannerPage && view === 'sector-scanner' && (
          <Suspense
            fallback={<p role="status">Đang tải màn hình thử nghiệm…</p>}
          >
            {queryScanner && QuerySectorScannerPage ? (
              <QuerySectorScannerPage />
            ) : (
              <SectorScannerPage />
            )}
          </Suspense>
        )}
      </div>
    </div>
  );
}
