# Omni Release Notes

## 2026-12-28 - ACB correction replay and backfill visibility

Platform queues bounded Market Structure replay after an ACB EOD correction.
Analyzer pins the corrected rows and their lineage. The Scanner shows the active
multi-session alert, and Backfill Request Detail shows per-session ACB Market
Structure status. V32 is required for replay activation.

## 2026-12-27 - Opt-in ACB Market Structure pipeline

Platform records prospective EOD READY observations in `eod_ready_observations`
and tracks Market Structure admissions separately for exact HOSE ACB cutoff pairs.
Platform takes calendar availability, price scale, and adjustment basis from a
single input evidence setting. Analyzer consumes admitted commands and Query can
serve accepted ACB results to the Console Scanner and Chart. Live activation
and the retained-data pilot remain pending.
The ACB intake can admit late EOD completions for their original trading
session once the preceding session has an exact READY proof. Reconstruction
records the actual observation timestamp separately from each analytical date.

## 2026-12-27 - Isolated Market Structure outbox dispatcher

Platform splits Market Structure and existing job candidates before outbox claim.
The MS dispatcher has one dedicated thread and a one-claim batch per instance.
Activation is disabled by default. The EOD admission subscriber remains pending.
[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3033-versioned-publication-contract)

## 2026-12-27 - Market Structure dispatch isolation decision

Plan 031 specifies a dedicated internal Platform dispatcher for Market
Structure. EOD completion records the wakeup. Market Structure dependency waits
and publish retries use separate execution and claim capacity. Verification
includes measured thread counts under concurrent dispatch and retry.
[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3033-versioned-publication-contract)

## 2026-12-27 - PostgreSQL READY reads for Market Structure

Platform serves registered, immutable Market Structure proofs on the configured
feature path. Query resolves and validates the pinned Parquet bytes through the
shared PostgreSQL reader. Scanner and Chart runtime wiring remains open.

## 2026-12-27 - Market Structure worker stages admitted EOD windows

Analyzer now takes two independently admitted EOD windows through exact Parquet
reads, adjusted-price validation, evaluation and enrolled output staging. Local
verification uses simulated storage and readiness with real Parquet bytes.
[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3033-versioned-publication-contract)

## 2026-12-27 - Versioned EOD completion notification

