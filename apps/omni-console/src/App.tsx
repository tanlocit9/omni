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

import { EntryReview } from './entry/EntryReview';

type View =
  | 'entry'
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
      { id: 'entry', label: 'Entry Intelligence' },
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
  const { pathname } = window.location;
  const [, path] = pathname.split('/');
  const route = path || params.get('view');
  let requestId = params.get('requestId')?.trim() || null;
  if (path === 'requests' && !/^\/requests\/?$/.test(pathname)) {
    const id = /^\/requests\/([^/]+)\/?$/.exec(pathname)?.[1];
    try {
      requestId = id ? decodeURIComponent(id) : null;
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

function routeUrl(view: View, requestId: string | null = null) {
  const url = new URL(window.location.href);
  url.searchParams.delete('view');
  url.pathname =
    view === 'request-detail' && requestId
      ? '/requests/' + encodeURIComponent(requestId)
      : '/' + view;
  if (requestId && view !== 'request-detail')
    url.searchParams.set('requestId', requestId);
  else url.searchParams.delete('requestId');
  if (view !== 'sector-scanner') url.searchParams.delete('source');
  return url;
}

function SectionTabs({
  current,
  navigate,
}: {
  current: View;
  navigate: (view: View) => void;
}) {
  const activeGroup = navigationGroups.findIndex((group) =>
    group.items.some((item) => item.id === current)
  );
  const [selection, setSelection] = useState({ current, index: activeGroup });
  if (selection.current !== current) {
    setSelection({ current, index: activeGroup });
  }
  const selected =
    selection.current === current ? selection.index : activeGroup;
  const selectGroup = (index: number) => setSelection({ current, index });
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  return (
    <nav
      id="console-menu"
      aria-label="Console sections"
      className="console-navigation"
    >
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
            onClick={() => selectGroup(index)}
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
              selectGroup(target);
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
            <a
              key={item.id}
              href={routeUrl(item.id).href}
              className={current === item.id ? 'active' : ''}
              aria-current={current === item.id ? 'page' : undefined}
              onClick={(event) => {
                if (
                  event.defaultPrevented ||
                  event.button !== 0 ||
                  event.altKey ||
                  event.ctrlKey ||
                  event.metaKey ||
                  event.shiftKey
                )
                  return;
                event.preventDefault();
                navigate(item.id);
              }}
            >
              {item.label}
            </a>
          ))}
        </div>
      ))}
    </nav>
  );
}

function menuPreference(key: string) {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function App() {
  const [collapsed, setCollapsed] = useState(
    () => menuPreference('omni.menu.closed') === 'true'
  );
  const [width, setWidth] = useState(() =>
    Math.max(
      224,
      Math.min(380, Number(menuPreference('omni.menu.width')) || 224)
    )
  );
  useEffect(() => {
    try {
      localStorage.setItem('omni.menu.closed', String(collapsed));
      localStorage.setItem('omni.menu.width', String(width));
    } catch {
      /* Use in-memory state when browser storage is unavailable. */
    }
  }, [collapsed, width]);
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
    window.history.pushState(null, '', routeUrl(nextView, nextRequestId));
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
    <div
      className="app-shell min-h-screen bg-console-canvas"
      data-collapsed={collapsed}
      style={{ '--menu-width': width + 'px' } as React.CSSProperties}
    >
      <header className="flex min-h-18 items-center gap-3.5 border-0 border-b border-solid border-console-line bg-console-panel px-(--page-gutter) py-3">
        <button
          type="button"
          className="brand-mark menu-toggle"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-expanded={!collapsed}
          aria-controls="console-menu"
          onClick={() => setCollapsed(!collapsed)}
        >
          <svg
            width="21"
            height="21"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            aria-hidden="true"
          >
            <rect x="2" y="4" width="20" height="16" rx="3" />
            <path d="M9 4v16" />
            <path d={collapsed ? 'M13 9l3 3-3 3' : 'M17 9l-3 3 3 3'} />
          </svg>
        </button>
        <div>
          <h1>
            <a href="/dashboard">Omni Console</a>
          </h1>
          <p>Operations · Metadata · Query</p>
        </div>
        <div className="environment">
          <span />
          PRIVATE
        </div>
      </header>
      {!collapsed && (
        <div
          className="menu-resizer"
          role="separator"
          tabIndex={0}
          aria-label="Sidebar width"
          aria-orientation="vertical"
          aria-valuenow={width}
          aria-valuemin={224}
          aria-valuemax={380}
          onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
          onPointerMove={(e) => {
            if (e.currentTarget.hasPointerCapture(e.pointerId))
              setWidth(Math.min(380, Math.max(224, Math.round(e.clientX))));
          }}
          onKeyDown={(e) => {
            if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
              e.preventDefault();
              setWidth(
                Math.min(
                  380,
                  Math.max(224, width + (e.key === 'ArrowLeft' ? -12 : 12))
                )
              );
            }
          }}
        />
      )}
      <SectionTabs current={navigationView} navigate={navigate} />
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
        {view === 'entry' && <EntryReview />}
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