Platform exposes an internal after-commit listener boundary when a versioned
EOD work proof advances to READY. The notification carries the exact work,
attempt, date and data version. Market Structure admission remains open.
[Worker completion](docs/reference/018-i10-worker-completion.md#ordering-and-transaction)

## 2026-12-27 - Market Structure publication input verification

Analyzer now has a locally verified adapter for two independently admitted EOD
windows. It reads immutable Parquet for each approved PostgreSQL work proof and
validates the trading dates. [Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3033-versioned-publication-contract)
records the remaining runtime wiring and evidence gates.

## 2026-12-27 - Bounded latest-vintage EOD backtest

Analyzer replays pinned adjusted EOD Parquet by session, independently of
Backfill. Reports keep the alert entry window, follow-up horizon and missing
evidence explicit. Plan 031 separates this study from reconstructing the
exact inputs a historical Omni run saw.
[Backtest CLI](apps/analyzer/README.md#pinned-eod-backtest)

## Backfill Calendar market closures and manual refresh

Work Operations can refresh the coverage snapshot from the Calendar. Platform
also excludes announced Vietnamese market closures for 2026 and 2027 from
Calendar coverage and dated Indicators and Signals backfills.
[Calendar API and schedule](docs/reference/009-indicators-backfill.md#backfill-calendar-prototype)

## Backfill Calendar periodic refresh

Platform supports periodic revision checks and snapshot refresh through
`BACKFILL_CALENDAR_REFRESH_CRON`. See the
[Calendar refresh setup](database/diagnostics/backfill-calendar/README.md#local-setup).

## 2026-12-26 - Monitor PostgreSQL I/O and Requests latency in Grafana

Omni Local adds PostgreSQL block read and write rates and GET Requests p95.
See [local monitoring and metric scope](docs/plans/007-portable-docker-deployment.md#local-monitoring).

## Dispatch performance

Operations → Diagnostics groups retained output waits by partition, shows median and P95 dispatch latency by job, and separates pending dependency waits from retained reasons.

## Listings Management

Browse VSDC observations, destination-filtered transfers and recent sync status. Work diagnostics identifies the request sample and retains the separate execution backlog.

## Request monitoring and output admission

Console gains request paths, history windows, global totals and measured worker intervals. Core retries output waits separately and wakes a successor on READY advancement. [Four SQL diagnostics](database/diagnostics/requests/README.md) support comparison. Range batching remains design-only.

## 2026-12-23 - Reconcile Plan 031 with the P15 baseline

The roadmap uses structure-first research. Plan 031 separates fixture coverage
from historical EOD qualification and records which local publication and
read contracts still need runtime evidence.
[Plan 031 evidence](docs/plans/031-market-waves-and-technical-setups.md#local-evidence-and-remaining-gates).

## 2026-12-21 - Introduce migration planning

The [migration standard](docs/governance/002-migration-plan-standard.md) adds a
separate lifecycle and owner-gated retained-operation evidence.
[MIG-001](docs/migrations/001-minio-to-rustfs.md) proposes evaluation and migration
from MinIO to RustFS. [MIG-002](docs/migrations/002-spring-boot-4-1-upgrade.md)
proposes a supported Spring Boot line and independent pgJDBC security assessment;
[MIG-003](docs/migrations/003-kafka-broker-upgrade.md) proposes a supported Kafka
broker with retained KRaft/offset safety. Priorities reflect the December 21
weekly review, not an approved schedule. Documentation only; no increment
rescheduling, provider adoption, retained-state change or migration execution
is claimed.

## 2026-12-09 - Split Indicators increments and defer multi-replica work

[Plan 032](docs/plans/032-indicators-correctness-scale-and-query.md) registers
P15-I1 replay, P15-I2 backfill efficiency and P15-I3 query caching as
approval-gated work. I3 can run independently of the compute path. The
former scale slice moves to
[TD-011](docs/technical-debt/011-deferred-observability-capacity-and-realtime.md#indicator-horizontal-scale).

## 2026-12-09 - Plan Indicators correctness, scale and query

[Plan 032](docs/plans/032-indicators-correctness-scale-and-query.md) records
the current source baseline and proposes replay parity and measurement,
followed by less repeated computation and I/O, version-aware query caching
and multi-replica publication verification.

## 2026-12-23 - Request issue details and Plan 031 evidence

Console opens request details on a dedicated route and shows recorded failure
codes, direct dependencies and exact-date input evidence for affected attempts.
The local Plan 031 evidence refresh keeps the historical replay and production
publication gates open. [Request detail contract](docs/reference/014-atomic-request-polling.md#api)
and [Plan 031 evidence](docs/plans/031-market-waves-and-technical-setups.md#local-evidence-and-remaining-gates).

## 2026-12-23 - Backfill system groups

Backfill and its Calendar offer the fixed TCBS roster as a separate system
scope. Platform uses the same membership resolution for coverage and request
admission. [Backfill contract](docs/reference/009-indicators-backfill.md#system-group-scope)

## 2026-12-22 - Backfill Calendar development startup refresh

Platform dev initializes or refreshes a stale Calendar snapshot in the
background after startup. A current snapshot is reused. Manual refresh uses
the same PostgreSQL operation through Flyway V30.
[Local setup](database/diagnostics/backfill-calendar/README.md)

## 2026-12-22 - Backfill Calendar schema migration

Flyway V29 creates the Calendar read model or adopts an existing matching
prototype. Initial population and later refresh use a separate operation.
Calendar identifies an uninitialized snapshot before presenting coverage.
[Local setup](database/diagnostics/backfill-calendar/README.md)

## 2026-12-22 - Market Structure local integration

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3439-pinned-reads-and-independent-backtest)
connects the Console Scanner to an opt-in Query fixture API and adds an Analyzer
CLI for bounded synthetic Backtest. The Platform adapter verifies an exact EOD
attempt selected by the admission boundary. Live historical selection remains open.

## 2026-12-22 - Market Structure cutoff and replay fixtures

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3439-pinned-reads-and-independent-backtest)
adds fixture-backed coverage for independently selected cutoff proofs, exact
Chart pins and Backtest readiness within its own date range during Backfill.
Runtime admission and the Research Lab entry point remain open.

## 2026-12-21 - Local Market Structure publication contract

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-3033-versioned-publication-contract)
defines a versioned Parquet row per listing and session, including both EOD
cutoffs and their versions. The local writer and registration validators cover
positive empty evaluations. Runtime admission still needs independently
approved current and prior-as-of inputs before the job can be declared.

## 2026-12-20 - Market Structure read contract fixtures

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#msi-29-scanner-and-chart-read-contract)
adds shared Scanner and Chart read fixtures for the fixed SYSTEM group. The
offline consumer checks distinguish empty, missing, pending, stale and
non-trading sessions and reject a Chart with a different lineage pin.

## 2026-12-20 - Sector Scanner Console pilot

[Omni Console](apps/omni-console/README.md#sector-scanner-pilot) has a local
Sector Scanner for the 20-symbol research cohort, with filters, chart drill-down
and an OHLC table. The view labels its synthetic evidence and is gated in
normal production builds.

## 2026-12-20 - Separate EOD zone contact from early approach

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#december-18-early-alerts-and-indicator-context)
distinguishes zone contact on the evaluated candle from a close approaching
an untouched zone. Replay reports retain same-session contact and calculate
lead time on alerts issued before contact.

## 2026-12-18 - Offline early-alert replay

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#december-18-early-alerts-and-indicator-context)
adds a synthetic replay for both zone approaches, conditional sessions to
the zone, and pinned indicator context at the evaluation cutoff.
The replay explains whether the price reacted after contact, reversed
before reaching the band, or closed through the far edge.
An episode opens when the adjusted close moves toward the band and comes
within 0.5 ATR14, inclusive. Synthetic replay measurement tracks first
contact and setup lead time, with separate counts for unresolved outcomes.

## 2026-12-18 - Plan 031 early-alert research scope

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#december-18-early-alerts-and-indicator-context)
adds offline support and resistance proximity alerts with MA, Ichimoku and
volume context. It adds a conditional estimate of sessions until the price
reaches the zone and scopes parallel research implementation. The plan records
later news context and historical probability validation as separate steps.

## 2026-12-17 - Synthetic offline research integration

[Plan 031 MSI-27](docs/plans/031-market-waves-and-technical-setups.md#msi-27-synthetic-offline-integration)
connects structure, Support Rebound, first-touch and report previews in
one offline pipeline, with a standalone synthetic replay page.

## 2026-12-17 - Synthetic first-touch benchmark

[Plan 031 MSI-26](docs/plans/031-market-waves-and-technical-setups.md#msi-26-synthetic-first-touch-benchmark)
compares three fixture arms across a chronological split. It records coverage,
purged windows and first-touch outcomes at pinned cutoffs.

## 2026-12-17 - Offline report preview and scanner prototype

[Plan 031 MSI-23 and MSI-25](docs/plans/031-market-waves-and-technical-setups.md#msi-23-offline-report-preview)
add copy-ready report formats and a standalone scanner for synthetic setup
fixtures.

## 2026-12-16 - Offline entry report and chart prototype

[Plan 031 MSI-22 and MSI-24](docs/plans/031-market-waves-and-technical-setups.md#msi-22-offline-structured-report)
add a structured Analyzer report and a standalone prototype for replaying
structure, price zones and synthetic setup levels.

## 2026-12-16 - Offline first-touch evaluation

[Plan 031 MSI-20](docs/plans/031-market-waves-and-technical-setups.md#msi-20-offline-first-touch-outcomes)
evaluates frozen target and invalidation levels in the five-session window.
The evaluator preserves pending, missing-evidence and same-bar ambiguity states.

## 2026-12-16 - Offline Support Rebound rule

[Plan 031 MSI-19](docs/plans/031-market-waves-and-technical-setups.md#msi-19-offline-support-rebound)
issues a research setup when a newly confirmed low lands within known support
and the cutoff close meets recovery. The setup freezes entry, target and
invalidation levels.

## 2026-12-16 - Offline Entry Setup and outcome contract

[Plan 031 MSI-18](docs/plans/031-market-waves-and-technical-setups.md#msi-18-offline-entry-research-contract)
freezes setup identity, adjusted barriers, the five-session first-touch window,
and versioned raw evidence for later execution simulation.

## 2026-12-15 - Offline Market Structure snapshot

[Plan 031 MSI-16](docs/plans/031-market-waves-and-technical-setups.md#msi-16-offline-structure-snapshot)
composes confirmed swings, ATR14, structure and zones at a pinned cutoff.
The offline Analyzer reports ATR distances to eligible bands and carries the
cutoff EOD state and exact input versions.

## 2026-12-15 - Offline Market Structure classification

[Plan 031 MSI-15](docs/plans/031-market-waves-and-technical-setups.md#msi-15-offline-structure-classification)
adds swing-derived trend, range, mixed and unknown states to the offline
Analyzer. Results include comparison reasons and confirmed-swing breaks.
MSI-16 owns composition with price zones.

## 2026-12-15 - Offline Market Structure price zones

[Plan 031 MSI-14](docs/plans/031-market-waves-and-technical-setups.md#msi-14-offline-price-zones)
adds as-of support and resistance bands to the offline Analyzer. The owner
selected confirmed pivots with `k=2` as the offline baseline. Zones keep fixed
ATR-based bounds and record touch episodes, rebound, and lifecycle status.

## 2026-12-15 - Offline swing candidate benchmark

[Plan 031 MSI-13](docs/plans/031-market-waves-and-technical-setups.md#msi-13-synthetic-benchmark)
compares three candidates on four pinned synthetic scenarios. A late-EOD
case exposes nine ATR ZigZag replay mismatches. The comparison informed the
subsequent MSI-14 offline baseline decision.

## 2026-12-15 - Offline ATR ZigZag candidate

[Plan 031 MSI-12](docs/plans/031-market-waves-and-technical-setups.md#bounded-delivery-by-checkpoint)
adds a causal reversal candidate based on MSI-09 ATR14. The offline Analyzer
freezes the reversal distance on the provisional extreme and requires a
later adjusted close for confirmation. MSI-13 owns candidate selection.

## 2026-12-15 - Offline volatility and first swing candidates

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#bounded-delivery-by-checkpoint)
records the synthetic implementations of MSI-09, MSI-10 and MSI-11. The Analyzer
computes volatility and produces separate trailing-extrema and confirmed-pivot
candidates from session-aware windows. Candidate comparison and selection
remain with MSI-13.

## 2026-12-14 - Market Structure offline foundation integration

[Plan 031 MSI-08](docs/plans/031-market-waves-and-technical-setups.md#bounded-delivery-by-checkpoint)
connects calendar/listing resolution and pinned EOD adaptation through an
offline runner. A synthetic December transfer fixture tests the announced
HNX-to-HOSE boundary, interruption days and missing first-day HOSE EOD.
Live listing sync and historical EOD admission remain under Plan 030.

## 2026-12-14 - Market Structure synthetic foundation

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#bounded-delivery-by-checkpoint)
records the first offline MSI-03 through MSI-06 implementation. Analyzer has a
versioned research input, calendar/listing resolution, pinned EOD adaptation
and deterministic synthetic fixtures. MSI-08 integrates these components
through the offline runner.

## 2026-12-14 - Workstream delivery identifiers

The [implementation plan standard](docs/governance/001-implementation-plan-standard.md#delivery-identifiers-and-historical-plans)
adopts MSI for Market Structure and SYS for new shared system increments.
Omni Watch and technical debt records link to their delivery owners.
Existing registry IDs and numbered plan paths retain their history.
Plan 031 uses MSI checkpoints for current handoffs, with its earlier labels
retained for reference. No increment was scheduled by this change.

## 2026-12-14 - Plan 031 ownership reconciliation

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md#existing-plan-coverage-and-remaining-work)
maps existing work to Plans 007, 030 and 032 and identifies the remaining
structure-first proposal. Roadmap and flow references now use the same
ordering and scope. The [v3 cross-reference](docs/plans/031-market-waves-and-technical-setups.md#v3-work-item-cross-reference)
maps 50 MSI and 12 OW checkpoints, including OW-12 to existing P5-I4
verification. This is a documentation update with no increment scheduling
or runtime activation.

## 2026-12-12 - Draft Plan 031 sequential agent playbook

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md) adds Vietnamese R00–R11 copy-ready checkpoints, proposed dependency and parallel research/UI tracks, model routing and primary/cheap_worker responsibilities, benchmark design and evidence handoff. Documentation only; no schedule, ADR acceptance, runtime or gateway execution. Graph detection, static audit, rendering and executable checks remain pending.

## 2026-12-11 - Draft research UI and report delivery

Plan 031 adds offline Research Lab, structure chart, scanner, channel-neutral report and message preview; Telegram delivery remains deferred. Proposed ADR-009 clarifies boundaries. Agent plan workflow links architecture visualization guidance and owner-gated technical debt proposals. Documentation only; graph/static audit and executable checks pending.

## 2026-12-11 - Draft market structure research amendment

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md) and [proposed ADR-009](docs/adr/009-point-in-time-market-structure.md) describe causal structure-first entry research. Documentation only; no schedule or runtime changes. Graph, static audit and executable checks not run; owner review pending.

## 2026-12-10 - Sync VSDC listings from Omni Console

**Operations → Listings → Sync Listings** queues VSDC acquisition. Ingestor
fetches current and historical listing observations and returns them to Platform
for PostgreSQL persistence. The scheduler outbox delivers the idempotent request,
and Console displays its ID once Platform commits it. Invalid rows are isolated,
and VSDC directory status is retained as evidence without confirming sessions.
[Listing sync](docs/flows/002-stock-sync.md#listing-sync).

## 2026-12-09 - Align listing import names

Ingestor publishes with `publish-listing-batch` to `topic-import-listings`.
V28 creates the listing table as `security_listing`. See the
[rollout procedure](docs/flows/002-stock-sync.md#reviewed-listing-batch).

## 2026-12-08 - Deliver reviewed listing batches from Ingestor

Ingestor normalizes a curated VSDC batch and publishes observations to Kafka.
Platform assigns timeline identities and validates the batch using the existing
importer.
[Reviewed listing batch](docs/flows/002-stock-sync.md#reviewed-listing-batch).

## 2026-12-08 - Preview historical EOD membership

Platform can preview dated EOD candidates from a pinned reviewed listing
revision. Confirmed suspension days are excluded, and unknown membership holds
the request. Durable intent and dispatch remain open in
[P14-I12](docs/plans/030-static-graph-dispatch-planner.md#historical-eod-admission).

## 2026-12-08 - Add reviewed listing timeline source

P14-I11 adds forward migration V28, an internal reviewed-evidence importer and
date resolution at an exact evidence revision. The import event carries its
revision, and a transaction advisory lock serializes imports. The real-data batch
and owner review remain open. P14-I12 owns EOD integration.
[Plan 030](docs/plans/030-static-graph-dispatch-planner.md#listing-history-work-items).

## 2026-12-07 - Retire unused symbol projection metadata

Platform stops storing five unused fields in `symbols.meta_json`. The symbol
upsert payload and execution metadata keep their existing fields. The separate
data cleanup is documented in the [database guide](docs/data/003-database.md#symbols).

## 2026-12-07 - Plan Market Waves and Technical Setups

[Plan 031](docs/plans/031-market-waves-and-technical-setups.md) starts with
current wave classification and ranking using reusable symbol features.
Historical wave transitions follow, with a five-session trial, then a
short-term rebound setup evaluated in the context of the current wave.
Roadmap scheduling and runtime delivery are pending owner decisions.

## 2026-12-07 - Plan historical listings and EOD backfill

Plan 030 registers pending P14-I11 for reviewed VSDC current and historical
listing metadata and P14-I12 for Platform-only EOD backfill admission. The MZG
probe confirmed that VND returned prices from both exchanges and that the
current cold-start cutoff would retain UPCOM rows in a HOSE request. I12 gates
dispatch on a compatible, accepted, non-empty VERSIONED merge base.
[Plan 030](docs/plans/030-static-graph-dispatch-planner.md#eod-listing-history-follow-up).

## 2026-12-06 - Add opt-in Analyzer Indicator concurrency

`INDICATOR_KAFKA_CONCURRENCY` controls a bounded Analyzer Indicator worker pilot
and defaults to one. Eligible VERSIONED jobs can overlap across output files.
The worker preserves same-file order and commits offsets after terminal
acknowledgments. [Plan 027](docs/plans/027-concurrent-workers-and-writer-batching.md#indicator-runtime-pilot).

## 2026-12-06 - Reconcile merged intraday and Ingestor concurrency fixes

`1a39dcb` rejects VCI responses at the row cap and preserves separate
execution manifests for identical published data. `1358256` lets one
Ingestor instance overlap Symbols with price processing; EOD and Intraday
EOD share the sequential price loop. P9-I1 remains verification pending.
Local verification passed 76 focused tests, including the disposable P14
chain. Main-head CI stopped at affected formatting. The broader P12
throughput and writer plan stays owner-gated.
[Plan 013](docs/plans/013-intraday-eod.md#december-6-merge-verification) and
[Plan 027](docs/plans/027-concurrent-workers-and-writer-batching.md#december-6-ingestor-concurrency-baseline).

## 2026-12-06 - Specify P13-I1 daily/EOD timing

Plan 029 uses execution JSONB for optional worker timing and Platform-owned
receipt/application timestamps. The current `startedAt` serves compatibility
until the planned P13-I1.d reader/writer cutover and forward column drop.
The scoped inventory and verification passed 6/6 checks, including five
isolated PostgreSQL cases. The P13-I1.a design checkpoint is closed. P13-I1
remains pending, with P13-I1.b implementation next.
[Timing design](docs/plans/029-operator-trust-console.md#p13-i1-timing-metadata-design).

## 2026-12-05 - Reconcile Track B and operator verification

The disposable Compose rerun passed sync through READY, pinned HTTP queries
through Query Service and Console, and failure recovery using images bound to
the build-input fingerprint. The local follow-up passed 7/7 checks and closed
the measured Platform and Query coverage gaps. P5-I4 awaits full gate
reconciliation and owner review. Plan 029 records the P13-I1 timing sources and
baseline requirements. P8-I1 passed 52 focused tests with attributable coverage
for four checked classes and still awaits wider acceptance, Telegram test-chat
evidence and exact-head CI.

## 2026-12-04 - Diagnose Track B Compose business verification

An isolated P5-I4 Symbols request reached Platform through Console but stalled
at the outbox. Platform's custom Kafka clients were using localhost. Compose now
supplies the internal broker to both Platform Kafka configurations. The first
Parquet query also exposed a missing DuckDB extension in the Query Service image;
the image now installs and validates the signed extension at build time rather
than needing runtime internet access. The retained stack was not recreated or
reconfigured. See [Plan 007](docs/plans/007-portable-docker-deployment.md#track-b-single-host-docker)
for local evidence and the remaining gates. P5-I4 remains verification pending.

## 2026-12-02 - Add container resources and group lag to Omni Local

The local dashboard adds Docker CPU and memory by Compose service and running
container, plus Kafka committed-offset backlog summed by consumer group.
The approved Telegraf collector reads the Docker Stats API and exposes metrics
inside the existing Omni network.

## 2026-12-02 - Use the existing Omni Compose project

The root Compose entrypoint combines the application images and local monitoring
with the existing `omni` infrastructure. Platform defaults to Flyway and job
definition seeding disabled for retained adoption. Query Service uses the
existing local SQLite directory. The earlier isolated Compose runs remain
historical verification. See [Track B adoption](docs/plans/007-portable-docker-deployment.md#track-b-single-host-docker).

## 2026-12-02 - Enable local metrics in the portable stack

Portable Compose starts Grafana, Prometheus and Kafka Exporter by default.
Grafana is bound to loopback and provisions the Omni Local dashboard for Kafka
consumer lag and Platform HTTP/JVM metrics. The core services start independently
of the monitoring services. See [Local monitoring](docs/plans/007-portable-docker-deployment.md#local-monitoring).

## 2026-12-01 - Package the Track B single-host Docker stack

P5-I4 adds a standalone Compose stack for Platform, Analyzer, Ingestor, Query
Service, Console, PostgreSQL, Kafka and MinIO. Runtime images package the shared
configuration and migrations and avoid source bind mounts. Console exposes the
two HTTP APIs through loopback, and the four stateful components use
project-scoped volumes. MinIO builds from a fixed upstream source release.
Compose configuration, six image builds, service health, Console API routes,
and state preservation after container recreation passed in an isolated local
project. The separate Platform integration run passed 14 tests with the
Track B MinIO image. P5-I4 remains verification pending for a bounded
sync-to-READY and data query through Compose.
See [Track B](docs/plans/007-portable-docker-deployment.md#track-b-single-host-docker).

## 2026-11-24 - Group backfill dates in day/month/year format

The Console backfill form groups From/To dates in one Date range box. Text entry
and calendar selection display dd/mm/yyyy; API dates remain ISO YYYY-MM-DD.
Strict real-calendar validation, Vietnam-day limits, range ordering and the
366-day bound remain enforced before submission. The compound field stacks on
narrow screens and retains native calendar controls and accessible endpoint labels.

## 2026-11-24 - Complete I10 and make verifier ID optional

The owner explicitly reviewed the passing I10 gate and approved removing mandatory
verifier ID. `check_result.py attest` now accepts no `--verified-by`, omits absent
attribution and validates legacy named attestations. Explicit I-VERIFIED, passing
checks and exact summary/required-manifest binding remain mandatory. The change
passes 58 tools tests, including tampered evidence and compatibility cases.

The [completed I10 gate](docs/reference/019-i10-review-20261111.md#november-24-owner-verified-completion)
is PASS 28/28 with owner_verified attestation. Registry, Plan 030, roadmap and
current guides record completion of the approved PostgreSQL-only session scope.
Historical evidence keeps its dates. TD-020/TD-018, Intraday, tracing, durable
worker recovery and P12 remain deferred; no CI, deployment, Git publication or
additional retained operation is claimed.

## 2026-11-24 - Assemble the I10 parent verification package

The [parent review package](docs/reference/019-i10-review-20261111.md#november-24-parent-verification-and-owner-review-package)
consolidates P14-I10 checks, fresh graph impact, attributable coverage and dated
retained maintenance/recovery evidence. Fresh suites pass Analyzer 273, Query 59,
py-common 553, Console 135 and Kafka recovery 5/5; contracts, Console lint/types
and Ingestor 141/lint pass. HTTP/pagination regression tests bring VND client
coverage to 100% lines/branches. Shared fixtures now observe enrolled terminal
publication correctly and keep Query/version safety assertions under PostgreSQL.

The parent recorder supplies the final gate result. Owner review/identity remains
required before attestation or I10 completion. The plan standard now follows the
owner-approved AGENTS verification policy. No retained trigger/migration, CI,
deployment, schedule, watchdog or Git publication is performed by this package.

## 2026-11-24 - Continue I10 coverage and cold-start verification

Fresh Platform coverage passes 992 cases (979 executed, 13 opt-in skips), closing
the WorkExpansion and SchedulerOutboxService component coverage gaps. Ingestor
passes 134 tests and lint. Its Symbols handler now accepts an absent prior Parquet
snapshot on first sync while preserving storage failures and all-pages persistence
before consumer publication. Nx invokes pytest through Python's module entrypoint
to avoid a blocked Windows launcher without changing App Control policy.

PostgreSQL-only cross-service fixtures pass opt-in E2E 14/14 without skips,
including prior READY preservation on provider failure and real Query/lineage.
Platform/Console builds pass; scoped gate P14-I10-coverage-20261124 is PASS 10/10.
[Current evidence and limits](docs/reference/019-i10-review-20261111.md#november-24-verification-continuation)
keep I10 in_progress. No retained business jobs, schedules, deployment or owner
attestation are activated by these local checks.

## 2026-11-24 - Allow necessary verification within authorized work

AGENTS.md now permits necessary scoped build/test/coverage/lint/format/document
and isolated integration/E2E checks without separate command-list approval.
Worker guidance, shared skills and the development tooling guide follow the same
policy. Explicit read-only/no-test/manual limits still apply; formatting preserves
unrelated dirty files. Retained-data destruction/migrations, business-job triggers,
runtime activation, deployment and Git publication remain separately authorized.
Verification permission is not owner attestation. The old verification-approval-gate
anchor remains available for existing links. No runtime or acceptance result is
changed by this policy update.

## 2026-11-23 - Reconcile I10 acceptance and prepare coverage closure

[Current session acceptance](docs/reference/019-i10-review-20261111.md#november-23-session-acceptance-reconciliation)
consolidates the PostgreSQL-reader criterion from existing cutover/reader/repair,
2,748-container baseline and successful BANKS evidence. A fresh read-only snapshot
has zero DB unfinished/stale work, Kafka known/unknown lag and active consumers;
readiness counters remain V27 / 2,748 heads / 1,950 proofs / revision 5,304.
Five WorkExpansion and seven SchedulerOutboxService safety tests are added without
production changes. Tests/coverage/format are not run pending command approval;
the prior selected-suite coverage is insufficient for complete component claims.
Final coverage/matrix, complete verification manifest and owner review remain open.
Graph MCP is unavailable; stale read-only graph cache plus source tracing is
navigation evidence only. I10 remains in_progress; no job, schedule, watchdog,
deployment, owner attestation or increment completion is activated by this slice.

## 2026-11-20 - Complete retained physical storage baselines

The failed BANKS request exposed the remaining pilot-only baseline scope. Fresh
MinIO inventory found 2,748 EOD/Indicators/Signals containers, beyond the earlier
59-partition PostgreSQL catalog. Owner-approved maintenance pinned all 2,745
missing baselines and verified 2,748/2,748 exact bytes/versions. Canonical bytes,
all 1,614 current proofs and 2,953 completion contracts remain unchanged; protected
table changes are limited to heads and revision. Unregistered history remains
unproven. Backups and old versions remain. The finite baseline host exited, with
zero legacy discovery reads and no business dispatch. See the
[runtime checkpoint](docs/reference/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance).
The [original BANKS scope recovery](docs/reference/020-i10-postgres-only-cutover.md#november-20-original-banks-request-recovery)
also passes: 22 symbol-scoped requests, 355/355 unique attempts SUCCESS, three
shared Symbols upstream attempts, 352 analytical proofs and preserved out-of-scope
rows in all 44 affected containers. The original FAILED request remains immutable.
ABB/BVB/HDB were excluded after automatic review rejected the 48-node expansion
without explicit approval. Final DB unfinished/stale and Kafka known/unknown lag
are zero; owned services exited. Provider Symbols count warnings remain.
I10 remains in_progress; continuous rollout/recovery and the 12-hour schedule
remain deferred. Physical maintenance and business replay have separate evidence.

## 2026-11-19 - Select backfill sectors from the active catalog

Console replaces free-text sector codes with a multi-select dropdown and defaults
sector level to 2 (Recommended). Platform adds read-only GET
/api/v1/jobs/backfills/sectors with a default level of 2; active symbol membership
provides codes and existing ICB rows enrich names. Empty/error catalogs remain
unavailable for analytical submission; changing level clears selection and stale
responses are ignored. Symbols exchange scope and POST admission remain unchanged.
No schema, Kafka, storage, schedule or deployment change is introduced.
BACKFILL-SECTORS-20261119 passes 5/5: Platform 220 tests, Console 135 tests,
Console typecheck/lint and changed-file format. The sector GET reaches 100%
line/branch coverage. No numeric frontend coverage or live deployment is claimed;
this follow-up remains separate from the earlier policy gate.

## 2026-11-19 - Simplify backfill policy and share compatible work automatically

Backfill HTTP/Console now uses dataPolicy=PREFER_EXISTING (default) or REFRESH;
rerun/force request fields are rejected. Compatible in-flight graph attempts share
across requests. A later REFRESH may strengthen EOD only before any dispatch
claim/evidence; otherwise new EOD/downstream attempts preserve frozen lineage.
Sealed outbox intent remains unchanged; a durable parent overlay is bound during
publish/replay. Symbols sharing is independent of the EOD-only cache policy.
Read compatibility for previously emitted worker commands remains unchanged.
See [policy and regression inventory](docs/reference/013-backfill-attempt-and-data-policy.md).
Focused local gate BACKFILL-POLICY-20261119 passes 6/6: Platform 211 tests,
Console 126 tests with typecheck/lint, Ingestor 132 tests and changed-file format.
Policy promotion has 100% line/branch coverage; binding has 96%/86.67%. Full shared
component coverage and worker E2E remain open; see the linked coverage inventory.
No live runtime action, deployment or increment completion is claimed.

## 2026-11-18 - Add a bounded current Symbols goal

Goal discovery and POST /api/v1/jobs/backfills now support SYNC_SYMBOLS for one
configured exchange (HOSE, HNX or UPCOM), without sector/symbol selectors or
historical dates. Omitted dates resolve to today's Vietnam snapshot. Existing
Indicators/Signals contracts remain compatible. Console shows the exchange scope
and submits the same authenticated, idempotent request; generic trigger routes
remain retired. See the [Symbols request](docs/reference/009-indicators-backfill.md#current-symbols-snapshot-goal---november-18).

Admission uses normal graph locks, frozen exchange membership, claims and outbox.
It supports empty-catalog bootstrap and retains scope-bound idempotency; no
analytical Symbols READY is invented. The existing analytical-writer drain guard
still protects Indicators/Signals and does not block the Symbols-only goal.
No actual job, schedule, retained data repair or deployment was activated.
Verification: SYMBOLS-GOAL-20261118 PASS 5/5; 185 focused Platform tests and 127
Console tests pass, with Console typecheck/lint and changed-file format passing.
Platform controller coverage is 113/113 lines and 79/82 branches; graph request
service coverage is 445/454 lines and 210/244 branches in the executed focused suite.

## 2026-11-18 - Persist symbol upserts before projecting Platform metadata

Symbol sync now collects and validates all VNDirect pages, upserts complete row
attributes into the exchange Parquet by (exchange, code), then reads back and
checks persisted content before publishing symbol/sector batches. Prior symbols
and non-null fields absent from the provider response are retained. Failed pages
or read-back prevent publication; provider count mismatches remain explicit
warnings with fetched/persisted counts. This does not certify provider completeness.

Platform no longer calls deactivateMissing for symbol-upsert batches. Missing
codes are not delisting evidence; prepared membership and legacy child completion
behavior are preserved. Existing topic/payload fields and storage paths remain
compatible. Restoring existing inactive symbols requires a separately controlled
sync/repair; this source change did not mutate retained Parquet or PostgreSQL.

Local verification: Ingestor 132 tests and four focused Platform
SymbolUpsertConsumer tests pass. Scoped Python formatting passes. Full-project
Ruff check passes, but format-check still fails on the pre-existing
tests/test_kafka_consumer.py outside the currently approved formatting scope.
The final recorder SYMBOLS-PARQUET-UPSERT-20261118-final therefore remains FAIL;
passing tests do not imply a passing complete gate.
The earlier I10 checkpoint was committed separately as 6c59b88; I10 completion
status is unchanged. No live provider sync, deployment or push was performed.

## 2026-11-18 - Defer continuous operations for session-based I10

The owner currently runs Omni by session. [TD-020](docs/technical-debt/020-session-runtime-operations.md)
records fleet-wide continuous rollout/recovery qualification and 12-hour
reconciliation activation as deferred, nonblocking for current I10 acceptance.
Affected-scope pinning, exact PostgreSQL proofs/bytes, matched services, ownership,
READY-last and bounded recovery remain required. The schedule stays disabled;
no automatic startup catch-up or new trigger is introduced.

The [56-partition checklist](docs/reference/020-i10-postgres-only-cutover.md#remaining-56-partitions---bounded-work-checklist)
separates batch inventory, drain/backup, validation, fenced pinning and per-scope
reader/backfill acceptance. It authorizes no additional data mutation. I10 remains
in_progress. Documentation-only update; no tests, format, migration, deployment,
runtime activation or new live inventory scan was run for this amendment.

## 2026-11-18 - Complete bounded retained I10 Signals and repair evidence

The approved HOSE Symbols prerequisite and MBB-only Signals request completed
through the normal dispatcher/workers. All four members succeeded. The returned
309-symbol snapshot is fully applied; its prior expected-count warning of 336
remains and does not establish provider completeness. Existing EOD was reused.

Actual retained Query and frozen-input readers pass without discovery JSON;
read-only reconciliation matches 59/59 partitions. Three canonical accepted-byte
repair rehearsals retain previous versions and all 37 public-table row digests.
API outage fails closed. Evidence and verification boundaries are in the
[retained checkpoint](docs/reference/020-i10-postgres-only-cutover.md#november-18-retained-signals-and-readerrepair-checkpoint).
I10 remains in_progress: 56 partitions are unpinned, global rollout/recovery,
12-hour schedule activation and owner review remain open. Earlier dated pending
approval/no-dispatch notes remain historical; no commit, deployment or attestation
is claimed.

## 2026-11-17 - Verify I10 Signals and repair without legacy JSON

The focused PostgreSQL-only I10 E2E passes: actual Kafka completion/worker flow,
authenticated backfill, versioned Signals, Query and drained canonical repair run
against disposable PostgreSQL/MinIO. Two registered rows are validated separately
from 181 preserved container rows; three accepted partitions remain readable after
repair, with registration/READY/head history retained and global JSON absent.
Recorder P14-I10-pg-e2e-20261117 passes 2/2.

Fresh retained reads still find V27/three heads/revision 2188 and no unfinished
DB work or Kafka lag. Owner-approved optional symbolKey now narrows sector/date
backfill to one active symbol, preserving sector-wide compatibility, scope-bound
idempotency and complete declared membership. Its 4/4 gate includes 929 Platform
tests (916 passed/13 skipped), narrowed real E2E and build.

The retained read-only preview matches the three existing MBB work IDs, but also
requires SYNC_SYMBOLS HOSE outside the approved three outputs. Its exact existing
object was backed up; the prerequisite scope awaits owner approval. No retained
dispatch, provider refresh, scope widening or increment completion occurred.
See [evidence and remaining gates](docs/reference/020-i10-postgres-only-cutover.md#november-17-postgresql-only-e2e-and-retained-scope).

## 2026-11-16 - Add Modulith JPA schema and retire active legacy JSON

Owner-approved V27 supplies the existing Modulith active/archive JPA tables with
TEXT serialized events. Strict startup/restart, entity persistence and rollback
regressions pass. All runtime factories require PostgreSQL readiness: Python
rejects manifest/shadow and Platform rejects disabling its PostgreSQL reader.
Analyzer always wires PostgreSQL reconciliation. Missing/corrupt JSON and API-error
tests prove no fallback. Low-level legacy classes remain for historical direct fixtures.

After a fresh DB backup, full Platform applied V27 through Flyway with strict JPA
and its complete runtime classpath, while business scheduling/listeners were off.
The exact \_metadata/metadata.json key was backed up and hidden by a versioned
delete marker; old versions remain. PostgreSQL readers and actual Query/DuckDB
read 27 EOD, 27 Indicators and 216 Signals registered rows after removal; retained
frozen inputs and API-outage failure also pass, with zero legacy reads.
Contracts/proofs/heads/revision remain 2598/1598/3/2188. No Signals dispatch,
provider request, watchdog or global worker rollout occurred. I10 stays in_progress;
see [source, evidence and remaining gates](docs/reference/020-i10-postgres-only-cutover.md).
The bounded follow-up gate passes 9/9; 56 of 59 PostgreSQL READY partitions remain
outside the three-partition physical pilot. Intraday confirmation is unavailable
without PostgreSQL registration support and does not read its legacy JSON pointers.

## 2026-11-16 - Pin retained I10 pilot and stop on legacy parity

Owner-approved maintenance backed up PostgreSQL and three pilot objects, restored
the DB backup in isolated infrastructure, matched all 26 Flyway checksums and
validated 270 registered work proofs. Existing authenticated fenced APIs pinned
EOD HOSE/MBB, Indicators AD_CLOSE/1D/HOSE/MBB and Signals ICHIMOKU_V1/1D/HOSE.
Storage heads changed 0 -> 3 and readiness revision 2185 -> 2188; immutable
read-back and retained older versions pass. Row digests of 33/35 tables remain
unchanged; only storage heads/revision differ. Logical contracts, proofs, execution
states, discovery bytes and READY history are preserved.

Scoped shadow parity fails because all three legacy manifest versions from
November 4 differ from canonical bytes already present before maintenance.
No metadata rewrite, authority change, Signals dispatch or retained rollback
rehearsal follows this failed gate. An additional strict full-Platform JPA
validation finds absent event_publication; the successful API-only JDBC host is
not full runtime acceptance. Owned host/restore infrastructure is stopped/removed;
backups and retained pins remain. I10 stays in_progress. See
[exact mechanism, evidence and remaining gates](docs/reference/019-i10-review-20261111.md#november-16-approved-retained-pilot).

## 2026-11-16 - Review staged I10 changes against current main

Freshly fetched origin/main and the main checkout both resolve to 6604726.
Review preserves the existing 42-file staged change set. Fix Dataset Explorer's
All option being treated as an empty physical partition value; clearing the filter
now retains catalog controls and permits another selection. A focused regression
is included in the passing 126-case Console suite; lint, typecheck and build pass.
No numeric Console coverage or browser flow is claimed.

Scoped recorder P14-I10-review-20261116 passes 8/8: Platform coverage (913 cases,
900 passed/13 opt-in skips, zero failures/errors), real worker-chain integration
(14 passed, zero skips), Platform build, Console test/lint/typecheck/build and
changed-file format. The changed backfill controller has 100% line/branch coverage;
current safety-component attribution is recorded in the linked review.

[Fresh retained observations and impact/gate reconciliation](docs/reference/019-i10-review-20261111.md#november-16-main-reconciliation-and-fresh-preflight)
record successful V26 history, versioning Enabled and no PENDING/RUNNING executions.
Storage heads and immutable READY history remain empty; observed schema/versioning
do not prove retained pinning/parity/cutover. No retained mutation, service restart,
dispatch, owner attestation, commit or deployment is performed by this review.
P14-I10 remains in_progress with the existing three operational criteria open.

## 2026-11-15 - Align remaining Console views with I10 evidence

Restore view/request selection through URL query parameters and browser history;
empty metadata cannot override explicit navigation. Replace JSON-only provenance
with readable attempt/input/owner/upstream tables and keep raw evidence under
Advanced. Jobs links to bounded work requests and no longer implies active means
scheduled. Dataset Explorer displays full version/source/input lineage, loads
later catalog pages and rejects overlapping observations; changed selections
clear stale previews. SQL Console shows full accepted query versions. Backfill
503 errors retain the backend reason and unchanged-request retry guidance.

Freshness keeps its 48-hour threshold but considers every returned dataset,
including invalid/future/missing timestamp and unavailable sources. A fresh latest
partition cannot hide other stale sources or imply exact work READY.

Console-only source changes reuse current Platform/Query read contracts and the
existing bounded backfill POST. Platform, Analyzer, Ingestor, Query Service,
shared libraries/protobuf, Kafka, persistence, object paths, runtime configuration,
security and deployment boundaries are unchanged. Existing service/API/flow guides
retain ownership; Console and polling guidance are updated. Architecture, ADR,
data, governance, index and agent-policy contracts need no revision; registry/I10
status remains in_progress. No new sector lookup/capability API, generic manual
trigger, reconciliation action, tracing or watchdog activation is introduced.

Approved Console unit/component tests pass 125/125 cases in 17 files; lint and
typecheck pass. An earlier typecheck rejected an incomplete QueryStatus fixture;
the fixture now includes required timestamps/truncation and checks pass. No
numeric coverage, browser/live backend, provider, retained cutover or deployment
evidence is claimed. Approved production build passes through the existing Console
Nx target. Graph impact/change detection remains stale and is navigation only;
the scoped static documentation audit reconciles routes, DTOs, evidence wording
and relative links without claiming whole-repository synchronization.

| Changed UI criterion                                                              | Executed test source                                           |
| --------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| Request URL/history, explicit navigation versus empty catalog                     | App.test.tsx: 9 cases including existing shell checks          |
| Readable frozen inputs, owner/upstream navigation, truncation and stale reads     | WorkProvenance.test.tsx: 4 cases                               |
| Catalog pages/version/lineage, overlapping pages, stale dataset/preview responses | DatasetExplorer.test.tsx: 6 cases; catalogApi.test.ts: 2 cases |
| Per-dataset freshness, missing/invalid/future timestamps, display bounds, errors  | DataFreshnessBanner.test.tsx: 7 cases                          |
| Read-only job catalog link and state wording                                      | JobsPanel.test.tsx: 7 cases including existing reads           |
| Selected and accepted query version semantics                                     | SqlConsole.test.tsx: 2 cases                                   |

## 2026-11-15 - Add request detail and exact-attempt output evidence to Console

Open read-only request detail from the list or backfill acceptance. Show target
and upstream members, execution/outbox state and review flags separately from
root closure and member settlement. Client paging limits rendering to 50 rows;
the existing detail endpoint still returns the full member/graph response.
Selected-member output evidence separates current work coverage from retained
proof for the exact selected attempt. A newer current proof cannot turn a failed
attempt into SUCCESS or substitute for missing selected-attempt evidence.

One frontend adapter normalizes mixed response keys, enforces requested identity
and exposes logical proof/version/frozen lineage without physical coordinates or
credentials. Existing Platform reads and private operator auth are reused; no
backend, Kafka, database, storage, shared contract, runtime flag or deployment
change. Analyzer, Ingestor, Query Service and Jobs catalog behavior are unchanged.
Console/API/flow guidance is updated; architecture, ADR, data, index, registry and
agent-policy contracts need no revision. I10 remains in_progress. Approved Console
Nx typecheck, lint, test and build pass; Vitest passes 96/96 cases across 13 files.
The first run passed 95/96 because a status assertion also counted a filter option;
the corrected assertion separately checks request and member state. Browser and
backend integration remain unexecuted. The earlier 71-test Console result remains
a prior-revision checkpoint. No numeric coverage, live rollout or I10 completion.

## 2026-11-15 - Add bounded backfill creation and request polling to Console

Work Operations now includes backend-discovered goals/targets, sector/date input,
and Default/Recalculate/Refresh policies for the existing bounded backfill API.
Preserve the idempotency key when retrying an unchanged request after uncertain
delivery. Accepted work refreshes the Active request page. A separate request list
shows per-request/per-job member states, settlement, failure and unknown record
counts, polls only the first Active page and preserves cursor/observation values
on pagination. Snapshot and publication diagnostics remain read-only; replace the
old minimal snapshot request table with the dedicated list.

Separate form/list components share DTOs, API calls and existing panel styles;
component, API boundary and acceptance-to-list wiring test sources are included.
Console README and API references describe source behavior. Console is the only
runtime source owner changed in this UI update: Platform endpoints, Analyzer,
Ingestor, Query Service, shared contracts/libraries, Kafka, persistence, storage
paths, runtime flags and deployment/authentication boundary are unchanged. No
architecture, ADR, data, index, registry or agent-policy revision is required;
I10 remains in_progress and full request-detail/output UI stays outside scope.
Owner-approved `omni-console:typecheck`, `omni-console:lint`, `omni-console:test`
and `omni-console:build` all pass through Nx. Vitest passes 71/71 cases across 10
files, including 21 backfill-form, 10 request-list, five API-boundary and seven
Work Operations cases. No numeric coverage, browser flow, backend integration,
live request, deployment or I10 completion is established by these Console checks.

## 2026-11-15 - Discover eligible backfill goals and remove obsolete trigger POST

Remove POST `/api/v1/jobs/definitions/{definitionId}/triggers`; authenticated
requests now have no mapping (404). Keep the legacy GET audit route deferred (410).
Add authenticated GET `/api/v1/jobs/backfills/goals`, returning supported goals
with active canonical target definition IDs/titles. Discovery and creation share
the allow-list and eligibility filter; cron enablement is not required and POST
still revalidates admission. See [API details](docs/reference/009-indicators-backfill.md#goal-discovery).

Platform controllers, controller tests and the disposable PostgreSQL startup HTTP
test are updated. No Console caller of the removed route was found. Analyzer,
Ingestor, Query Service, shared libraries/protobuf, persistence, configuration,
storage paths and worker/READY behavior have no change. Existing private operator
authentication and deployment boundary are retained. Flow/API/TD-017 guidance is
updated; architecture, ADR, data, deployment, indexes and agent policy need no
contract or ownership revision. Plan 030/I10 acceptance and registry status remain
unchanged. Tests, build and format are not run for this change; source presence
does not establish deployed behavior or I10 completion.

## 2026-11-15 - Format the full workspace by default

`nx run omni:format` now includes unchanged tracked files by default, preventing
committed formatting violations from being skipped on a clean worktree. Keep
`--all` compatible and offer `--changed` / `--all=false` for the previous scope.
Retain agent-directory exclusions and explicitly exclude generated contracts,
build artifacts and local caches in `.prettierignore` before language routing.
This changes local formatting selection, not application behavior or CI quality
requirements. Regression tests were added; execution is recorded separately.

## 2026-11-14 - Pin Python CI jobs to a compatible Ubuntu image

Pin the affected/tooling, contracts and reusable Python jobs to Ubuntu 24.04.
The exact Python 3.14.5 setup-python build is unavailable for Ubuntu 26.04 as
`ubuntu-latest` migrates. Keep Python, dependency locks, job selection and quality
gates unchanged. Source inspection and upstream build-manifest evidence only;
no hosted rerun or local verification was performed for this fix. See the
[CI environment notes](docs/development/004-ci-quality-gate.md#python-runner-compatibility---2026-11-14).

## 2026-11-14 - Record historical recalculation debt and cover tooling formatting

Record [TD-019](docs/technical-debt/019-historical-recalculation-and-outcome-invalidation.md):
historical corrections do not automatically propagate to later calculations, and
signal reruns retain populated outcomes. No runtime repair or I10 closure is implied.

Route root Python tools through the workspace formatter with the existing Ruff
installation and an explicit 88-column policy. Keep application lint policies and
runtime behavior unchanged; regression-test source does not establish execution.

Executed `nx run omni:format` for changed files and `nx run omni:tools-format` for
all 12 tracked Python tooling files: both succeeded, with 10 Python files
reformatted and two unchanged. No service test, lint, build, provider replay or
database verification is claimed. The format regression suite awaits approval.

## 2026-11-12 - Record completion delivery and storage commit debt

Record two operational boundaries in [TD-018](docs/technical-debt/018-execution-watchdog-observation.md#completion-delivery-and-storage-commit-boundaries):
worker Kafka ACK precedes Platform DB consumption/commit, and Parquet writes can
exist without committed registration/READY. Track diagnostic and recovery follow-up
without changing I10 acceptance, enabling watchdogs or authorizing retries/cleanup.
Documentation only; no tests or runtime changes.

## 2026-11-12 - Reconcile I10 acceptance against executed evidence

Close seven Plan 030 criteria using the existing source/test/coverage evidence and
passing recorded gates. Keep three operational/full-acceptance criteria open:
all-reader PostgreSQL cutover, quiesced 12-hour reconciliation, and complete retained
rollout/recovery plus owner review. No new tests or runtime mutations are inferred.
See [criterion matrix](docs/reference/019-i10-review-20261111.md#acceptance-criterion-reconciliation).

## 2026-11-11 - I10 acceptance review and Query shutdown audit safety

Complete the missing local build/Console/format checks and add Query discovery,
security and terminal-audit regression coverage. Query graceful shutdown now waits
for an already started terminal DB commit and its audit. Review also identifies
frozen upstream proof availability under a concurrent refresh; owner-approved
V26 READY history and exact-attempt API reads now correct this path. Read-only retained preflight finds V25,
bucket versioning unset and no retained parity/cutover evidence. I10 remains
in_progress. See [review, source/test matrix and current gates](docs/reference/019-i10-review-20261111.md).

Final local recorder gate passes 14/14. Platform has 911 cases, zero failures and
13 skips; Query 59 and Console 34 pass. Real worker-chain passes 14/14, including
old frozen proof/Parquet reads after refresh; Kafka recovery, sharing and overlap
pass. V26 executes successfully on the retained local schema inside a rolled-back
transaction, leaving Flyway at V25. No retained installation or reader activation.

Follow-up disposable integration also passes 14/14 without skips: stop owned
workers, restore three canonical partitions from accepted immutable versions,
preserve registration/READY history and Query results, and reject a CANONICAL
writer downgrade with HTTP 503. This keeps PostgreSQL authority; retained parity,
coordinated cutover/rollback and owner acceptance remain open.

## 2026-11-11 - Audit terminal versioned completion without blocking Kafka

After server identity/declaration validation under the execution lock, keep terminal
VERSIONED execution/READY immutable. Identical successful output replay is a no-op;
conflicting SUCCESS or late FAILED completion is stored in bounded immutable audit
before ACK. Audit DB failure still retries. Add the audit to V26 source with owner
approval after local Flyway history confirmed V25. Existing applied schemas were
not changed. See [policy and verification](docs/reference/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11).

Local regression: worker-chain E2E 14/14; Platform coverage 907 cases, zero failures,
13 skips. Completion store coverage is 96.88% line / 88.46% branch. No retained
migration, runtime activation, commit or complete I10 acceptance is inferred.

## 2026-11-11 - Defer automatic execution expiry during observation

Set APP_OUTPUT_REGISTRATION_WATCHDOG_ENABLED=false explicitly in local and environment
examples, retaining the default-off source implementation. Move automatic-expiry
acceptance from current I10 scope to owner-deferred [TD-018](docs/technical-debt/018-execution-watchdog-observation.md).
Observe real requests before deciding on reactivation; missing completions may need
manual investigation. The legacy Metadata full-scan duration is accepted outside
this PostgreSQL-readiness observation path. Completion/READY and late-evidence
correctness remain required. Static inspection only; no tests, restart or DB mutation.

## 2026-11-10 - Raise the Python consumer poll interval to 15 minutes

Pass validated KafkaSettings.max_poll_interval_ms to both factory subscription
paths, defaulting to 900000 ms with process-wide KAFKA_MAX_POLL_INTERVAL_MS override.
Live historical duration review supports the larger window for ordinary jobs but
identifies a ~54-minute Metadata scan as an unresolved exception. Sequential handling,
heartbeat/session limits and Platform watchdog are unchanged. No services restarted.
See [scope and timing evidence](docs/reference/018-i10-worker-completion.md#consumer-poll-window).

## 2026-11-10 - Combine I10 terminal status and output evidence

New enrolled commands stage registration locally and send one completion envelope.
Platform commits registration/status/eligible READY together; RUNNING and old queued
commands retain compatibility. Preserve structured server-owned completion metadata
across status updates. Local verification and remaining blockers are recorded in
[the protocol handoff](docs/reference/018-i10-worker-completion.md); no live activation.

## 2026-11-10 - Validate scoped I10 shadow reads and physical baselines

Fix shadow-mode enrolled input routing to the frozen PostgreSQL reader. Analyzer
and Query share their Parquet validator with shadow comparison, which checks exact
registered rows and lineage while retaining manifest catalog authority. Disposable
physical-baseline-to-Signals E2E passes; it does not prove retained-inventory parity.
The late-registration partition blocker keeps I10 in_progress. See
[source-bound results and remaining gates](docs/reference/016-i10-signals-backfill-closure.md).

## 2026-11-09 - Add opt-in physical versions for I10 writers/readers

Owner approved immutable backend coordinates at current logical keys. Add V26,
frozen claim-time merge bases, exact-version write/read-back, monotonic physical
heads and a fenced historical physical-pin API/helper. Logically identical replay
retains first physical evidence; logical conflicts remain rejected. Legacy timeout
ownership stays blocked; only two versioned contracts permit safe replacement.
Verification is in progress in [the storage runbook](docs/reference/017-i10-versioned-storage.md)
and [Signals evidence](docs/reference/016-i10-signals-backfill-closure.md).
No retained migration, bucket configuration or reader activation was performed.

## 2026-11-09 - Extend enrolled backfill through Signals

Accept SYNC_SIGNALS with optional canonical targetDefinitionId for strategy selection;
reject ambiguous selection and unsupported ancestor output protocols before durable
acceptance. Signals goals also drain legacy signal-history writers. Apply the existing
write-generation barrier to scoped enrolled work even when global enrollment is off.
Trend Momentum/Ichimoku worker-chain regressions pass; expanded range/retry/failure
checks and full closure evidence are tracked in the
[Signals handoff](docs/reference/016-i10-signals-backfill-closure.md).
No global cutover, live migration, provider run or I10 completion is claimed.

## 2026-11-08 - Discover active and historical atomic requests for polling

Add the authenticated read-only request list with camelCase summaries, per-job
status counts, elapsed time and bounded cursor pagination. Reuse existing tables;
no graph payloads, new UI, execution mutations or schema migration are included.
Owner-approved selected checks pass 100/100; polling query coverage is 94.23%
line/97.30% branch. No full-I10 coverage or live cutover is claimed.
[API contract](docs/reference/014-atomic-request-polling.md) and
[I10 review](docs/reference/015-i10-review-20261108.md) retain the existing open
coverage, writer-safety and coordinated-cutover gates.

## 2026-11-08 - Aggregate graph request target counters

Root execution finalization sums recordsSynced/recordsSkipped from target members
only, excluding EOD/Symbols ancestors. A missing target counter preserves null for
that counter; known zero remains zero. Closed requests are not rewritten.
Selected disposable PostgreSQL regression passes 70/70 cases, including the two
new target-counter cases; no live history update or deployment was performed.
See [counter semantics](docs/reference/009-indicators-backfill.md#root-execution-counters).

## 2026-11-07 - Index graph candidates within existing safety bounds

Avoid repeated full-universe upstream scans during Indicators graph expansion.
Index producer membership by key/exchange and cache sector membership selections;
retain date/strategy/identity checks, definition bindings and all existing limits.
Local regression: 16 graph tests and 68 PostgreSQL request tests pass. The new
lookup helper has 71.88% branch coverage; full attributable coverage remains open.
See [scope and local regression manifest](docs/reference/013-backfill-attempt-and-data-policy.md#bounded-graph-candidate-lookup).
No live activation, deployment or I10 completion is claimed.

## 2026-11-07 - Execute backfill policy and closed-owner regression checks

Owner-authorized selected checks pass: PostgreSQL/API/expansion 98 cases,
Ingestor policy 40 cases, real-worker Kafka/Parquet/READY integration 8 cases
(six new policy scenarios plus two existing flows). Covered Parquet days are reused
without PostgreSQL READY; force fetches corrected rows and cannot fall back to
cached rows on provider failure/missing dates. Tests use disposable infrastructure
and an isolated Gradle build directory. [Evidence and coverage limits](docs/reference/013-backfill-attempt-and-data-policy.md#actual-cross-service-policy-execution).
WorkExpansion class branch coverage remains 78.98%; no full-I10 acceptance,
real-provider, live cleanup, deployment or increment completion is claimed.

## 2026-11-07 - Separate backfill rerun from forced provider refresh

Add rerun=false and retain force=false defaults. Default shares compatible live
in-flight attempts; rerun creates new attempts while preferring covered EOD;
force implies rerun and fetches provider EOD before recalculating Indicators.
Explicit dataPolicy preserves old semantics for commands already queued without
it. Deploy matched Platform/Ingestor; no successful-attempt reuse or schema change.
See [policy matrix and local regression results](docs/reference/013-backfill-attempt-and-data-policy.md).
No live activation/provider calls or I10 completion are claimed.

## 2026-11-07 - Reconcile never-dispatched work after its last owner closes

Exclude ownerless attempts from reuse. The reconciler locks work slots and
settles only commands with no dispatch/worker/completion evidence; uncertain
delivery stays for review. Keep terminal request history and output proofs.
Add member executionStatus, current outputReady/readyOutputs and ownership-review
diagnostics. [Scope and focused PostgreSQL evidence](docs/reference/012-i10-closed-owner-reconciliation.md).
No live cleanup, deployment or I10 completion is claimed.

## 2026-11-07 - Package I10 as bounded delivery checkpoints

Separate backlog tooling, candidate-budget tuning, migration packaging,
dated/frozen-input guards, scoped Indicators backfill and documentation handoff.
The earlier runtime repair is retained as its own commit. The owner requested no
per-checkpoint verification rerun; earlier local results remain dated evidence.
The owner also reports blocked jobs after startup; those jobs have not been
diagnosed or changed in this delivery. I10 remains in_progress. See
[checkpoint scopes and remaining work](docs/reference/011-i10-delivery-checkpoints.md).

## 2026-11-07 - Accept current Symbols snapshots on weekends

Align shared Python validation with Platform's existing current-snapshot
expansion: SYNC_SYMBOLS, like SYNC_METADATA, may run on Saturday/Sunday while
historical EOD/Indicators retain weekday and exact-date guards. Reproduce both
weekend failures on the real Ingestor message model, then verify identity/target
guards remain enforced. Coverage passes: Ingestor 100, Analyzer 268, py-common
420 passed/5 skipped. Forced Kafka integration passed 2/2 after aligning the
fixture snapshot clock with HTTP acceptance; historical EOD fixtures remain dated.
No live replay, restart, migration or job reset was performed.
See [impact and integration evidence](docs/reference/009-indicators-backfill.md#current-symbols-snapshots-on-weekends---2026-11-07).

## 2026-11-06 - Keep healthy atomic branches dispatchable until request settlement

The owner chose to continue healthy work after a sibling failure. Keep requests
PREPARED until all members are terminal, then determine SUCCESS/FAILED. Prepare
children as PENDING; worker RUNNING receipts carry actual start timestamps.
Expose settlement counts and outbox status in request inspection. A snapshot
showed 160 unpublished members rejected by the failed owner predicate while
consumer lag was zero. Preserve terminal history, READY-last and terminal command
commit rules; no live reset/retry or concurrency activation is performed. See
[impact, protocol compatibility and checks](docs/reference/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

Approved local checks pass: Platform 744 passed/5 skipped, py-common 419 passed/5
skipped, Analyzer 268 passed, Ingestor 98 passed, paired worker/Kafka integration
2/2 passed. Named changed production components exceed 80% line/branch coverage.
This is local evidence; existing FAILED requests were not reopened or retried.

## 2026-11-06 - Fix atomic output merge with Parquet calendar dates

Reproduce the Indicators Timestamp/date exception using actual Parquet DATE
history. Sort merged atomic output using a normalized temporary date key while
preserving history values and the codec's DATE contract. Shared helper and
Indicators regressions now include real storage roundtrips. Approved coverage
reruns pass: py-common 403 passed/5 skipped; Analyzer 268 passed. No service restart,
live retry or job-state mutation was performed. See [cause, caller impact and
evidence](docs/reference/009-indicators-backfill.md#parquet-date-merge-correction---2026-11-06).

## 2026-11-06 - Local BANKS backfill operator package

Prepare ignored host-local backfill settings and a Postman collection/curl example
for BANKS, 2026-11-02 through 2026-11-06. Keep readiness credentials only in local
env files. Clarify fixed operator UUID fallback versus the required HTTP header.
No restart, migration, schedule mutation or backfill submission was performed.
See [local operator instructions](docs/reference/009-indicators-backfill.md#local-operator-package---2026-11-06).

## 2026-11-05 - Scoped Indicators sector/date backfill

Add a default-off authenticated backfill API and forward V25 request mode.
EOD/Indicators enroll and promote READY within the accepted backfill even when
realtime I10 flags are off. Force checks existing EOD day rows before fetching;
Indicators recalculate. Require paused/drained legacy writers and paired private
readers. [Scope, test matrix and rollout limits](docs/reference/009-indicators-backfill.md).
The separately authorized local backlog cleanup marked 1,360 unfinished legacy
executions FAILED and reset inactive Kafka groups to latest; follow-up counts
were zero unfinished executions and zero lag. No definitions were disabled, live
migrations applied, service flags activated or provider backfill run by this change.
Owner-approved local checks passed: Platform 741 passed/5 skipped; Analyzer 266;
Ingestor 96; py-common 399 passed/5 skipped; real-worker integration 2/2.
The named changed components meet 80% line/branch coverage; see the linked matrix.
This bounded result does not complete I10 or establish retained-environment rollout.

## 2026-11-05 - Retire the unused blocked-job tracker

Remove BlockedJobTracker, BlockedJobRepository and BlockedJob. V24 locks and drops
blocked_jobs only if it is empty; retained rows reject the migration without
deletion. V7 stays unchanged. Active WAITING/BLOCKED handling remains in the
scheduler outbox/execution path. Add empty/non-empty upgrade regressions.
The owner's local database was observed at V23 with zero tracker rows and no
inbound foreign keys; V24 was not applied to that database by this cleanup.

## 2026-11-05 - Remove the unused grpc-tools compiler dependency

Remove grpc-tools from npm dependencies and the lockfile. Retain the owner's Buf
configuration change to resolve the Java/Python built-in compiler from PATH.
Document the local/CI protoc prerequisite and matching compiler versions; npm
installation alone no longer claims to supply a compiler. Protobuf schemas,
generated output ownership and runtime service/Kafka contracts are unchanged.

## 2026-11-04 - Repair downstream admission and frozen-input reads

Require exact dated input partitions for Symbol Features, Sector Features and
Backtest, reject malformed enforced declarations, and reject missing enrollment
on frozen I10 predecessors. Add the two existing feature datasets to metadata
discovery with exact date coverage and explicit historical lineage limitations.
Signal evaluation validates approved signal/EOD rows once and preserves unrelated
history; Sector Wave consumes approved input versions. Cross-service integration
also exposed and corrected typed businessDate handling in scoped publication.
See [source/test matrix and unresolved gate](docs/reference/008-p14-i10-dispatch-guard.md).
I10 remains in_progress pending the complete gate, attributable coverage and cutover.

## 2026-11-04 - Split I10 migrations and reconcile the local V18 baseline

Split consolidated V19 into ordered V19-V23 registration, completion/timeout,
READY projection, historical baseline and work/row readiness stages. Preserve
final SQL semantics and use replaceable trigger-function declarations. Update
migration test expectations for five upgrades and latest version 23.
Remove two confirmed-empty leftover registration tables and their owned indexes/
triggers from the local V18 database with RESTRICT. Execute the five SQL files in
one transaction, check schema/retained counts, then roll back; the local DB remains
at V18. This is SQL evidence, not a Flyway/application/test-suite pass. See
[scope, results and unchanged gates](docs/reference/007-p14-i10-work-identity.md#migration-stages-and-local-v18-reconciliation--2026-11-04).

## 2026-11-04 - Full workspace formatting and current P14 flow

Run the repository-wide formatter and resolve remaining Python style findings
without changing execution contracts. Add the [P14 end-to-end flow](docs/flows/007-p14-end-to-end.md)
with existing ticket mapping, overview/sequence Mermaid, scoped registration,
READY/Query behavior, failure boundaries and deferred P12 writer TODOs. Correct
the Stock Sync and Indicator/Signal flow summaries to current canonical row-scope
semantics. Formatting results and static graph/documentation analysis are recorded
in the current handoff; they do not replace the earlier runtime regression gates.

## 2026-11-04 - I10 review corrections and writer handoff

Preserve model_version in signal row scopes while keeping legacy/null-version
rows distinct. Preflight registration identities, scope/input bounds and wire
size before either canonical write path mutates data; confirm evidence only
after successful read-back. Aggregate catalog min/max timestamps across work
proofs and retain null bounds where absent. Add regression cases and shared
Java/Python signal-model fixture. See [current evidence and writer TODOs](docs/reference/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04).
P14-I10 remains in_progress. No commit, flags, retained migration, deployment,
writer batching, paging or durable recovery is performed by this fix.

## 2026-11-03 - READY covers work data inside Parquet

Owner clarifies READY as availability of a work's data, not the complete file.
Add exact workScope row coordinates, scoped dataVersion fingerprints, canonical
write/read-back registration without a snapshot prerequisite, row ownership in
unapplied V19, frozen work-proof input reads and Query execution on validated READY
rows. Unrelated appends preserve prior day/symbol proof; overlapping changes
supersede it. Keep direct approvals as provenance, separate from recursive freshness.
Old unscoped artifact/backfill contracts remain explicit compatibility boundaries.
Fresh tests/evidence and remaining cutover limits are in the
[current handoff](docs/reference/007-p14-i10-work-identity.md).
No flags, retained migrations, deployment, writer service or durable recovery enabled.
I10 remains in_progress pending full acceptance.

## 2026-11-03 - Consolidate unapplied I10 migrations into V19

Owner confirms V19/V20 were never applied. Replace the unshipped V19-V23 sequence
with one V19\_\_output_registration_and_work_readiness.sql containing the same final
registration/completion/timeout, catalog/baseline and canonical work READY schema.
Keep V1-V18 intact, define generation/FK directly, and remove the empty intermediate
pointer copy. Preserve advisory-lock protocol keys and runtime behavior. Update
fresh/V16/V18 upgrade tests and canonical flow/increment documentation. No retained
migration, Flyway repair, flags or deployment executed; full I10 E2E/cutover remains open.

## 2026-11-03 - Reconcile I10 around canonical work identity

Use graph atomicWorkId for work READY, preserve execution/attempt/version separately,
and bind enrolled approvals to frozen upstream identities rather than the latest
partition. Add candidate V23 without rewriting V18-V22, an authenticated work lookup,
and shared complete-identity validation. Partition catalog/writer exclusion and
artifact fingerprints remain distinct physical concerns. The earlier history-lineage
paging decision is superseded for work lineage; no paging protocol is introduced.
No I11 scope or runtime flag/migration activation. See [source, compatibility limits
and fresh verification](docs/reference/007-p14-i10-work-identity.md). I10 remains in_progress.

## 2026-11-03 - I10 private reader contract and regression coverage (UTC+7)

Continue owner commit `7a6699e` on `codex/p14-i10-snapshots`. Bound Platform
readiness pages by 4 MiB as well as 200 items; Python follows validated actual-count
cursors under one revision. Derive and verify immutable snapshot addresses with
shared path configuration before query binding. Reject confirmed-signal snapshots
with missing/partial persisted component lineage while preserving legacy manifest
compatibility. Add a shared Java/Python HTTP
fixture, worker failure/date/context regression cases and real Parquet lineage
round-trip tests. Contracts generation now checks output registration in both
languages. Fresh Linux suite/coverage results, graph limitations and unresolved
acceptance are in the [current review](docs/reference/006-p14-i10-ready-integration.md#contract-review--2026-11-03-utc7).
I10 remains in_progress; full-lineage transport, complete impact coverage and live
integration/retained rollout gates remain open. No new migration, protobuf wire
change, runtime activation or durable worker recovery. A follow-up review is
scheduled for 02:00 UTC+7 on November 3. A trigger timestamp exists without a
recorded automation result; the foreground follow-up after interrupted delivery
is documented in the handoff, together with the collected questions.

## 2026-11-02 - I10 enrollment and READY integration

Add opt-in production declarations/enrollment, acknowledged worker registration, generation-fenced READY pointers, private provider/read adapters, owner-approved NULL-provenance historical baselines, fenced backfill and explicit shadow/reconciliation modes. Exact-date admission keeps missing inputs pending for repair; signal reads validate approved versions and retain require_day. Platform and four Python suites passed locally; contracts generation remains blocked by Windows debug runtime dependencies. Critical component coverage and the full-lineage transport decision remain open; I10 is in_progress. No retained migration, cutover, deployment, worker recovery, tracing or P12 activation is claimed. See [source and gates](docs/reference/006-p14-i10-ready-integration.md).

## 2026-11-02 - Owner-approved immutable snapshots, recovery deferred

Add configured immutable output byte snapshots within existing EOD/indicator/signal workers, disabled by default. Snapshot publication and reading validate exact bytes, canonical version, schema and persisted lineage; publication failure preserves the prior canonical bytes before replacement. Signal replacement snapshots use final identity rather than staging paths. Reuse shared lineage extraction. No READY pointer, recovery journal/service, automatic repair or P12 activation. Source regression cases added; all checks NOT RUN pending verification-command approval. I10 remains in_progress with registration/READY-reader integration open. See [scope revision and matrix](docs/reference/005-p14-i10-completion-watchdog-handoff.md).

## 2026-11-02 - Continue I10 completion and watchdog source

Reproduce the tracked dc424b7 registration checkpoint on the local 4cc0011 baseline. Add a new candidate V20 with server-owned completion contracts, durable first-SUCCESS correlation, normalized output/date evidence and immutable timeout evidence. Serialize status/registration/timeout on execution locks, add opt-in bounded watchdog and authenticated completion diagnostics, and tighten paired JSON validation. Focused regression source added; all verification NOT RUN. Original uncommitted V20 was unavailable, so reconcile migration identity before any retained upgrade. Worker publication/recovery, PostgreSQL READY/provider/readers and reconciliation remain missing; I10 stays in_progress. No flags/deployment or I11/P12 activation. See [current source and blockers](docs/reference/005-p14-i10-completion-watchdog-handoff.md).

## 2026-11-01 - Start I10 shadow registration checkpoint

Add paired JSON adapters, canonical schema/shared fixture, shared acknowledged publisher seam, V19 immutable shadow inbox and an opt-in Platform consumer with unlimited retry rather than record discard. Tests are source only, NOT RUN. Worker handlers, durable SUCCESS correlation, READY pointers, reader cutover, watchdog and reconciliation remain open. No flags or runtime services were activated. See [checkpoint](docs/reference/004-p14-i10-registration-checkpoint.md).

## 2026-11-01 ? Reconcile P14 I10 and unconfirmed I11 against main

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](docs/reference/003-p14-main-source-reconciliation.md). I10 remains planned/pending; I11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Documentation only; no runtime changes or executed verification. Historical evidence is preserved.

Current local acceptance (2026-11-01): **P14-I8 and P14-I9 completed**.
See [source-bound checks, coverage and rollout rehearsal](database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
I10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or P12 writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

## 2026-11-01 — Repair package-isolated CI checks

Add `omni:ci-fix` to plan and run supported failed Python jobs from a GitHub jobs
snapshot matching HEAD. Reuse locked sync, existing lint-fix/lint/test/build and
check_result; use separate environments to expose dev-plugin contamination.
Keep unknown jobs and aggregate-only failures unresolved. No remote CI operation
or automatic behavioral patch is part of the tool.

Hosted run 41299947184 exposed eighteen Ingestor async tests using an undeclared
pytest-asyncio plugin and nine py-common Ruff errors. Use the existing AnyIO marker
and the existing Ruff pipeline; no application logic, dependencies or checks change.
See [runner and evidence boundaries](tools/ci_fix.md).

Local repair gate PASS 9/9 in isolated package environments: Ingestor 90 unit
tests, shared Python 200 tests (five broker cases skipped), both lint/build checks
and locked sync. Tooling regression passes 32 tests. Hosted green still needs the
next CI run; original increment test hashes remain historical, not rebound.

## 2026-11-01 — Format the complete PR scope

Repair the nine files reported by CI, including Console operations, the offline
diagnostic dashboard and earlier contract/ADR/debt documentation. The prior
worktree-only formatter did not include files already committed earlier on this
branch. Run Nx format write/check with the explicit reported-file list and the
updated evidence documents. Refresh Console/contracts status wording against the
completed local gate; no runtime behavior, activation or I10 implementation changes.

## 2026-11-01 — Close I8/I9 local acceptance and prepare I10

Complete the common-expansion and graph/shared-work/consolidation acceptance
matrix, replacing the missing I8 manifest and stale source-only status. Verify
all twelve producer adapters, worker capability/status boundaries, all-owner
cancellation/re-attachment, historical migration and a 100-symbol retained-state
drain/restart/consolidation rollback rehearsal on disposable infrastructure.

Fix classification loss in the real Ingestor symbols normalizer when sector lookup
fails; retain the previous snapshot and the partial warning. The regression fails
before the repair and passes afterward. Full execution records 543 Platform tests
plus four separately executed worker workflows, Analyzer 237, Ingestor 92, shared
200 plus five broker cases, Query Service 40 and Console 34. All 34 critical Java
and 29 critical Python components pass 80% line/branch without threshold changes.
Source hashes, exact checks, coverage and operational limits are linked above.

I10 stays pending: add the concrete I10.a registration/completion, I10.b guarded
reader cutover/reconciliation and I10.c watchdog delivery/verification plan. Its
I9 dependency is satisfied; normal readiness/module-conflict review precedes
implementation. No I10 source, flags, writer/P12 or live rollout is activated.

## 2026-11-01 — Close I9 worker coverage gaps

Add 18 handler cases covering legacy indicator paths, input metadata guards,
Ichimoku dispatch, unavailable/invalid intraday confirmation, Sector Wave atomic
and undated routes, missing members and preservation of non-target dates. Analyzer
full suite passes 192 tests; focused suite passes 100. Handler coverage is 100%/100%
for indicator and Sector Wave, 98.88%/95.83% for signals (line/branch). Full Analyzer
Ruff passes after scoped cleanup of existing style issues, with normalized AST
equivalence recorded. See [follow-up gate, scenarios and limits](database/diagnostics/p14/v2/i9-verification-20261031.md#worker-coverage-completion--2026-11-01).
I8/I9 remain verification_pending; no live-state operation or activation.
Final gate `P14-I9-worker-coverage-20261101` PASS (18/18): full Platform 535
executed tests, four separately executed worker workflows, shared 200 tests plus
five real-broker cases, all 22 Java thresholds and clean build. Formatting covers
all intended Java/Python/Markdown commit inputs; no generated contracts change.

## 2026-10-31 — Extend I9 acceptance and verification

Add overlapping-date/cancelled replay, retry ownership, stale-claim, consolidation
lease/operator/startup policy and V16-to-V18 history/offset preservation tests.
Extend the real shared-attempt scenario to four owners with cancellation before
dispatch and after publication. Correct historical-schema and weekend-sensitive
test fixtures. See the [current gate, source bindings and coverage matrix](database/diagnostics/p14/v2/i9-verification-20261031.md).
No commit, live state operation, runtime activation or increment promotion.
Local gate `P14-I9` PASS (17/17): 69 acceptance tests, 535 executed full-suite tests,
four separately executed worker workflows, and 22 Java components above 80%
line/branch. I8 closure, whole-worker coverage and retained rollout remain open.

## 2026-10-31 — Repair I9 ancestor parameters and rollback lock ordering

Preserve ancestor preset parameters, normalize strategy matching through I8 and
use PostgreSQL-compatible UUID lock order during consolidation rollback. Add mapping
and real PostgreSQL lock-contention regressions; include the shared-worker fixture
and its required clock/provider helpers. Scoped format/Ruff and 38 combined tests
passed, zero failures/errors/skips. Graph expansion meets 80% line/branch coverage;
consolidation/request branches remain below threshold. Gate
P14-I9-review-fixes-20261031 PASS (5/5), including final docs format. No live remediation,
migration, rollout or increment completion. See [repair evidence](database/diagnostics/p14/v2/i9-review-fixes-evidence.md).

## 2026-10-31 — Add actual I9 shared-attempt worker integration

Add a graph-enabled disposable cross-service scenario for shared atomic ancestors,
one-step JobRuns, owner cancellation, completion, approved inputs and replay through
real Kafka workers and Query Service. Keep the original many-step route separately
graph-disabled. Add `platform:test-atomic-sharing`; combined gate
P14-I9-atomic-sharing-20261031 PASS: two tests, zero failures/errors/skips after
correcting an initial skipped invocation. GraphWorkRequestService coverage is
86.0% line / 60.5% branch; full I9 coverage remains open. No production or live-state changes and no
increment completion. See [scenario/evidence](database/diagnostics/p14/v2/i9-atomic-sharing-evidence.md).

## 2026-10-31 — Add read-only local job backlog tool

Add `nx run omni:jobs-backlog`: execution age/status/root-child groups, bounded
oldest-work samples, outbox counts and separate Kafka partition lag. Text/JSON output
preserves unavailable and unknown states. Uses existing Docker infrastructure and
read-only PostgreSQL transactions; no cleanup, worker startup or offset mutation.
Local verification: 25 tooling unit tests PASS (11 new); the live read-only report
observed zero unfinished histories and zero Kafka lag/unknown-lag partitions.
See [usage and limits](tools/jobs_backlog.md). P14 increment statuses are unchanged.

## 2026-10-31 — Exercise unfinished-job restart and acknowledged-error semantics

Add a disposable full-worker crash/resume and completed-command replay scenario,
real-broker ERROR-commit/no-auto-retry test, and PostgreSQL publication-without-
terminal-status assertions after dispatcher reconstruction. Align fixture/provider
business dates and snapshot-validation clocks to the latest weekday. Local gate
P14-unfinished-integration-20261031 PASS (3/3): 44 integration tests (5 Kafka,
36 PostgreSQL, 3 real-worker), zero failures/errors/skips in the final runs after
correcting the initial weekend fixture-clock failures. Crash/resume and completed
replay preserve identity/input/output counts; stale READY admission and orphan
recovery gaps remain. No live remediation, migration, flag,
production or increment-status changes. See [scenarios and evidence](database/diagnostics/p14/v2/runtime-failure-audit.md#unfinished-work-integration-follow-up--2026-10-31).

## 2026-10-30 — Audit live failure groups and add stale-input regressions

Read local execution/outbox state and Kafka committed lag without modifying live
data. Separate October 30 missing-day failures from historical provider/date errors
and published unfinished rows. Add parameterized signal/Sector Wave no-write tests
and a disposable Kafka/PostgreSQL/MinIO stale-READY scenario. Local gates PASS
(4/4 audit plus 1/1 Ingestor): 503 passing tests, four opt-in skips. Legacy dispatch
still admits stale READY; the atomic worker rejects missing-day input and preserves
output. Whole-handler branch coverage, exact-date admission/watchdog, I8/I9
completion and real provider recovery remain open. No live remediation was applied.
See [observations, scenarios and remaining work](database/diagnostics/p14/v2/runtime-failure-audit.md).

## 2026-10-30 — Retain graph schedules when upstream coverage is unknown

Fix the reviewed P1: non-signal upstream presets keep independent schedules even
when a narrower downstream JobType can reach them. Preserve the existing signal-
specific checks and bounded claim queries. Seed selection is no longer fixed at
seven terminal entries; tests cover narrow symbol/date/parameter requests, sector
differences and PostgreSQL claims across multiple batches. The approved three-suite
gate `P14-I9-schedule-coverage-fix-20261030` PASS: 26 tests, zero failures/errors/skips.
Selector coverage is 100% line / 92.9% branch; claim service is 100% line/branch.
Two diagnostics test fixtures now select the named JsonMapper bean; their earlier
setup failures were rerun successfully. I8/I9 remain verification_pending; no activation, writer,
schema, Kafka/worker contract, migration, commit or push is included.
See [repair and evidence](docs/plans/030-static-graph-dispatch-planner.md#i9-scheduled-coverage-correction--2026-10-30).

## 2026-10-30 — Integrate P14 diagnostics into Omni Console

Owner selected Console: add Work Operations navigation, bounded authenticated
Platform snapshot/publication/work GETs and shared packaged SQL used by psql too.
Show sample counts, shared ownership, publication age, pagination and provenance;
keep READY/worker timing unknown and I10/traces planned. No scheduler algorithm,
flags, migration or Kafka changes. Added validation/PostgreSQL/HTTP/UI test source;
no build/test/typecheck/browser/SQL verification ran. I8/I9 remain verification_pending.
See [contract and local handoff](database/diagnostics/p14/v2/README.md).

## 2026-10-30 — Review P14 and prepare atomic-work SQL/dashboard

Static review spans I1–I10, including delivered/source-only/planned scope. Report a
non-signal entry coverage gap; retain timeout/output exclusion limitations and
recognize the existing indicator byte-binding repair. Add SELECT-only v2 request/
attempt, publication and identity diagnostics plus an offline JSON-import dashboard.
No runtime fix, DB/browser/test execution, migration, deployment or activation.
I8/I9 remain verification_pending; I10 pending. See [review and handoff](database/diagnostics/p14/v2/review.md).

## 2026-10-30 — Reserve end-to-end work identity and query tracing

Clarify I10 canonical atomicWorkId and atomicAttemptId, existing workIdentity alias,
per-output/batch provenance and queryId/dataVersion linkage. Reserve optional typed
traceContext and future durable query-level diagnostics including actual read/version
snapshots and multi-root links. Update writer/Plan 024/data/flow/ADR/field inventory.
Planning only: no tracing, source/schema/API changes or verification; I10 pending,
I8/I9 verification_pending and P11/P12 remain deferred.

## 2026-10-30 — Plan P14-I10 metadata registration and watchdog

Register pending I10 after I9: new metadata topic, bounded array consumer in
Platform, PostgreSQL readiness and exact work/date coverage. Workers publish after
validated output writes; Platform correlates registration with terminal status.
Future writer reuses the same contract after batches. Plan 12-hour reconciliation
and 2-minute watchdog with 30-minute published timeout, late-attempt safety and
coordinated reader cutover. ADR-008 records the future manifest exception.
Docs only: no code, migration, topic deployment, tests or activation. I8/I9 remain
verification_pending and P12 stays deferred. See [I10 plan](docs/plans/030-static-graph-dispatch-planner.md#p14-i10--output-metadata-registration-and-execution-watchdog).

## 2026-10-30 — Score historical Sector Transition outcomes as of work day

Outcomes day D scans saved prediction origins T < D, appends only newly mature
horizons and preserves prior facts. ANALYZE stays independent. Valid-empty jobs
return SUCCESS/0 with reason/asOfDate; bad sessions/returns remain ERROR.
Prediction/decision/probability replay is append-only with conflict rejection
before analysis writes. Kafka fields/atomic identity, dataset paths/keys/columns
and Platform graph remain unchanged; matching Analyzer rollout is required.

Added/adapted calculation, immutable-merge, handler and status regression source.
No build/test/lint/format/migration/coverage checks ran; I8/I9 remain
verification_pending. Application checks do not implement writer exclusion or
multi-object atomicity. See [contract and handoff](docs/plans/030-static-graph-dispatch-planner.md#sector-transition-outcomes-as-of-correction--2026-10-30).

## 2026-10-30 — Preserve uncovered signal strategies in I9 scheduling

Fix I9 entry selection to share strategy-qualified edges with graph composition.
TREND evaluation no longer removes standalone ICHIMOKU/CONFIRMED scheduling;
partial timeframe/exchange coverage and restricted overrides retain standalone
entries. The standard catalog should expose seven entry targets. Atomic symbol/
day/parameter identity is unchanged. Added unit/claim/PostgreSQL regression source;
no checks ran, I8/I9 remain verification_pending and activation flags stay off.
See [correction and impact](docs/plans/030-static-graph-dispatch-planner.md#i9-signal-entry-correction--2026-10-30).

## 2026-10-30 — P14-I9 full source delivery for owner review

Connect JobType graph expansion to opt-in scheduled/internal-manual preparation.
Persist independent one-work JobRuns, database acquisition, exact immutable
upstream-attempt bindings and shared requester membership. Gate every outbox
candidate/claim/renew path, reconcile failure/completion and isolate cancellation.
Explicit retry/refresh creates new attempts; replay retains its original graph.

Add forward V17/V18 migrations, reviewed preset union/consolidation with schedule
retirement, seeder/history/offset compatibility, conflict-checked rollback and
read-only authenticated diagnostics. Repair expired-token WAITING/BLOCKED writes.
All default activation flags stay off. Added regression source; **no verification
was run** in this continuation. I9 becomes verification_pending, I8 remains so;
prior I9.a/worker-binding reports do not verify the changed runtime source.
Writer/concurrency/public manual/backfill scope remains deferred. See
[policies, impact matrix, rollout and flow](docs/plans/030-static-graph-dispatch-planner.md#i9-full-source-delivery-and-review-handoff--2026-10-30).

## 2026-10-30 — P14-I9.a planning acceptance hardening

Isolate graph planning in its own read-only repeatable-read transaction even when
called by a writable transaction. Add strategy/scope/date, membership-validation,
planning-budget and real PostgreSQL snapshot/no-write/producer-parity regressions.
Project `sectorLevel` to sector-feature ancestors so level-1 analysis cannot
silently plan level-2 feature inputs; keep both levels' work identities distinct.
Local planning gate `P14-I9a-8219aff` PASS: Platform coverage executed 486 tests,
zero failures/errors, two opt-in skips; composer 12/12 and PostgreSQL suite 36/36.
Graph composer coverage is 92.7% line / 84.2% branch; planning/membership callbacks
are 100% line. Java source hashes are unchanged across the final run.
I9.a local acceptance is verified; its I8 completion prerequisite remains open.
I8 remains `verification_pending`, I9 `in_progress`; I9.b/c are not implemented.
No formatter/build/lint, integration rerun, CI, activation, commit or push is claimed.
See [checkpoint evidence](docs/plans/030-static-graph-dispatch-planner.md#i9a-acceptance-hardening--2026-10-30).

## 2026-10-30 — P14 preparation and execution-context repairs

Resolve and budget-check closed work before persistence, then materialize without
a second expansion. Update stale I8 fixtures/assertions while retaining rollback,
history, cadence and immutability checks. Project metadata-child partial warnings
onto successful parents.

Bind published indicator commands to the first approved EOD version, retain that
context across retry/replay, and validate the exact Parquet bytes decoded before
output. Storage paths, applied migrations, flags and writer activation are unchanged.

Platform: 476 tests / zero failures / two opt-in skips; budget regression 2.33 s.
Shared Python: 200 pass / four skips; Ingestor: 73 pass; Analyzer: 153 pass.
Cross-service and shared-ancestor/replay integration passed. The invalidated
overlap attempts/replay fail before output; no unapproved-version SUCCESS remains.
Recorded repair gate: `P14-I8-I9a-repair-ac1f800` PASS 6/6. This is local functional
repair evidence, not complete I8/I9.a closure; graph branch coverage remains 67%.
I8 remains `verification_pending`; I9 remains `in_progress`. See
[repair scope and evidence](docs/plans/030-static-graph-dispatch-planner.md#preparation-diagnostics-and-eod-binding-repairs--2026-10-30).

## 2026-10-29 — P14-I9.a read-only graph expansion development

Added an internal graph planning API using active definitions and the real I8
producer boundary without persistence/outbox/Kafka writes. It returns immutable
atomic work, definition provenance and dependency instances with scope/date/input
projection, effective signal-strategy edges, deterministic within-plan coalescing
and explicit bounds. Existing scheduling, frozen paths, payloads and flags retain
their behavior; durable shared ownership remains I9.b.

I9 is `in_progress`; I9.a verification is pending, I8 remains
`verification_pending`. Owner directed this source continuation despite the open
I8 gate. The approved Platform coverage rerun compiled source/tests and ran 471
tests with the same eight existing failures and two skips. Six graph-composer and
three route cases passed; the complete gate remains FAIL, with coverage and
transaction-level API integration still pending. No formatter/lint/build,
integration rerun, CI or activation pass is claimed. See
[implementation and impact](docs/plans/030-static-graph-dispatch-planner.md#i9a-read-only-graph-expansion-development--2026-10-29).

## 2026-10-29 — Additional P14-I8 unit coverage

Added atomic-envelope/storage, stock failure/legacy and Java request/snapshot
regressions. Shared Python: 190 pass / four opt-in Kafka skips; Ingestor: 73 pass.
Atomic-contract line/branch coverage is 94.3%/90.4%; atomic storage and stock
handler are 100%/100%. All eight WorkExpansion cases passed; the full Platform
coverage rerun still failed (464 tests, eight existing failures, two skips).
Known full-suite, metadata parent diagnostics and approved-version integration
failures remain open; I8 stays `verification_pending`.

Owner requested amend/force-push of the I8 change, then I9.a source development
without representing I8 as completed or enabling preparation. See
[scope and evidence](docs/plans/030-static-graph-dispatch-planner.md#additional-i8-unit-coverage-and-owner-directed-i9a-continuation--2026-10-29).

## 2026-10-29 — P14-I8 review repairs

Restore cold/new-symbol stock lookback through the requested atomic day; initialized
outputs still replace only that day. Remove integration-only history seeding.
Make Python decimal canonicalization independent of context precision and add shared
Java/Python numeric regression vectors. Replace inline Java qualified class names
with imports and format the I8 source/test files.

Local repair gate `P14-I8-review-fixes-20261029`: PASS 3/3, comprising 59 Ingestor,
9 focused py-common and 5 WorkExpansion tests. Scoped Java formatting and Python
lint-fix/format passed. Integration, migrations and the complete I8 gate were not
run; I8 remains `verification_pending`. See [repair evidence and limits](docs/plans/030-static-graph-dispatch-planner.md#i8-source-delivery-and-local-verification-handoff--2026-10-29).

## 2026-10-29 — P14-I8 atomic work expansion source delivery

Unified legacy/internal-manual/JobRun preparation into bounded scope/day expansion,
with immutable accepted membership/configuration, V16 forward guards and additive
Java/Python work identity. Workers cut inputs through the atomic day and preserve
other output dates. Added regression source and updated disposable integration
fixtures for explicit lookback and same-day version replacement.

I8 is `verification_pending`; no build/test/lint/format/migration/coverage was run
at owner request. I7 evidence stays unchanged; I9 and writer remain deferred.
Coordinated Platform/worker rollout is necessary even with preparation disabled;
version binding and concurrent mutable-object writes remain activation blockers.
See [delivery and handoff](docs/plans/030-static-graph-dispatch-planner.md#i8-source-delivery-and-local-verification-handoff--2026-10-29).

## 2026-10-29 - Reconcile P14 I8/I9 registration and writer planning

Added the missing canonical pending I8/I9 rows and reciprocal I7 -> I8 -> I9
dependencies, updated priority/navigation/catalog views and kept I9.a/b/c as
internal checkpoints. Replaced the stale current I8 prerequisite-reverify blocker
with the recorded isolated I7 local completion; historical failed attempts and
source-bound test counts remain untouched. I8 readiness is not promoted by docs.

Plan/registry, architecture/flow/data/ownership/service notes and writer
Plan 027/TD-009 now distinguish planned work from runtime. Writer reuses atomic
identity/parameter/validation/storage/status context; work key, output writeKey and
operation intentId remain separate. Actual durable result handoff/offset loops,
writer rollout, version binding, concurrency and flags remain out of scope.
Static documentation audit only; no new test/build/lint/format/coverage, I7
re-verification, owner attestation, deployment or I8/I9 implementation is claimed.
Graph impact/change-detection tools unavailable; limitation recorded in Plan 030.

## 2026-10-28 - P14-I7 isolated local completion

Prepared V15 normalization and strict canonical-work admission independently of
later worker/readiness changes and future expansion plans. The migration changes
only validated legacy execution FKs, preserves intent/history/lease/delivery
fields and rejects invalid identities or collisions transactionally. Candidate
validation and nonwaiting work locks retire parent-alias runtime resolution.
Fresh local source/test/build/coverage verification passed: 444 tests / 67 suites, zero failures/errors/skips; all 31 critical Java components meet >=80% line/applicable branch coverage. Ten migration cases, candidate/admission/preparation regressions and actual SQL/read-model/benchmark cases pass. The final gate is `P14-I7-reverify-20261028` (nine required checks, including owned-file format and static documentation audit). SQL coverage is behavioral, not a Java percentage. Exact source hashes and the executed criterion/source/test matrix are retained under `.agent/check-results/P14-I7-reverify-20261028/`.
No historical PASS/coverage is reused. Preparation remains disabled; no retained migration/deployment.

## 2026-10-28 - I9 checkpoints and future result-to-writer handoff

Owner split I9 into I9.a graph expansion, I9.b shared ancestor work and I9.c
definition consolidation including history/offset/migration/diagnostics/rollback.
Suffixes are internal gates, not new registry increments; I9 remains pending.
Future consumers forward computed result plus unchanged work identity/execution
context in validated operation intents. Writer derives output writeKey, dedups
intentId and publishes terminal status only after required outputs are durable.
Actual writer and durable-intent commit loop remain deferred; version binding
is unresolved. Documentation only, no source/test/coverage/activation or I7 closure.

## 2026-10-28 - P14 expansion-first revision and writer reuse

Owner revised unimplemented I8/I9: common expansion across existing creation/
dispatch routes first, graph ancestor composition/shared work and redundant-
definition consolidation after parity. Both pending; definitions remain one
configuration/preset source and historical relation. Prior unimplemented cron/
definition-removal draft is replaced; no second catalog.

Plan 030, registry/navigation, canonical flow/data/contracts/service docs and
Plan 027/TD-009 now describe reuse of atomic envelope, accepted parameters, logical
output references, validation/status/storage helpers. Work/output/intent keys stay
separate; current terminal-status commit loop is not durable intent handoff.
Version binding remains unresolved. No runtime implementation, public manual API,
writer/concurrency/default activation or new I7 PASS/coverage/attestation.
Historical I7 completion and previous failed bootstrap verification remain distinct.

## 2026-10-27 - Shared-ancestor safety integration reproduces version mismatch

Added opt-in `platform:test-overlap`, using disposable PostgreSQL, Kafka and MinIO
with actual Platform/worker/storage/query paths. Run A is approved against a 180-row
EOD version, then a shared ancestor in run B appends a row and metadata advances.
Both executions and duplicate replay use the new 181-row input while retaining
older approved versions and reporting SUCCESS. The safety assertion fails as
intended; this is a reproduced activation blocker, not a passing integration gate.
Only test harness/fixture/target and documentation change. Owner reports V15 already
applied; no retained database/broker/storage access, migration, production fix,
flag activation or increment-status promotion is claimed. See the
[reproduction, source boundary and remaining design decision](docs/deployment/004-job-run-admission-rollout.md#shared-ancestor-integration--2026-10-27).

## 2026-10-26 - Symbol warnings, worker recovery and terminal scheduled entries

Ingestor classification warnings now complete SUCCESS with persisted warning/result
diagnostics. Shared worker supervision recreates cleaned-up sessions with 5–60
second backoff and preserves failed command offsets. Ingestor/Analyzer health
returns 503 for failed/recovering consumers; shutdown cancellation stops retries.
The real broker test verifies automatic same-group replay after outage.

Owner selected furthest downstream entries: definition-level DAG sinks including
standalone metadata. Enabled JobRun claims filter those identities before the batch
limit; all ancestor definitions remain. PostgreSQL tests cover entry selection and
unchanged claim/preparation safety; the bounded real worker scenario additionally
covers symbols fallback warning persistence. See [scope, evidence and rollout limits](docs/deployment/004-job-run-admission-rollout.md#worker-recovery-and-terminal-entries--2026-10-26).
Preparation remains disabled; no retained migration, deployment, live-provider,
full-catalog concurrency or roadmap-status promotion is claimed.

## 2026-10-26 - Metadata partial results warn without failing execution

Owner approved temporary tolerance of returned metadata partial results. Analyzer
now emits SUCCESS and logs a warning, persisting `metaJson.result=PARTIAL_SUCCESS`,
warning text and counters through Platform's existing handler. Exceptions remain
ERROR/FAILED and dataset EXISTS/READY checks remain enforced. This supersedes the
earlier partial-to-ERROR policy below. The shared Python/Java fixture and real
Kafka/MinIO/PostgreSQL scenario cover warning completion; invalid-Parquet failure
still preserves previous discovery. See [current policy and limits](docs/technical-debt/001-p3-i5-metadata-reconciliation.md#temporary-warning-policy--2026-10-26).
No new status enum, retained replay, migration, flag or roadmap-status change.

## 2026-10-26 - Disposable JobRun cross-service integration

Added `platform:test-integration` with disposable PostgreSQL, Kafka and MinIO,
actual scheduler/dispatcher and Python workers, and a deterministic market-provider
fixture. The passing scenario verifies closed-run completion, dataset WAITING,
READY/exact lineage and 180 rows through Query Service's S3/DuckDB path, plus real
metadata failure applied to PostgreSQL without replacing prior discovery.
The four passing `py-common:test-integration` cases include broker outage and
explicit restart alongside the three crash/commit cases. The outage probe also
records failed-worker HTTP health remaining 200; supervision and truthful health
remain unresolved. See the [behavioral matrix and limits](docs/deployment/004-job-run-admission-rollout.md#disposable-cross-service-integration--2026-10-26).
No flag/default change, retained migration, live provider, CI, deployment or roadmap
status promotion is claimed.

## 2026-10-26 - Metadata partial status compatibility

Analyzer maps partial metadata scans to existing ERROR, which Platform normalizes
to FAILED. Counters and an explicit skipped/failed-object error are retained;
complete scans remain SUCCESS. Added a shared JSON fixture checked against actual
Python serialization and Java `applyStatus()`, plus healthy/error/publication
regressions. See [policy and verification limits](docs/technical-debt/001-p3-i5-metadata-reconciliation.md#conservative-terminal-mapping--2026-10-26).
Expected-object classification, historical ignored executions and full broker/DB
JobRun verification remain separate. No enum/migration, deployment, flag activation,
historical replay or roadmap-status change is claimed.

## 2026-10-25 - Sequential Python Kafka offset safety

Disabled implicit commits in the shared factory and moved Ingestor/Analyzer command
commits after acknowledged handler output/status, scoped to the exact processed
partition and next offset. Removed Ingestor's discarded startup batch and corrected
client cleanup during retry/storage failures. Missing/invalid execution identity,
unacknowledged work and commit failures stop consumption before later offsets;
recovery remains explicit, without a new DLQ or consumer supervisor.

Local tests: py-common 155, Ingestor 46, Analyzer 142 and three disposable Kafka
cases passed; critical file line/branch coverage meets >=80%. Broker tests include
crash before status, crash after status acknowledgement but before commit, and
successful output/status/commit across restart. Replay remains at-least-once.
See [rollout limits and remaining gates](docs/deployment/004-job-run-admission-rollout.md#offset-safety-follow-up--2026-10-25).
Clarified why Analyzer metadata emits PARTIAL_SUCCESS and why Platform currently
ignores it; status mapping is unchanged. No flag activation, retained offset reset,
migration, provider, hosted CI, deployment or commit is claimed.

## 2026-10-25 - JobRun default-flow integration readiness

Reviewed cross-service readiness and prepared the flag-removal sequence in the
[rollout runbook](docs/deployment/004-job-run-admission-rollout.md#default-flow-readiness-review--2026-10-25).
351 Python tests passed; unchanged Platform evidence reuses the previous 444-test
gate with 32 source/test hash bindings, without rerunning Java. A disposable Kafka
probe reproduced committed unfinished work not replaying after abrupt consumer
exit. Ingestor's discarded startup batch and Analyzer's unsupported PARTIAL_SUCCESS
remain blockers alongside entry-target selection and full broker/storage/status
integration. Readiness is NOT READY; no flags, runtime source, retained database,
deployment or increment statuses were changed by this review.

## 2026-10-25 - P14-I7 legacy outbox identity retirement

V15 validates all identities and projected collisions, normalizes only validated
NULL-JobRun parent-FK/child-payload aliases and guards future execution ID/FK
identity. It preserves all intent, history, delivery, attempts and lease fields;
invalid/ambiguous/linked/colliding data aborts transactionally. Applied migrations
and frozen membership guards remain unchanged. Strict candidate readers replace
alias resolution; actual-work nonwaiting locking retains status/admission safety.

Local gate PASS 8/8: 444 tests / 67 suites, ten migration cases including actual
upgrade-to-approval/retry/ack/applyStatus, 31 critical Java components >=80%
line/applicable branch, refreshed measurements and synchronized docs. I5 includes
former I6; I6 is superseded, historical commits/results are unchanged. No retained
migration, data purging, preparation, provider, deployment or hosted CI is claimed.
Inventory, backup/quiescence, authorized migration and recovery remain deployment
gates. See [acceptance and operational limits](docs/plans/030-static-graph-dispatch-planner.md#i7-local-completion--2026-10-25).

## 2026-10-25 - P14-I5/I6 documentation consolidation

Owner merged the delivered operator read-model handoff into P14-I5. I5 remains
completed; I6 is superseded into I5, with its historical commit/check evidence
retained unchanged. I7 keeps its ID and I4/I5 prerequisites. Current roadmap,
consumer ownership and operator documentation are synchronized; earlier release
notes retain historical scope/status/counts. No source, old commit, migration,
verification result or runtime behavior is changed by this documentation decision.

## 2026-10-25 - P14-I6 bounded operator read-model handoff

Added readModel v1 to the existing read-only diagnostic envelope: frozen path/run
identity, nested scoped steps, completion fractions, backlog partitions, reason
precedence and collection clocks. Incomplete windows suppress the run list;
unknown membership has untrusted counts/null fractions. Worker processing, READY
and live throughput stay null with reasons. Plan 029 receives the contract and
executed expectation fixtures, without a new endpoint or UI.

Local gate PASS 8/8: 434 tests / 66 suites, nine I6 and eight diagnostic cases,
31 critical Java components >=80% line/applicable branch, refreshed benchmark
with six workloads/24 actual plans, formatting and documentation audit. Self-review
found no unresolved scoped correctness issue. I7 remains ready. No runtime writer,
schema, retained data, preparation, provider, deployment or hosted CI change.
See [acceptance matrix and documentation dispositions](docs/plans/030-static-graph-dispatch-planner.md#i6-bounded-read-model-completion--2026-10-25).

## 2026-10-25 - P14-I5 diagnostic review repairs

Run progress now treats outbox BLOCKED as FAILED_OR_BLOCKED even when execution
is SUCCESS or unfinished, preserving successor waits and production snapshot
semantics. Legacy inventory validates jsonb representability before casting;
numeric overflow, Unicode NUL and unpaired surrogate payloads are classified
INVALID_JSON_OBJECT without aborting cursor pages.

Both new PostgreSQL regressions failed before the fixes and pass afterward.
Renewed local gate PASS 7/7: eight SQL cases, 425 tests / 65 suites and all 31
critical Java components >=80% line/applicable branch. Source-bound benchmark
artifacts are regenerated from six workloads and 24 actual query plans.
No schema, runtime, retained data or hosted CI change is claimed. I6/I7 stay ready.
See [repair evidence and documentation reconciliation](docs/plans/030-static-graph-dispatch-planner.md#i5-review-repairs--2026-10-25).

## 2026-10-25 - P14-I5 completed with measured diagnostic evidence

I5.a (734d2ef) supplies versioned read-only run/step and legacy-alias SQL. I5.b adds
a test-only JDBC/Hikari probe and reproducible six-workload PostgreSQL benchmark:
5 warmups, 30 samples per repeated stage, p50/p95/p99, 24 actual query plans,
source hashes and explicit database-call/pool boundaries. Real dispatcher/guard/
claim/applyStatus paths record 300 synthetic child completions with fake Kafka;
this is not a provider/worker throughput claim or production SLA.

Local gate PASS 7/7: 423 tests / 65 suites, zero failures/errors/skips,
six SQL cases and all 31 critical Java components >=80% line/branch.
[Measured report](database/diagnostics/p14/v1/benchmark-results.md) and dictionary
hand off to I6/I7. Both dependents become ready under scoped isolation and their
own acceptance/rollout gates. No I6/I7 implementation, runtime instrumentation,
schema, retained data, preparation/provider/deployment or hosted CI change.
See [completion matrix and documentation review](docs/plans/030-static-graph-dispatch-planner.md#i5-completion-and-measured-evidence--2026-10-25).

## 2026-10-25 - P14-I5.a read-only diagnostics started

Added versioned run/step progress and legacy outbox inventory SQL, read-only
operator instructions and a bounded metric/read-projection dictionary. Actual
PostgreSQL fixtures cover separate membership/message counts, transitive joins,
publication versus completion, unknown closure, delivery/lease states, malformed
payloads, identity/collision conflicts, UUID pagination and write rejection.
Local P14-I5a gate PASS 6/6: six SQL cases and 422 full tests / 64 suites,
all 31 critical Java components >=80% line/branch. Measurements remain I5.b, not a
claimed I5 completion. No runtime, schema, retained data, provider or CI change.
See [I5.a scope and evidence](docs/plans/030-static-graph-dispatch-planner.md#i5a-read-only-diagnostic-pack--2026-10-25).

## 2026-10-25 - CI cloud access and Python build environment repair

Both CI workflows explicitly disable Nx Cloud access, including the reusable
Python workflow; workspace permissions and nx.json remain unchanged. Python Build
unsets UV_LOCKED for its child command so the Nx exporter's --frozen can run;
locked dependency sync and locked lint/test/integration remain enforced.

Verified with CI-pinned UV 0.8.13: locked sync and builds pass for query-service,
analyzer, ingestor and py-common; seven CI-policy tests, formatting and static
workflow review pass. Source application behavior, contracts, data and roadmap
statuses are unchanged. No hosted CI pass or resolution of the separate Windows
contracts/protoc runtime and CRLF limitations is claimed. See
[CI environment repair](docs/development/004-ci-quality-gate.md#ci-environment-repair--2026-10-25).

## 2026-10-25 - P14-I7 registered for legacy outbox cleanup

Added owner-requested P14-I7, pending on I4/I5 and independent of I6. Scope is a
forward migration normalizing historical parent-FK/payload-child references,
preserving intent/delivery/history, followed by removal of that compatibility
branch after zero-alias verification. Invalid identities/collisions stop migration;
the active NULL-JobRun lane and JobRun membership remain intact. Backup, writer
quiescence, recovery, real PostgreSQL preservation/concurrency tests and attributable
coverage are required. Retained migration execution and physical history purging
remain separately authorized. No migration/runtime change or new test PASS.
Canonical plan, registry, roadmap/index/diagram and documentation index synchronized.

## 2026-10-25 - P14-I4 review fixes for run rotation and legacy child locks

Confirmed the actual status entrypoint is `JobService.applyStatus()`. Reproduced
both review findings with real PostgreSQL, then preserved rotated run-page order
through the request-time-sorted snapshot and acquired a nonwaiting write lock on
the actual legacy work child before loading/updating approved inputs. Busy child
admission skips without attempts while the real status transaction completes.

Renewed local gate PASS 8/8: 416 tests / 63 suites,
zero failures/errors/skips; all 31 critical Java components >=80%
line/branch. Includes real budget-one rotation, child/status/retry and identity-only
loading regressions. See [repair matrix and scope](docs/plans/030-static-graph-dispatch-planner.md#i4-review-regressions--2026-10-25).
I4 status and I5/I6 readiness remain unchanged. Preparation=false and 32 cron entries
are retained; no migration, data deletion, CI, deployment or live provider claim.

## 2026-10-24 - P14-I4 completed with guarded integrated dispatch

Connected JobRun snapshot/planner/scoped admission to the existing dispatcher.
Bounded quotas, legacy fairness and guarded paginated FIFO fallback preserve
closed transitive predecessor barriers and DependencyRegistry readiness/version
approval. Approved versions follow the actual work execution after claim; live
owner/token renewal before each send prevents sending superseded batch claims.
Retry/ack remain fenced and at-least-once. No worker SUCCESS is fabricated.

Local gate PASS 8/8: 413 Platform tests / 63 suites, 88 focused cases,
zero failures/errors/skips; all 31 critical Java components >=80% line/branch.
Actual PostgreSQL races, metadata rollback, 100-item budget-75 trace, guarded
fallback/restart, future typed scope isolation, source-query EXPLAIN and V11
legacy compatibility pass. TD-014's ten transferred invariants are closed; P4-I3
stays superseded. I4.a commit 9c7fbfc and I4.b commit 7213795 remain separate.
See [full acceptance/coverage and documentation disposition](docs/plans/030-static-graph-dispatch-planner.md#i4c-integrated-admission-and-completion--2026-10-24).

Preparation remains false and all 32 cron identities remain. Entry-target/shared
GLOBAL upstream review precedes activation; no symbol producer narrowing,
shared-work coalescing, retained migration, live provider, CI or deployment is claimed.
I5 is ready for isolated read-only SQL/benchmark artifacts; I6 waits for I5.
P13-I1's dependencies are met, but wider writer overlap still requires reconciliation.
This delivery stops at I4. Canonical docs/indexes and the new
[rollout/rollback runbook](docs/deployment/004-job-run-admission-rollout.md) are synchronized.

## 2026-10-24 - P14-I4.b scoped selection and transactional admission

I4.a was verified/committed as 9c7fbfc. Added bounded run paging, exact scoped
candidate queries, separate legacy FIFO reads and batch entity loading. Admission
locks run/closed execution membership before outbox claim, rereads the barrier on
the same connection and preserves existing claim/fencing. Transitive ancestors
must all succeed; out-of-order intermediate SUCCESS cannot open a downstream
barrier. Lost claims no longer rewrite approved inputs; metadata failure rolls
back attempts/claim together. No dispatcher caller or preparation activation yet.

I4.b local gate PASS 7/7: 389 Platform tests / 62 suites and 37
focused cases, zero failures/errors/skips. All 18 critical Java components
meet at least 80% line/branch; admission store 100.00% / 87.50%,
planner 100.00% / 100.00%, outbox 99.44% / 92.73%.
Actual PostgreSQL locks/fences/rollback and one-statement JPA batch loading pass;
SQL has no fabricated numeric coverage. No whole-I4 completion or activation.
Docs/ADR/database/flow/service descriptions are updated;
I4.c still owns actual dispatcher/guard/fallback/publish and TD-014 integration.
See [Plan 030](docs/plans/030-static-graph-dispatch-planner.md#i4b-scoped-selection-and-locked-admission--2026-10-24).

## 2026-10-24 - P14-I4 started with inactive JobRun snapshot/planner checkpoint

Owner requested P14 continuation after merge. Added bounded read-only PostgreSQL
JobRun snapshots and a pure run/step planner using frozen V12/V13 membership,
closed all-execution SUCCESS barriers, joins, typed scopes, freshness, per-run
round-robin quotas and unused quota reuse. PUBLISHED is not worker completion.
Exact path isolation from other pending Platform work is documented for I4.a.
Tests cover the 100-item/budget-75 trace, failure/unknown, scope/date isolation,
lease/retry buckets, restart, uncommitted preparation and bounded EXPLAIN.

Owner approved automatic verification for this session. New local gate PASS 7/7:
377 Platform tests and 20 focused cases, zero failures/errors/skips. All 15
new Java components have 100% line coverage; reader branches 80%, other
applicable branches 100%. PostgreSQL bounds/closure/concurrency and real EXPLAIN
pass; SQL has no fabricated numeric coverage. Formatting and static document
audit pass. The initial lease fixture failure is repaired; old PASS is not reused.
P14-I4 remains in_progress, I5/I6 pending, I1–I3 completed.
No dispatcher integration, admission revalidation, runtime activation, migration,
cron reduction, provider call, commit or deployment is claimed. See
[Plan 030](docs/plans/030-static-graph-dispatch-planner.md#i4a-bounded-snapshot-and-planner--2026-10-24)
for the impact/test matrix, executed checkpoint evidence and remaining I4 work.

## 2026-10-24 - P14-I2 and P14-I3 completed after acceptance reconciliation

Owner requested verification and completion marking. Rechecked the passing
seven-check `P14-I2-I3-coverage-docs-20261023` gate, exact source/test/migration
binding (zero changes), separate I2/I3 acceptance-to-test matrices, cross-service
impact and documentation. Clean build evidence remains 357 tests / 59 suites,
zero failures/errors/skips; all 32 critical components meet 80% line/branch.
Marked I2 and I3 completed and reconciled current plan/registry/roadmap/architecture/
flow descriptions. Historical checkpoint statuses and evidence remain dated.

I3 completion retains the already-approved staging boundary: preparation false,
32 cron identities intact, manual operator triggering deferred under TD-017.
I4 remains pending for scoped snapshot/barrier/admission and TD-014 proof; its
dependency gate is now satisfied, but apps/core path-isolation/readiness review
must close before autonomous selection. I5 measurements and I6 read-model handoff
remain dependent. Retained-environment V14 rollout, activation and cron reduction
are not claimed. No unchanged application suite rerun, owner attestation, Git
delivery, deployment or whole-P14 completion. See [Plan 030](docs/plans/030-static-graph-dispatch-planner.md#i2i3-completion-and-remaining-p14-work--2026-10-24)
for the acceptance matrix, remaining deliverables and reasons.

## 2026-10-24 - Claude skills join the shared repository directory

Moved all four Claude-local workflows into `.agents/skills`: `debug-issue`,
`explore-codebase`, `refactor-safely` and `review-changes`. Compared names, exact
content and workflow scopes with the eight existing shared skills; no duplicate
skill was added. Normalized frontmatter names and `SKILL.md`, replaced rigid graph
call/token rules with bounded evidence gathering and preserved execution approval
boundaries. Code review remains separate from increment/documentation verification.
Originals are hash-backed up under ignored
`.agent/skill-migrations/20261024-claude-to-shared/`; removed old Claude skill copies
and updated CLAUDE/tooling guidance. All 12 skills now have shared entrypoints.
Other Claude configuration and the existing staged index are preserved. Static
inspection only; no executable checks, application changes, staging or commit.

## 2026-10-24 - Shared repository skills replace Zoo-local copies

Reconciled both skills under `.roo/skills` with `.agents/skills`:
`manual-verification-handoff` was identical; `update-implementation-plans` retains
its current shared workflow. Removed the duplicate Zoo-local copies after saving
hash-checked originals in ignored `.agent/skill-migrations/20261024-zoo-to-shared/`.
AGENTS and tooling guidance identify `.agents/skills` as the shared owner; editor
rules continue linking there. Corrected the handoff execution-history link to
root ReleaseNotes. Application source, runtime contracts and roadmap statuses
are unchanged. Static inspection only; no executable verification or Git delivery.

## 2026-10-23 - I2/I3 coverage and documentation reconciliation

Added focused tests for real serialized outbox root/child candidate identity,
malformed/foreign/missing parent identity, claim ownership/release failures,
internal MANUAL cadence and approved-input compatibility, SYNC_SYMBOLS fallback
configuration, legacy status counters/terminal-state protection and sanitized
catalog dependency shapes. Extended the real
PostgreSQL preparation test to reload frozen candidate ownership. The null-config
regression reproduced `HashMap(null)`; producer message construction now uses an
empty map consistently without mutating the stored config.

Current execution flow, post-V14 database ERD, architecture/ownership/service
guidance, ADR, roadmap and skill links are reconciled. Operator triggering stays
deferred under TD-017. Added the portable shared plan-update skill because the
previous `.roo/skills` copy is Git-ignored. Clean build executed **357 tests / 59
suites**, zero failures/errors/skips; focused tests passed 19 cases. All 32 audited
critical components exceed the 80% line/branch gate. JobService is 95.12% / 88.76%,
outbox service 99.37% / 91.30%, and SyncSymbols/catalog 100% / 100%.
The seven-check local gate and static consistency evidence are recorded in
[Plan 030](docs/plans/030-static-graph-dispatch-planner.md#i2i3-coverage-and-documentation-reconciliation--2026-10-23).
Compact result: `PASS P14-I2-I3-coverage-docs-20261023 required=7 pass=7 fail=0 unknown=0 missing=0`.
I2 remains verification_pending, I3 pending; preparation stays false and all 32 cron
identities remain. No migration against retained databases, deployment, activation,
owner attestation or Git delivery is claimed.

## 2026-10-22 - I3.d operator job triggers deferred (local gate passed)

Owner deferred manual job triggering and request audit under TD-017. Source removes
the manual service/entity/repository/config, Console trigger forms/polling and
metadata-sync buttons. Catalog/execution and dataset reads remain. Old trigger/audit
routes return authenticated HTTP 410 `manual_trigger_deferred`. V14 drops only the
old manual audit table after old readers stop; no audit migration or JobRun schema
rewrite. Back up old history if rollback is needed. Internal MANUAL preparation
stays non-exposed; automatic cron/FIFO/guard and false preparation flag remain.
The seven-check format/test/coverage/build/typecheck gate passed: 341 Platform tests
across 55 suites and 27 Console tests across six files. Impacted controller/catalog
methods have 100% line and applicable branch coverage; V14 upgrade and fresh-startup
cases passed on isolated PostgreSQL. Static inventory retains all 32 canonical cron
identities until I4 admission safety; I2/I3 registry statuses remain unchanged.
No migration against retained databases, deployment, activation or commit.

## 2026-10-21 - Rejected-request audit accepted as technical debt

TD-017 records owner acceptance of deferring durable audit/reasons for requests
that never produce a committed JobRun. The earlier proposal to expand JobRun's
request-only lifecycle is no longer a prerequisite for current I3.d. API rejection
reasons, permissions and committed-run correctness remain required. The exact
legacy removal scope is awaiting clarification; no table/API has been removed.
Documentation only, with no verification execution or runtime activation.

## 2026-10-21 - I3.d manual cutover proposal (superseded by TD-017 decision above)

Plan 030 records the request/audit lifecycle gap between the current manual API and
sealed JobRun storage, the proposed additive cutover, recovery/compatibility tests,
cron inventory and deferred manual-table drop. Owner data-model approval is pending.
No schema/source change, verification execution, cron reduction or activation.

## 2026-10-20 - I3.c replay lock order (local gate passed)

Visible-run replay now locks the target definition before the run, matching fresh
preparation and preventing definition/run inversion during overlapping retries.
The new PostgreSQL regression reproduced an actual deadlock on the old Java source;
the repair passes both scheduled/manual variants with unchanged execution identity,
membership, cadence and fenced lease release. The five-check local gate passed:
29 focused PostgreSQL tests, 352 full Platform tests / 56 suites, no failures,
errors or skips. Preparation service coverage is 99.35% line / 91.67% branch.
A second static review found no additional issue within the changed replay path
and its definition/run/claim callers. Docs are synchronized; preparation remains
false and I2/I3 status is unchanged. No migration or activation is included.

## 2026-10-20 - I3.c progress lock repair (local gate passed)

V13 execution/outbox UPDATE guards now bypass membership locks when the complete
protected identity is unchanged. Structural changes retain membership guards and
sorted run locks. Added five PostgreSQL regressions, including real status/upsert
interleaving. The exact old migration reproduced `deadlock detected`; its failing
baseline is retained separately. The renewed five-check format/focused-test/full-test/
coverage/clean-build gate passed: 28 focused PostgreSQL tests and 351 full Platform
tests across 56 suites, zero failures/errors/skips. Directly impacted Java components
exceed 80% line/branch coverage; SQL uses an executed criterion matrix in Plan 030.
No Java service or aggregation lock changed. Preparation remains false, I2/I3 status
is unchanged, and no production migration or activation is claimed.

## 2026-10-19 - I3.c lock-safety repair plan (open finding)

Static review identifies a possible parent/run lock cycle between symbol-upsert
aggregation and child status handling. Plan 030 now scopes execution and outbox
progress fast paths, retained membership guards, deterministic PostgreSQL lock
tests and a renewed verification gate. Previous 346-test evidence does not cover
this interleaving. Planning only: no SQL/Java change, test/build/lint/format run,
activation or increment-status promotion.
See [repair plan](docs/plans/030-static-graph-dispatch-planner.md#i3c-lock-safety-repair-plan--2026-10-19).

## 2026-10-19 - Windows tooling launch review (local checks passed)

Contract launchers and formatter-test Git helpers now request hidden Windows
children. Root tools-test and verify use a direct Python launcher, preferring the
workspace interpreter and bypassing pyenv batch shims on Windows. The inspected
third-party graph runtime still starts Git without Windows creation flags; exact
ownership of the reported CMD tab is unconfirmed because process-tree access is
denied. No global configuration or installed package changed. The owner-approved
four-check gate passed (`WINDOWS-TOOLING-20261019`): changed-file formatting, 14
tooling tests through the new Python launcher, 7 CI-policy tests and 9 formatter
tests. Contract generation/breaking commands and full verify orchestration were
not executed; their launch flags remain statically inspected. Controlled owner
observation found no flash when Nx Cloud was disabled for the lightweight target.
Recorder Windows child defaults now disable Cloud/native runner/TUI, preserving
explicit overrides and leaving repo configuration/non-Windows CI unchanged.
Three new tests cover environment defaults, overrides and non-Windows behavior.
This does not claim every third-party tool or direct launch path is flash-free.

## 2026-10-19 - I3.c symbol-upsert membership review fix (local gate passed)

V13 now validates prepared parent ownership before the legacy NULL-run exemption,
rejecting unlinked child inserts and legacy row rebinding. Symbol-upsert keeps
writing symbol data but creates no new SYMBOL executions under prepared parents;
the frozen EXCHANGE children retain worker-status ownership. Legacy/untracked
upserts keep their existing behavior. Added SQL bypass, consumer retry, legacy,
empty-batch and failure regression cases. Renewed local format/test/coverage/clean
build passed: 346 tests across 56 suites, zero failures/errors/skips. Upsert behavior
has 100% line / 95% branch coverage; the preparation lookup has 100% / 100%.
No I3.d/I4 activation or status promotion. The preparation flag remains false.

## 2026-10-18 - I3.c bounded JobRun preparation (local gate passed)

Added gated target-path preparation, bounded producer fan-out and additive V13
execution/message closure. Dependencies are enqueued before the target in one
bounded transaction; retries reuse closed membership. The preparation flag remains
false; current scheduler/manual/FIFO/guard behavior stays active. No cron reduction,
manual-table removal, transport change or production activation is included.
The four-check local format/test/coverage/clean-build gate passed: 341 tests across
55 suites, zero failures/errors/skips, including 20 new PostgreSQL preparation
cases. Every critical changed component exceeds 80% line/branch coverage; SQL uses
an executed case matrix. I2/I3 statuses are unchanged. No CI/deployment or owner
attestation is claimed.
See [I3.c scope and gates](docs/plans/030-static-graph-dispatch-planner.md#i3c-bounded-preparation--2026-10-18).

## 2026-10-18 - I3.b JobRun persistence foundation (local gate passed)

Added forward-only V12 for JobRun requests, frozen scoped steps/predecessors and
nullable execution links, plus an inactive transactional snapshot repository.
Creation is bounded and atomic, request retries are idempotent, and sealed path
membership/request identity is protected from mutation. Snapshot reads use stored
identity/scope/membership rather than current static declarations. Legacy writers
retain NULL links; scheduled/manual, outbox, guard, Kafka and workers are unchanged.
Manual-table removal and target-driven preparation remain I3.c/d work. New pure
unit, PostgreSQL Testcontainers and real-application JPA mapping tests passed:
310 tests across 52 suites, zero failures/errors/skips, including 17 new cases.
Changed-file formatting and the dedicated Platform test, coverage and clean build
targets passed (`P14-I3b`: four required checks). The JaCoCo report shows critical
new Java components above 80% line/branch; SQL safety has explicit executed-case
mapping rather than numeric coverage. Clean build reran all 310 tests and produced
the application JAR. This is local evidence; no CI, deployment or owner attestation
is claimed. I2/I3 statuses are unchanged. See
[I3.b scope and gates](docs/plans/030-static-graph-dispatch-planner.md#i3b-persistence-foundation--2026-10-18).

## 2026-10-18 - Align tooling tests in CI and local verification

Added uncached `omni:tools-test` for Python tooling regression tests. CI sets up
Python 3.14.5 and runs this target with the existing CI-policy and formatter tests
before stack selection. Local `omni:verify` records all three tooling targets in
its required-check manifest, preserving the existing service/integration checks.
No Java format enforcement or production runtime behavior is introduced. Local
Nx execution passed 11 tooling tests, 7 CI-policy tests and 9 formatter tests;
format evidence is recorded under `TOOLING-WORKFLOW-20261018`. GitHub Actions
execution and a full `omni:verify` run are not claimed. This workflow/tooling
change is committed separately from I3.a.

## 2026-10-18 - Hide Windows verification child consoles

The check-result runner now requests `CREATE_NO_WINDOW` on Windows; the Gradle
and changed-file formatter launchers set Node's `windowsHide` option. Commands,
exit codes and log streaming remain unchanged. The runner regression expectation
includes the platform-specific creation flag. This targets console flashes from
these repository launchers; external launchers and CPU/RAM usage are unaffected.
The owner-requested sequential verification passed under
`WINDOWS-HIDDEN-CONSOLES-20261018` (required=4/pass=4): 11 Python tooling tests,
9 formatter routing tests, changed-file formatting including 13 Java files, and
293 Platform tests across 50 suites with zero failures/errors/skips. This includes
the PostgreSQL startup Testcontainers test. Platform execution took about 2m50s;
three cached-context shutdowns each waited for a 30-second PostgreSQL connection
timeout after the database closed. That teardown issue remains unresolved.
The owner subsequently reported no visible CMD flashes during this run. UI lag
has not been measured independently. No runtime service, contract, persistence,
deployment or roadmap status changes are introduced.

## 2026-10-18 - Changed-file Java formatting support

Root `omni:format` now routes selected Platform Java source/test files through the
new uncached `platform:format` target. An isolated Gradle configuration pins
google-java-format 1.29.0 with JDK 21 and AOSP 4-space formatting; it does not extend
runtime/test classpaths or require a root Prettier upgrade. Import order, unused
imports, string literals and Javadoc are preserved. Selection retains staged,
unstaged/untracked, ignore/path boundaries and bounded JSON transport. New routing
tests cover unknown-parser retention, ownership, ignores, batching and failures.
The owner-requested root format run passed, including all 13 selected Java files
through `platform:format`; no compile/test task was invoked by formatting. An initial
run exposed a CLI flag spelling mismatch; it failed visibly and passed after using
the pinned formatter's supported `--skip-removing-unused-imports` flag. Evidence is
recorded under `OMNI-JAVA-FORMAT-20261018`. The subsequent owner-requested
`WINDOWS-HIDDEN-CONSOLES-20261018` run passed all 9 routing regression tests and
repeated changed-file formatting successfully. The earlier Prettier-only PASS
covered text files only. No full increment verification, Java format CI gate or
roadmap status promotion is claimed.
Developer/Platform/CI docs are synchronized. Existing architecture, ADR, flow,
Kafka/data-lake/database/deployment/index/agent guidance remain valid because no
runtime contract or documentation file inventory changes. See
[formatting scope](docs/development/001-where-to-change.md#formatting-scope).

## 2026-10-18 - Unused topology and Telegram compatibility adapters removed

Removed four topology JSON/list adapters and the old Telegram properties constructor
after inventory found only test callers for those entry points. Topology tests now
use typed declarations with JSON baseline parsing restricted to test source; the
three affected Telegram tests pass rateLimit explicitly with unchanged null/default
semantics. Active topology startup, canonical properties binding, transport, schemas,
seed config and dispatch/notification behavior remain unchanged in the intended scope.
The approved focused startup rerun passed (1 test, zero failures/errors/skips;
`P14-I3a-cleanup-20261018` required=1/pass=1). It compiles all migrated test callers
but does not itself execute those unit tests or close the full coverage/regression/build gate.
The subsequent owner-requested affected unit run passed **109 tests in 13 classes**,
zero failures/errors/skips, through `P14-I3a-unit-20261018` required=1/pass=1. It covers
topology/resolver, planner/backlog, seeds and related Telegram/notification tests;
no source repair was needed. Full regression/attributable coverage/build remain pending.
I2 remains `verification_pending`, I3 `pending`. See
[cleanup evidence](docs/plans/030-static-graph-dispatch-planner.md#unused-compatibility-adapter-cleanup--2026-10-18).

## 2026-10-18 - I3.a PostgreSQL Testcontainers startup test locally passed

Added `PlatformStartupPostgresTest` using the actual Platform application, real
Flyway migrations, ephemeral PostgreSQL and two successive application contexts.
It checks HTTP readiness, seeded identity/config/typed-edge parity, UUID stability,
and preservation of scheduling/activity/claim fields during reseeding after restart.
Scheduled jobs, Kafka listeners and outbound storage/notification work are isolated
by test-only wiring. Existing Testcontainers dependencies and Platform Nx targets
are reused; production code/configuration and Docker/Compose are unchanged.
The owner-approved focused `platform:test` run passed: 1 test, zero failures/errors/
skips, including both application boots. The separate narrow `check_result` gate
`P14-I3a-startup-20261018` reports required=1/pass=1. Initial cache/Cloud failures were
resolved by using the existing Gradle user cache and disabling Nx Cloud for the run;
no source repair was needed. This is isolated local startup evidence, not full
I3.a coverage/regression/build, CI, Docker-image or live-provider verification.
I2 stays `verification_pending`, I3 stays `pending`. See
[Plan 030](docs/plans/030-static-graph-dispatch-planner.md#i3a-testcontainers-startup-regression--2026-10-18).

## 2026-10-17 - P14-I3.a typed static dependencies, pre-cutover source

Owner requested documentation corrections and the bounded I3.a checkpoint.
`StaticDefinitionDependencies` now owns immutable definition-level predecessors;
`StaticJobTopologyProvider` constructs its existing topology API from this typed
source and `RequiredPathResolver` has a typed input with unchanged v1 output.
Legacy seed JSON and deprecated custom-catalog adapters remain for compatibility
and parity until the documented caller/removal gates pass. Added whole-catalog
edge/path parity, scope, strategy-isolation and invalid-declaration tests.
Test/coverage/build have NOT RUN; earlier I1/I2 PASS and attestation do not verify
these edits. I2 stays `verification_pending`, I3 stays `pending`; no I3.b schema,
JobRun activation, scheduler/outbox behavior, transport or migration change.
Corrected the current snapshot to I4 dispatcher safety / P13 dependency ownership
and the backfill index to the current Plan 028 hold/reuse boundary.
See [Plan 030](docs/plans/030-static-graph-dispatch-planner.md#i3a-pre-cutover-source--2026-10-17).

## 2026-10-17 - Changed-file workspace formatting (verification pending)

`nx run omni:format` now selects staged, unstaged and untracked files by default;
`--all` selects the Git workspace inventory. Both modes honor `.prettierignore`
and skip deleted/non-regular files. Prettier handles supported files; Python files
use their owner's Nx lint-fix configuration with an explicit file list. No automatic
staging. Added selection regression tests and their CI invocation; tests and the
new formatter have not yet been executed. Existing CI verification evidence remains
historical for its original scope. See [formatting scope](docs/development/001-where-to-change.md#formatting-scope).

Python full-project and changed-file fix pipelines now apply `check --fix-only`,
then format, then strict lint, so an unfixable E501 does not skip the formatter.
Remaining violations still fail the final check. The 88-column policy is preserved;
long comments/strings may require manual wrapping. This adjustment is not yet
verified by an executed lint/format command.

## 2026-10-17 - CI quality gate maintenance (verification pending)

CI source now passes immutable event-specific contract baselines and fails when
compatibility cannot be checked. Conservative cross-service selection supplements
Nx for backend/shared/configuration/persistence/tooling changes. Added a separate
Ingestor publication integration job, locked Python sync targets, an always-evaluated
`CI Quality Gate`, report uploads, timeouts and cancellation of superseded runs.
With explicit owner approval on 2026-10-17, the local `omni:ci-policy-test` target
passed 7 tests and `ingestor:test-integration` passed 2 tests, with zero failures/skips.
The policy rerun disabled unavailable Nx Cloud connectivity; integration used a
workspace-local uv cache and `UV_LOCKED=true`, reporting a pytest cache-write warning
and an Nx Cloud connectivity warning while exiting zero. No full verification or
Actions run is claimed; branch protection has not been inspected or changed.
Attributable coverage gating remains follow-up work. No roadmap increment status,
runtime contract or deployment changes. See [CI policy](docs/development/004-ci-quality-gate.md).

## 2026-10-17 — P14-I2 evidence and documentation reconciliation

Renewed local verification was executed on 2026-10-16 with explicit owner approval:
Platform test, coverage and clean build all passed through the existing check_result
gate (required=3, pass=3, fail=0, unknown=0, missing=0; exit-code evidence).
HEAD: `b50a1063d5aa13ff9eeb976a0dd122d7bc008603`, branch `WIP`.
Clean build executed 287 tests with zero failures/errors/skips, including 11 resolver
tests. Resolver coverage is 100% line / 95.83% branch; every relevant critical component
exceeds 80% line/branch. [Plan 030](docs/plans/030-static-graph-dispatch-planner.md#p14-i2-implementation-handoff--2026-10-15-locally-verified-verification-pending)
records the feature/source/test matrix, per-class coverage and artifact location.

This documentation-only update reconciles stale I2/I3/I4 descriptions in the plan,
roadmap, indexes and release summary: I2 static handoff, I3 JobRun preparation,
I4 guarded admission, I5 diagnostics, I6 graph-specific operations handoff. Earlier
backlog/cohort verification and owner attestation remain historical. No source,
contract, migration, runtime behavior or product decision changes; no new tests run
on 2026-10-17, owner attestation, CI, deployment or live-runtime pass is claimed.
I2 remains `verification_pending` and I3–I6 remain `pending`; this synchronization
does not itself promote completion or dependent readiness.

## 2026-10-15 - P14-I2 static definition-path handoff locally verified

Added a pure, inactive version-1 `RequiredPathResolver` and focused tests. It follows
individual seed definition dependencies using the verified I1 topology for validation
and deterministic ordering; ambiguous upstream nodes require explicit caller bindings,
including multiple selected definitions. Exact scoped capabilities and edge mappings
are mandatory, with unsupported modes rejected rather than silently expanding fan-out.
Bounded closure returns dependency-first scoped definition/node/predecessor paths only.
No default runtime capability, Spring bean, JobRun/schema, FIFO outbox, guard, claim,
Kafka, worker, manifest or storage change. Earlier backlog/planner scaffolding is retained
as a documented DEPRECATION CANDIDATE with callers/removal gates in Plan 030. Revised
P14-I2 remains `verification_pending`; I3 remains `pending`. Test, coverage and build are
PASSED through the approved `npx nx run platform:test`, `npx nx run platform:coverage`
and `npx nx run platform:build` gate. Compact conclusion: `PASS P14-I2 required=3
pass=3 fail=0 unknown=0 missing=0 sources=exit_code`. All 11 resolver tests passed;
attributable resolver coverage is 100% line / 95.83% branch, with coverage/test XML
preserved before the clean build. Plan 030 records the focused matrix and static audit.
No new owner attestation, CI, runtime or deployment is claimed. Historical backlog-only
PASS/attestation does not attest this revision. Existing owner changes are preserved.

The dated P14-I2/I3 scheduling and ownership statements in entries below are historical:
the canonical 2026-10-15 sequence is I1 topology → I2 static handoff → I3 JobRun
preparation → I4 guarded admission → I5 diagnostics → I6 operations handoff. Historical
PASS results and attestations are preserved without being promoted to current evidence.

## 2026-10-13 — Parent-based dependency discovery and deferred extraction

Clarified Plan 030 discovery: PENDING executions -> persisted parent groups -> parent execution's job definition -> dependency declarations -> existing static graph mapping. Completion still requires related upstream/child execution evidence beyond the pending discovery set. TD-012 now records deferred extraction into a generic immutable static dependency snapshot, with parity tests and one-authority cutover required; it is not a P14 prerequisite. No source, transport, schema, outbox status or runtime behavior is changed by this documentation update.

## 2026-10-13 — Execution-centered cohort planning revision

Owner clarified Plan 030: the static job-type DAG is a map populated from execution histories and existing parent–child membership by business group, business date and correlated run. Send remaining upstream work while earlier batches execute, then wait for all required upstream executions to succeed before advancing; BANKS and REAL_ESTATE remain independent inside one node. Existing dispatcher dependency guard retains dataset READY and exact-version checks. No new outbox processing status, execution DAG, or planner metadata evaluator is approved. Symbol-level grouping is a future TODO. Current outbox-only summary/planner must be reimplemented; P14-I2 remains verification_pending and P14-I3 pending. Existing checks/coverage/attestation are historical and do not verify the revised scope. This change updates planning/flow documentation only; no source implementation or executable verification is claimed.

## 2026-10-12 — P14-I2 scope correction awaiting renewed verification

Owner retained the original plan: added first-dispatchable selection on every root path, join deduplication, and explicit caller-supplied snapshot-age policy. Incomplete, too-old and future-dated snapshots yield no selections; the age limit is inclusive and must be positive. Focused branch/join and freshness-boundary tests were added but NOT RUN. P14-I2 is verification_pending; P14-I3 is pending. Earlier passing checks, coverage and owner attestation below apply only to the prior source and do not verify these corrections. Planner remains inactive; no contract, database, deployment or worker behavior changes.

## 2026-10-12 — P14-I2 snapshot planner verified

P14-I2 completed its approved local Platform test, coverage, and build gate: all three required checks passed. Attributable JaCoCo coverage for the new critical components was 95–100% line and 83.3–100% branch; the PostgreSQL backlog projection method reached 100% line and branch coverage. Owner attestation `OWNER_VERIFIED P14-I2 verified_by=tanlocit9`, recorded at `2026-10-12T00:07:37+07:00`, is bound to summary SHA-256 `afacc8b02a7216de87631fbab178207dbe860bb869c3e560858a0478a2902255`. P14-I2 is `completed`; its sole prerequisite is completed, so autonomous P14-I3 is `ready` with no active module conflict after the P8-I4/P9-I4 pause. The planner remains inactive. No CI, merge, deployment, production, query-load, stale-age rejection, or live-runtime proof is claimed; P14-I3 owns scoped candidate integration, freshness/fallback policy, and final guard/claim/fencing safety evidence. Shutdown-hook Hikari warnings remain observed, not resolved.

## 2026-10-11 — Java static-analysis and Sonar debt classification

Added TD-015 to record confirmed Java code-quality/tooling findings: one native JPA raw-list to `List<UUID>` warning, a broader native-query mapping inventory, three explicit unchecked-suppression boundaries, and Java 21/Lombok IDE constructor diagnostics that were narrowly replaced with explicit constructors where reproduced. Repository inspection found no SonarQube/SonarCloud plugin, configuration, declared Nx target, quality profile, baseline, credentials contract, or CI gate. Sonar status is therefore `NOT RUN / TOOLING UNAVAILABLE`, not passing or failing. TD-015 defines bounded adoption, remediation and closure criteria without blocking P14 unless a concrete correctness/security defect is established.

## 2026-10-11 — P14-I2 snapshot planner source implementation

Implemented the inactive P14-I2 Platform backlog snapshot and pure planner source. A bounded read-only PostgreSQL projection groups PENDING scheduler-outbox rows by persisted job-definition scope without loading payloads or changing claims. Immutable snapshots record capture time, completeness, and mutually exclusive dispatchable/retry-delayed/in-flight counts; truncated snapshots fail closed. The deterministic planner selects the first dispatchable node per root path, preserves multiple definition scopes per node, reconciles shared descendants once, allocates bounded round-robin quotas, and returns a caller-owned non-persisted root cursor for baseline no-starvation. Focused unit and PostgreSQL tests were added but not executed. Dispatcher, dependency readiness, claim/fencing, Kafka, manifests, storage, schemas, configuration, and worker behavior remain unchanged. P14-I2 moved from `ready` to `verification_pending`; P14-I3 remains pending.

## 2026-10-11 — P14-I1 static topology verified

P14-I1 completed its owner-approved local verification gate: `platform:test`, `platform:coverage`, and `platform:build` passed. Attributable JaCoCo evidence met the 80% line/branch threshold for every changed critical class; topology classes ranged from 93.3–100% line and 83.3–100% branch coverage, while seed/config synchronization classes reached 93.5–99.4% line and 91.3–100% branch coverage. Owner attestation `OWNER_VERIFIED P14-I1 verified_by=tanlocit9` is bound to summary SHA-256 `77c59cef1535dfda4cf3c84d581e6ca3a715ede604b2228e32b20ef6309a2ad4`. P14-I1 is `completed` and P14-I2 is `ready`. This is local verification only; no CI, commit, merge, deployment, provider, production, migration, load, or live-runtime evidence is claimed.

## 2026-10-10 — P14-I1 static topology source implementation

Implemented the Platform-local immutable static topology boundary from existing job-definition seed declarations. Stable kebab-case logical node keys map every `(source, jobType, cronExpr)` definition identity to its `JobType` node, including many definitions sharing one type. The topology validates unknown/unmapped/ambiguous definitions, duplicate/self edges, cycles and graph bounds; exposes deterministic roots, topological order, bounded ancestors/descendants in both directions, and Mermaid diagnostics. Focused unit tests were added but not executed. No Kafka/protobuf, manifest/readiness, dataset path, database, configuration, public API, planner, dispatcher, claim/fencing or worker behavior changed. P14-I1 moved from `ready` to `verification_pending`; P14-I2 remained pending until the approved verification gate completed.

## 2026-10-08 — Static Graph & DispatchPlanner epic planning

Owner promoted the bounded static-graph dispatch design into active Milestone 1 Plan 030 with pending stories P14-I1 topology/validation, P14-I2 snapshot-based pure planning, and P14-I3 dispatcher integration. Source and code-graph review confirmed reusable Platform dependency-registry/guard, candidate-service/repository, atomic claim/fencing, and seed-declaration boundaries; no P14 runtime implementation is claimed. Plan 028 may reuse P14-I1 topology without waiting for P14-I2/P14-I3. Plan 029 basic operations remain independently deliverable; only graph-specific presentation waits for P14-I2. Persisted graph, expanded provider policy, and advanced fairness remain deferred. Existing statuses and historical evidence were preserved; no build, test, lint, format, runtime verification, or commit was performed.

Owner then prioritized Static Graph as the active delivery path: P14-I1 is `ready`, followed by P14-I2 and P14-I3. P4-I3 is `superseded` rather than completed; TD-014 retains its unclosed evidence, and all dependency-aware READY/WAITING/BLOCKED, no-starvation, claim/fencing, retry, compatibility, migration, fallback, and runtime invariants transfer to mandatory P14-I3 acceptance. TD-013 retains unused blocked-job tracking and optional absent evaluators; TD-007 continues to own executor/admission/load risk. On 2026-10-10, P8-I4 and P9-I4 were paused from `in_progress` to `pending`, preserving source/evidence/acceptance while handing off active `apps/core` ownership to P14-I1. No source implementation, executable verification, or completion claim is added by these scheduling decisions.

## 2026-10-07 — Field/DTO impact review and bounded tasks

Reviewed delivery-bearing plans 011/012/013/014/021/022/023/024/027/028/029 against declared contracts and canonical scheduling. Added cross-plan field/DTO inventory, change-kind/impact/behavior tables and bounded task boundaries; candidate types/names/transport remain unresolved until source/contract reconciliation. Phase 13 task splitting preserves all IDs/dependencies/acceptance criteria and isolates startedAt semantic cutover from additive timing and read UI. Idle observed-duration remains a proposal, not an authoritative field contract. Corrected navigation classifications and stale reactivation wording. No runtime implementation, verification, status promotion or schema approval is claimed.

This root-level record replaces the former roadmap execution ledger and the dated
status-reconciliation note. It records durable delivery and verification milestones;
current scheduling metadata remains canonical in
[`docs/plans/roadmap/implementation-increments.md`](docs/plans/roadmap/implementation-increments.md).

## Evidence semantics

- `completed` means the increment met the evidence rules applicable when it was
  accepted. Current verification policy additionally requires cross-service blast-radius
  reconciliation and attributable coverage for changed and directly impacted behavior.
- `source present` and `locally verified` do not imply CI, deployment, provider, or
  production verification.
- Pull requests, commits, and CI are traceability evidence unless an increment declares
  them as explicit delivery gates.
- Historical entries are not current scheduling metadata and do not override the
  canonical increment registry.

## Planning revision — 2026-10-07

Owner requested P4-I3 verification then P13-I1/P13-I2/P13-I4 before the remaining MVP evidence queue. P13-I4 no longer waits for Data Health. P13-I3 caches bounded scan runs/results in Query Service memory only, with TTL, size limits, exact-version keys, refresh, and explicit cache-loss behavior. Calendar/lifecycle classifications retain an owner-decision gate. No runtime implementation, test pass, or completion-status promotion is claimed.

## Debt review and follow-up deferral — 2026-10-07

Owner moved P10/P11/P12 follow-ups into owner-gated technical debt; existing evidence statuses remain unchanged. Reviewed TD-001 through TD-010 against targeted source, kept TD-006 historical/closed as written, recorded partial resolution in TD-008, and added TD-011 for feature deferral. Added source-local TODO references only at confirmed current gaps and a priority index/Mermaid source. Startup Ingestor getmany() drops returned batches in source; potential runtime loss remains unverified. No executable checks or runtime behavior changes are claimed.

## Current delivery snapshot

| Area                                     | Current state                                                 | Evidence boundary                                                                                                                                     |
| ---------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Scheduler claim and transactional outbox | Completed through P1-I2                                       | PostgreSQL concurrency and publish-recovery evidence recorded                                                                                         |
| Execution identity hard cutover          | P1-I4 completed                                               | Exact-head CI and migration harness were recorded; no production cutover claimed                                                                      |
| Canonical sector writer                  | P1-I3 `verification_pending`                                  | Source and earlier local/CI evidence exist; current impact-to-test and attributable coverage evidence is incomplete                                   |
| Proto contract foundation                | P2-I1 completed; later migration superseded                   | Initial schemas and Buf checks recorded; superseded work requires owner reactivation                                                                  |
| Dataset date normalization               | P3-I4 completed                                               | Local project checks and exact-head CI recorded                                                                                                       |
| Dependency guard                         | P4-I1/P4-I2 completed; P4-I3 `superseded`                     | Source baseline retained; TD-014 preserves unclosed evidence and P14-I4 owns final planner-integrated safety proof                                    |
| Console job operations                   | P7-I1–P7-I3 completed                                         | Platform/Console checks and CI recorded                                                                                                               |
| Notifications                            | P8-I1/P8-I2/P8-I5 `verification_pending`; P8-I4 `pending`     | P8-I4 source/local evidence retained; paused to release active apps/core ownership for P14                                                            |
| Intraday EOD                             | P9-I1 `verification_pending`; P9-I4 `pending`                 | P9-I4 source/local evidence retained; paused until dependencies and post-P14 ownership permit resumption                                              |
| Realtime foundation                      | P10-I1/P10-I2 `verification_pending`; P10-I0/P10-I3 blocked   | Provider-independent local checks exist; live VCI capability/runtime evidence is absent                                                               |
| Cross-service observability              | P11-I1–P11-I5 pending                                         | Deferred, owner-gated under TD-011; historical dependencies retained                                                                                  |
| Worker throughput and writer batching    | P12-I1–P12-I4 pending                                         | Deferred under TD-009/TD-011; preserve evidence and proposed dependencies                                                                             |
| Operator trust Console                   | P13-I1–P13-I4 pending                                         | P13-I1 follows completed P14-I4/P7-I3 for truthful final dispatcher stages; calendar/lifecycle evidence or narrowed classifications remain unresolved |
| Static Graph & DispatchPlanner           | P14-I1 completed; P14-I2 verification_pending; P14-I3 pending | Renewed static-handoff test/coverage/build PASS on 2026-10-16; docs reconciled 2026-10-17; no runtime activation/status promotion                     |

## Release history

| Date          | Scope                       | Result                                      | Durable evidence and limitations                                                                                                                                                                                                                                   |
| ------------- | --------------------------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-08-12    | P0-I1, P0-I2, P1-I0, P1-I1  | Completed                                   | PR #7 and successful CI established due-query, workspace, ADR, and claim foundations.                                                                                                                                                                              |
| 2026-08-13    | P1-I2                       | Completed                                   | PR #8; PostgreSQL scheduler/outbox concurrency and publish-recovery tests passed.                                                                                                                                                                                  |
| 2026-08-14    | P2-I1                       | Completed                                   | PR #9; Buf format, lint, build, breaking, generation, and artifact checks passed.                                                                                                                                                                                  |
| 2026-08-20–23 | P3-I1/P3-I2                 | Historical local evidence; later superseded | Manifest and MinIO checks were recorded, but failed external CI and incomplete gates prevented completion before the MVP deferral.                                                                                                                                 |
| 2026-08-25    | P4-I1/P4-I2 and P7-I1–P7-I3 | Completed                                   | Platform/Console verification and CI run #149 passed.                                                                                                                                                                                                              |
| 2026-08-25    | P3-I4                       | Completed                                   | Date normalization and READY-last rewrite checks passed locally and in exact-head CI run #154.                                                                                                                                                                     |
| 2026-08-29    | P1-I4                       | Completed                                   | Schema-only migration harness, owning-project checks, and exact-head CI run #33095851356 passed; deployment/production cutover was not claimed.                                                                                                                    |
| 2026-09-05–09 | P8-I1/P8-I2                 | Locally verified; `verification_pending`    | Platform test/build evidence and focused regressions were recorded; live Telegram and current attributable coverage evidence remain incomplete.                                                                                                                    |
| 2026-09-06–22 | P8-I4                       | Source present; `in_progress`               | Analyzer, Platform, Query Service, and Console local checks passed; dependency and current coverage gates remain.                                                                                                                                                  |
| 2026-09-10–12 | P9-I1/P9-I4                 | Source present; evidence incomplete         | Owning-project local checks passed; provider, MinIO/runtime, deployment, and production evidence were not established.                                                                                                                                             |
| 2026-09-12–13 | P10-I1/P10-I2               | Locally verified; `verification_pending`    | Strict tick, replay, archive, rebuild, bars, and reconciliation checks passed in py-common; configured publication and runtime evidence remain absent.                                                                                                             |
| 2026-09-19–27 | P8-I5                       | Source present; `verification_pending`      | Durable notification outbox, retry, fencing, and manual handoff source passed shared Platform test/build; migration and live-provider evidence remain incomplete.                                                                                                  |
| 2026-09-26–27 | P4-I3                       | Source present; `verification_pending`      | Dependency-aware outbox source and focused tests passed shared Platform test/build after repairs; attributable coverage and migration/runtime evidence remain incomplete.                                                                                          |
| 2026-09-21    | Active MVP ordering         | Owner-approved ordering                     | P8-I1 → P8-I2 → P8-I4 → P8-I5 → P9-I1 → P9-I4 → P4-I3 → P1-I3. No status was promoted by this ordering decision.                                                                                                                                                   |
| 2026-10-06    | Phase 13 operator trust     | Owner-approved planning scope               | Added pending P13-I1–P13-I4 for truthful stages/daily throughput/outbox publish ETA, manual EOD Data Health, and fixed Console order. P13-I1 now gates P12-I1; no implementation or verification is claimed.                                                       |
| 2026-10-08    | Plan 030 / P14-I1-P14-I3    | Owner-approved active epic                  | Promoted static topology, snapshot planning, and dispatcher integration into separate pending stories. Plan 028 waits only for P14-I1 when using topology; Plan 029 graph presentation waits for P14-I2. No status promotion or runtime implementation is claimed. |
| 2026-10-10    | P14-I1 static topology      | Source present; `verification_pending`      | Added immutable topology, seed-derived mappings/edges, validation, traversal, diagnostics and focused tests. Executable checks and attributable coverage were not run; P14-I2 remained pending.                                                                    |
| 2026-10-11    | P14-I1 verification         | Completed; P14-I2 promoted to `ready`       | Local Platform test/coverage/build passed; per-class coverage exceeded 80% line/branch; owner attestation recorded. No CI/deployment/runtime claim.                                                                                                                |
| 2026-10-11    | P14-I2 snapshot planner     | Source present; `verification_pending`      | Added inactive bounded projection, completeness-aware snapshot, pure planner, root cursor and focused tests. Executable checks and attributable coverage were not run.                                                                                             |

## Reconciled architecture decisions

### Execution identity

The P1-I4 cutover uses required generic scheduler persistence fields `workType` and
`workKey` without replacing semantic domain fields in commands. Domain fields such as
`symbolKey`, `sectorKey`, and `exchangeKey` remain domain inputs. The cutover requires
drain/snapshot/manual-history handling and does not authorize a compatibility bypass.

### Dataset publication

Immutable version artifacts are published and validated before replacing `READY.json`.
Failures preserve the previous READY pointer, and dependency approval uses exact
`dataVersion` lineage where required.

### Dependency enforcement

P4-I1/P4-I2 established dependency policies and scheduler enforcement. P4-I3 moves the
final READY/WAITING/BLOCKED decision to claimable outbox dispatch while preserving
fencing, no-attempt WAITING behavior, terminal BLOCKED behavior, and approved input
lineage.

### Deferred and superseded work

The MVP audit superseded unfinished Proto migration, expanded manifest/metadata work,
portable deployment hardening, broad Console/query expansion, P8-I3, P9-I2/P9-I3,
and P9-I5. P10 live provider discovery/runtime remains blocked. These items require an
explicit owner decision before reactivation.

## Where to look next

- Current phase/increment status: [`docs/plans/roadmap/implementation-increments.md`](docs/plans/roadmap/implementation-increments.md)
- Compact roadmap: [`docs/plans/roadmap/README.md`](docs/plans/roadmap/README.md)
- Verification and automation policy: [`docs/plans/roadmap/automation-rules.md`](docs/plans/roadmap/automation-rules.md)
- Cross-phase definition of done: [`docs/plans/roadmap/cross-phase-rules.md`](docs/plans/roadmap/cross-phase-rules.md)
- Supporting plan index: [`docs/README.md`](docs/README.md)

## Maintenance rule

Append only meaningful implementation, verification, release, deferral, and owner
policy milestones. Do not duplicate the full increment registry here, and do not use
this file to change status, dependency, or execution order. Update the canonical
registry first, then add a concise historical release note when durable evidence or a
material decision changes.
