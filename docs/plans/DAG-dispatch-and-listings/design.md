# DAG · Static Graph & DispatchPlanner

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

<a id="eod-listing-history-follow-up"></a>

## EOD listing history and historical backfill

DAG-11 implements the listing timeline, one-click VSDC acquisition and dated
resolver locally. Retained-environment verification remains open. DAG-12
depends on DAG-11. The [owning records](increments.md) define status and
dependencies for the [generated registry](../registry.md).
General BFL rollout and manual job triggering remain deferred.

### Goal

Resolve each business date in an EOD backfill to the exchange where the security
was eligible to trade. Platform owns current and historical listings, Work
Expansion and admission.
The existing Ingestor consumes the current EOD command as published.

### Outcome

DAG-11 delivers VSDC current-market observations and historical transfer
events from Ingestor to Platform through Kafka. Platform validates the evidence,
including exchange notices for session boundaries, and stores one PostgreSQL
listing timeline per security. DAG-12 expands covered dates using that timeline
and prepares exact-day EOD work through Platform's existing claims and outbox.
The first slice admits only work with a compatible, accepted, non-empty
VERSIONED merge base.

### Provider evidence

- The [VSDC securities directory](https://vsdc.vn/vi/is) exposes ticker, ISIN,
  security name, trading venue and status for the current observation. A
  read-only form submission on 2026-12-10 returned the first 10 of 1,625
  effective equity records for HOSE, HNX and UPCOM.
- The [VSDC transfer table](https://vsdc.vn/vi/tra-cuu-thong-ke/TK_MACK_CHUYENSAN?tab=4)
  displayed an issuer/ticker lookup, pagination controls and 10 of 884 records
  when inspected. The HIO row linked to [notice 202191](https://vsdc.vn/vi/ad1/202191).
  Read-only form submissions on 2026-12-10 returned pages 1 and 2, with 10
  rows each. Both sources use the website's session-bound form and pagination.
  A supported bulk export or API, the final page and full catalogue retrieval
  remain unverified. [PID's July 28, 2015 notice](https://vsdc.vn/vi/ad1/28394)
  is an observed historical example. Earliest coverage and continuity remain open.
- MZG moved from UPCOM to HOSE. The [last UPCOM session was June 19](https://www.phs.vn/quan-he-co-dong/lan-song-roi-san-upcom-thang-62026-sang-loc-tu-nhien-hay-buoc-dem-nang-hang/6410670),
  the [VSDC effective date was June 23](https://vsdc.vn/vi/ad/197138),
  and [HOSE confirmed July 2 as its first session](https://staticfile.hsx.vn/Uploads/UploadDocuments/2473763/20260625%20-%20MZG%20-%20TB%20vv%20niem%20yet%20va%20ngay%20giao%20dich%20dau%20tien.pdf).
- A read-only VCI chart request for MZG returned HTTP 403. The existing VCI
  adapter has no EOD implementation. Read-only requests to the VND price
  endpoint with ticker MZG returned HTTP 200 and reported `floor`=`UPCOM`
  on June 19 and `HOSE` on July 2. No June 23 row was returned. Use exchange
  evidence to classify that gap.
- For July 2, VND returned 188 rows when requested with the existing-partition
  limit. Exact-day filtering retained the one HOSE row. With the empty-partition
  limit of 10,000, VND returned 506 rows, and applying the current date cutoff
  retained 397 UPCOM rows and one HOSE row. These were read-only HTTP checks
  with filtering outside the worker. No Omni job or output publication ran.

<a id="listing-history-work-items"></a>

### Field/DTO Inventory and Bounded Delivery

| Task                                   | Owner and surface                                                                                  | Change and compatibility                                                                                                                                                                                                                                                                                                                                          |
| -------------------------------------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DAG-11.a — Sync VSDC listing evidence  | Console, Platform command, Kafka and Ingestor                                                      | Fetch the current directory and historical transfers on an operator request. Publish bounded normalized batches containing original fields, source URL, optional notice ID and retrieval time. Preserve stable event IDs on replay.                                                                                                                               |
| DAG-11.b — Persist listing timeline    | Platform and forward Flyway migration under `database/migrations`                                  | ADD, HIGH. Candidate fields are stable `security_id`, verified ISIN, listing ID, exchange and code, confirmed coverage for closed and current periods, and interruption evidence. Store `vsdc_effective_date` separately from nullable last/first session dates (`date`). Enforce non-overlap for a security and unambiguous use of an exchange/ticker on a date. |
| DAG-11.c — Dry-run and apply           | Platform internal import                                                                           | ADD, HIGH. Report valid, duplicate, conflicting, incomplete and out-of-scope events. Pin the reviewed input by digest and revalidate before applying. Reconcile observations, close and open periods, and record interruptions transactionally. Identical evidence replays as a no-op for confirmed periods. Preserve disagreements for review.                   |
| DAG-11.d — Resolve by date             | Platform internal resolver                                                                         | DERIVED, HIGH. Resolve `(security_id, businessDate)` to a confirmed listing, confirmed no-trade interval, or `UNKNOWN` with evidence references. An optional exchange filter restricts the confirmed listing per date. Use current and closed periods from the same timeline. Keep the `symbols` projection on its existing write path.                           |
| DAG-12.a — Prepare historical EOD work | Platform `WorkExpansion`, `GraphWorkExpansion`, request validation and `SyncStockPriceJobProducer` | SEMANTIC, HIGH. Reuse the resolver for an internal preview and preparation fixture. Freeze membership, listing evidence/version and the resolved `symbolKey` with the accepted intent. Preserve older intent decoding and replay. Reuse the current EOD command and `businessDate`.                                                                               |
| DAG-12.b — Guard claim and publish     | Platform admission, VERSIONED storage authority and existing outbox                                | SEMANTIC, HIGH. Check usable merge-base evidence at preparation and revalidate at claim before outbox publication. Freeze the accepted base for the attempt. Missing, empty, unpinned, incompatible or unproven bases wait. Deployable cold-start handling needs its own scope decision.                                                                          |

#### DAG-11 — Import and resolve current and historical listings

[V28](../../../database/migrations/V28__create_reviewed_listing_timeline.sql) adds
Platform-owned security IDs, immutable listing IDs, evidence receipts and
revisioned facts, including the `security_listing` table. The internal
`ListingTimelineImporter` accepts reviewed input
with stable event IDs. `dryRun` takes a read-only snapshot and simulates earlier
accepted events in batch order. `apply` revalidates the selected plan while
holding a transaction advisory lock and commits each event and its facts together.
The import event carries the unique positive revision, and revision zero denotes
empty history. A retry of a committed event returns its original revision. A stale
plan requires a new review. The resolver reads the exact pinned revision and
returns the evidence event ID when a day is confirmed. The plan is an in-process
object. After a process restart, prepare a fresh dry-run from the same stable
event IDs and review the remaining events. An ISIN disagreement goes to review,
and the importer preserves the stored identity binding.

**Operations → Listings → Sync Listings** accepts one operator-scoped idempotent
request and stores a `SYNC_LISTINGS` execution and scheduler outbox entry. The
dispatcher sends `ListingSyncCommand` to `topic-sync-listings`. Ingestor fetches both VSDC sources and
publishes bounded schema version 2 batches to `topic-import-listings` with the
request ID. Platform assigns or reuses timeline IDs, applies eligible facts
through the existing importer and logs rejected rows. The automatic directory
path retains venue and capture date as evidence and leaves session confirmation
to independent evidence. An ordered completion message settles the execution
after the result batches are processed. Console reports durable acceptance
when the outbox entry commits. The reviewed CLI remains available for exchange
notices and accepts the same source format. Previously emitted schema version 1
events still decode. See the [operator flow](../../architecture/flows/002-stock-sync.md#listing-sync).

The change spans Console, Platform, Ingestor, the shared Kafka contract and topic
configuration. The existing scheduler tables store requests and the V28 tables
store listing evidence. The VSDC definition has scheduling disabled. Analyzer, Query
Service, EOD dispatch, Parquet and READY have no new dependency on the sync
command. Deployment requires matching Platform and Ingestor versions with the
command and result topics provisioned.

Initial data review candidates (2026-12-08). The first six rows are transfer
evidence. Their VSDC dates do not confirm exchange sessions. FPT is a current
venue observation candidate. Capture the raw source with its retrieval time and
digest, reconcile exchange notices where needed, and review the exact events
before applying a batch.

| Code | ISIN           | VSDC observation or transfer effective date                                                     |
| ---- | -------------- | ----------------------------------------------------------------------------------------------- |
| MZG  | `VN000000MZG3` | UPCOM → HOSE, 2026-06-23. [VSDC notice](https://vsdc.vn/vi/ad/197138)                           |
| HIO  | `VN000000HIO3` | UPCOM → HOSE, 2026-11-09. [VSDC notice](https://vsdc.vn/vi/ad1/202191)                          |
| VGC  | `VN000000VGC3` | HNX → HOSE, 2019-05-22. [VSDC notice](https://vsdc.vn/vi/ad/56206)                              |
| PID  | `VN000000PID9` | HNX → UPCOM, 2015-07-28. [VSDC notice](https://vsdc.vn/vi/ad1/28394)                            |
| VLF  | `VN000000VLF6` | HOSE → UPCOM, 2016-05-09. [VSDC notice](https://vsdc.vn/vi/ad/32882)                            |
| HTG  | `VN000000HTG6` | UPCOM → HOSE, 2023-11-02. [VSDC notice](https://www.vsd.vn/vi/ad/162940)                        |
| FPT  | `VN000000FPT1` | HOSE in the observed directory entry. [VSDC securities record](https://vsdc.vn/vi/s-detail/166) |

- [ ] Collect current venue/status observations and reviewed historical
      transfer events. Preserve both source payloads with retrieval timestamps
      and link them by verified identity to one `security_id`. Include a
      current-only observation, with no transfer event, in the first fixture.
      Send missing or conflicting identities to review.
- [ ] Keep trading-session boundaries and confirmed interruptions separate from
      the VSDC effective date. With only that date, store the evidence and leave
      unproven boundary dates `UNKNOWN`. Report coverage per security and interval.
- [ ] Maintain closed periods and the confirmed current period in the same
      timeline. Record the current observation's as-of date. When a first session
      or start date is unknown, keep dates before the observation outside
      confirmed coverage unless separate evidence establishes them. Missing or
      stale observations go to review before changing a confirmed period.
- [ ] Implement the forward migration, dry-run/apply and the internal resolver.
      Keep the catalog upsert and `SYNC_SYMBOLS` path as they operate today.
      A replayed catalog observation has no authority to reopen listing history.

<a id="historical-eod-admission"></a>

#### DAG-12 — Expand, admit and publish historical EOD

The internal `HistoricalEodPreview` resolves one security over the existing
bounded EOD date range at a supplied listing revision. It reports the dated
evidence, excludes confirmed no-trade days, and holds the request if any date
has unknown or conflicting evidence. The EOD producer builds candidates from
the resolved venue and ticker without reading `symbols`. These candidates are
preview only. Durable intent, admission and outbox publication remain open.

V26 storage heads identify the immutable version and generation for an exchange
and ticker partition. Existing READY proofs cover exact registered work. Claim
admission still needs evidence that binds the selected physical merge base to
the reviewed security and listing period, including ticker reuse. This needs
an approved evidence model before the historical path may create attempts.

The local `P14-I12-preview-20261208` check passed 52 tests across timeline,
expansion and producer compatibility. `HistoricalEodPreview` covered 30 of 31
lines and 13 of 16 branches. This check exercises candidate generation before
admission. The producer compatibility tests cover the existing command path.

- [ ] Use a bounded internal Platform path to exercise preview and preparation.
      The current operator backfill controller has no direct EOD goal. Console
      exposure or a public API goal requires a separate contract decision.
- [ ] Exclude confirmed no-trade days before work creation and report an
      all-excluded request. Hold unknown or conflicting membership before
      dispatch. Use one DAG-11 timeline for historical and current listing periods.
      Resolve a confirmed date to the existing
      `EXCHANGE-CODE` symbol key and omit the fresh `SYNC_SYMBOLS` ancestor only
      for this bounded historical EOD path.
- [ ] Use the VSDC-backed timeline and reviewed exchange evidence as the sole
      authority for listing status and venue in this path. Preview, request
      validation and expansion must bypass `symbols.is_active` membership checks.
      A missing or inactive catalog row must not exclude a confirmed listing.
      An active catalog row must not admit work for a closed, conflicting or
      unknown listing on the requested date. Keep the catalog flag for callers
      outside this slice, including the existing scheduled and sector paths.
- [ ] Gate on an accepted, non-empty, listing-compatible VERSIONED merge base.
      Define sufficient evidence against the existing storage proof authority
      before enabling admission. Do not infer compatibility from object
      existence or a partition READY pointer. Keep work waiting if the effective
      base can enter Ingestor's bootstrap branch. Preserve pinned bytes, prior
      accepted READY and work membership across claim, failure and retry.
- [ ] Publish existing commands through Platform's claims and outbox. Keep the
      scheduled topology, direct Symbols edges for Intraday EOD and Symbol
      Features, and downstream goals on their existing paths.

<a id="listing-field-cleanup"></a>

#### Cleanup after changing listing authority

The first projection cleanup retires `companyName`, `sectorTaxonomy`,
`sectorLevel`, `sourceSectorCode` and `classificationUpdatedAt` from
`symbols.meta_json`, plus the unused `countByExchange` and `deactivateMissing`
repository methods. The [database guide](../../contracts/003-database.md#symbols)
documents the separate data migration and old-writer rollout boundary.

- [ ] In DAG-12, remove any superseded membership and `listedDate` fallback
      logic owned only by the new historical EOD path. Review its DTO fields,
      SQL aliases, helpers and tests for remaining callers before deleting them.
      Keep the existing EOD command shape and accepted-intent replay compatible.
- [ ] Inventory the remaining readers and writers of `symbols.is_active` and
      `symbols.meta_json.listedDate`. Scheduled work context, job preparation,
      sector selection and catalog queries still read the active flag.
      Sector calendar coverage still reads `listedDate`. Both are retirement
      candidates once their consumers use the reviewed timeline. Keep
      `exchange`, `code` and catalog/sector metadata while their consumers
      still use them. Check the caller inventory before treating any other
      field as obsolete.
- [ ] Before removing a persisted field, migrate its remaining consumers under
      an approved scope, stop writing it, and verify compatibility with replayed
      payloads, existing data and any deployed version that can overlap the
      migration. Remove dead entity fields, queries and indexes with a forward
      migration or a version-compatible JSON cleanup after those checks.
      Old Kafka field compatibility stays in place while old messages can replay.
      Record any cleanup still blocked by an active consumer or a separate rollout.

### Dataset Outputs

DAG-11 writes listing metadata only. Eligible DAG-12 work writes the existing
`eod/{exchange}/{code}.parquet` partitions through the current exact-day merge,
validation and READY-last path. No new dataset is introduced.

### Metadata Outputs

DAG-11 exposes verified security/listing identity, closed and current periods,
confirmed date coverage, interruption or unknown status, and evidence references.
DAG-12 persists the listing decision with the accepted request and preserves
existing output and attempt identities.

### Algorithm Feature Outputs

No algorithm feature outputs change.

### Algorithms Unlocked

No algorithms are unlocked by this slice.

### Contract Impact

DAG-11 adds PostgreSQL metadata and a versioned reviewed batch Kafka contract.
DAG-12 changes the internal persisted intent.
Version and test the new intent fields with previously accepted intents and
commands. Public Java/Python APIs, Kafka and service-to-service protobuf,
object-storage manifests, storage paths and dataset ownership stay at their
current versions for EOD.
Keep new admission diagnostics within
existing internal responses until a public contract is approved.

### Repository Guidance Updates

Update the roadmap, database guide, stock sync flow, Kafka contract and Release
Notes. Ingestor owns reviewed batch delivery and Platform owns the PostgreSQL
timeline. The existing EOD handler, provider adapter and payload keep their
interfaces. Console provides the private preview and apply form. Analyzer does
not consume listing events. Query Service
can validate existing partition refs in the EOD fixture using aliases and
`UNION ALL` scoped by listing periods. Shared configuration adds the listing
topic. Listing import writes database metadata
only. Operations gain a reviewed metadata import procedure. Retained import,
data repairs, service activation and
deployment require their own authorization. Existing agent guidance applies.

### Verification

#### Listing verification on 2026-12-31

The December 21 local records distinguish the passing bounded cohort
(`P14-I11-real-cohort-resolution-20261221`, 2/2) and focused coverage
(`P14-I11-focused-coverage-20261221`, 1/1) from the broader
`P14-I11-cohort-20261221` run, which failed its Platform coverage command.
The smaller checks do not establish universe coverage or clear that failure.

`MVP-PLATFORM-1231` passed both local checks. The
`platform:test-listing-import-integration` target exercised Ingestor and
Platform using isolated Kafka, PostgreSQL and a fixture provider. The second
check included 39 listing and preview tests with no skips. Full VSDC acquisition,
retained verification and owner review remain open.

- DAG-11: `ListingObservationMapperTest` verifies that reordering and deduplicating
  interruption dates while keeping other input fields fixed replays the same
  facts. A day without explicit evidence receives no fact. Two matching venue
  identities cause rejection. `ListingTimelinePostgresTest` covers pinned
  revisions, corrections, concurrent import and rollback.
- DAG-12: `HistoricalEodPreviewTest` supplies a mock timeline for November 23–27.
  ZXT yields four distinct, repeatable work identities on HNX (23–24) and
  HOSE (26–27), skips the 25th and never queries the symbol catalog.

The separate `DAG-LISTING-1231` run combined both scopes with
`OMNI_REVIEWED_LISTING_E2E=1` and
`nx run platform:test --skip-nx-cache --args="--tests *Listing*Test --tests *HistoricalEodPreviewTest"`.
All 40 tests passed with no skips. JaCoCo measured these production classes
in the same run.

| Class                    | Lines   | Branches |
| ------------------------ | ------- | -------- |
| ListingObservationMapper | 104/104 | 71/78    |
| ListingConsumer          | 120/125 | 61/74    |
| ListingTimelineImporter  | 300/303 | 157/192  |
| ListingTimelineResolver  | 24/24   | 7/7      |
| HistoricalEodPreview     | 30/31   | 13/16    |

The [preview](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/expansion/HistoricalEodPreview.java)
uses a supplied timeline revision and builds candidates through
`SyncStockPriceJobProducer.previewHistoricalWork`. No production caller wires
this preview into durable preparation. Before DAG-12 admission, agree on how the
physical base is bound to security and listing period across ticker reuse.
Then test preview/preparation parity and stale-base rejection at claim time
with two pinned, non-empty bases. Verify no attempt on the excluded day and
check the other four dates through the worker, READY proofs and Query Service.

Only Platform tests and plan evidence changed in this slice. The
[stock sync flow](../../architecture/flows/002-stock-sync.md#listing-sync),
Kafka messages, V28 tables, storage paths, shared code, API and dataset
ownership remain unchanged. No change to Analyzer, Ingestor, Console or
Query Service behavior, configuration, scheduling or deployment is required.

#### Earlier local evidence

December 8 local verification recorded `P14-I11-local-20261208` PASS for the
focused Platform target (30 tests, zero failures or skips).
`ListingTimelinePostgresTest` covers the V28 schema, importer preview/apply,
dated lookup, evidence validation, retry, concurrency and rollback. JaCoCo
reports 99.0% line and 82.8% branch coverage for `ListingTimelineImporter`, and
100% line and branch coverage for `ListingTimelineResolver`. The focused run
also covers the existing outbox migration and symbol projection regressions.
The reviewed real-data batch, retained database rollout and owner review are
separate from these disposable PostgreSQL results.

The revised four-table V28 passed `P14-I11-v28-consolidation` locally with 28
tests, zero failures and zero skips. It covers the forward migration, empty
revision zero, pinned lookup, replay, concurrent writes, rollback and historical
EOD preview. Importer coverage was 292/295 lines and 154/186 branches. Resolver
coverage was 24/24 lines and 7/7 branches.

The local `P14-I11-reviewed-kafka-batch` check passed 18 Platform and 9 Ingestor
tests. The publisher test preserves the source bytes. Platform applies the same
fixture on isolated PostgreSQL and tests malformed payloads, replay, review
warnings and retry propagation. Publisher coverage was 97.7% line and 92.9%
branch, and consumer coverage was 51/52 lines and 24/24 branches. Buf validated
the fixture against the proto and the contracts test verified generated
Java/Python artifacts. These checks exercised the two sides separately, with a
mocked publisher and direct consumer invocation.

The local `P14-I11-reviewed-kafka-e2e` check passed with an isolated Kafka broker
and PostgreSQL. The Ingestor CLI published the fixture to the broker, the
Platform listener committed offsets after handling both delivery and replay,
and the resolver returned HNX, confirmed no-trade and HOSE for the three dates.
Replay preserved the revision and three dated facts. Run the focused check with
`nx run platform:test-listing-import-integration` after `nx run ingestor:sync`.
The real VSDC batch remains open.

`P14-I11-normalized-listing` passed 30 Platform tests, 10 Ingestor tests and
protobuf generation. The live local broker test used source observations with
no Platform IDs. The VSDC transfer alone resolved as unknown before the exchange
notice was applied, both venues shared a Platform-generated security ID, and
replay retained the same revisions and dated facts. The mapper covered 101/101
lines and 62/70 branches. This evidence uses a synthetic batch.

`P14-I11-listing-names` was the local check for the earlier two-migration draft.
It passed 30 Platform and 10 Ingestor tests. The integration test used
`topic-import-listings` on an isolated broker, and the renamed Ingestor target
validated the synthetic source fixture without publishing it.

`P14-I11-v28-squash` passed 27 Platform tests. The PostgreSQL upgrade test
applied the consolidated V28 to a V27 database and checked `security_listing`,
its lookup index and the foreign key from `listing_day_fact`. The isolated
Kafka integration also passed on the consolidated schema.

`P14-I11-listing-console-verified` passed 171 Console tests, the Console build,
and three Platform startup tests. The focused HTTP scenario used isolated
PostgreSQL and verified operator authentication, bounded uploads, a read-only
preview, preview binding, apply, replay and conflict rejection. The controller
covered 101/109 lines and 48/51 branches. Console lint also passed.

`P14-I11-vsdc-one-click` records the local Kafka and PostgreSQL integration
with simulated VSDC HTTP, including a Platform command, Ingestor result
publication and persistence of current and transfer observations. Ingestor
unit tests also cover pagination and retry before offset commit. Console tests
cover the one-click request and its result/error states. The Console build and
contract checks pass locally. The live VSDC evidence is limited to the page
samples listed above.

`P14-I11-sync-hardening` verifies the HTTP request through the scheduler outbox,
Kafka, simulated VSDC HTTP and isolated PostgreSQL. It covers idempotent request
acceptance, malformed rows alongside valid evidence, and late observations for a
previous venue. The existing Symbols/EOD chain runs independently against
isolated infrastructure. Full VSDC acquisition and retained-environment
verification remain open.

- DAG-11: use isolated PostgreSQL to verify forward migration, resolution across
  old and current periods, current-only observation coverage, dry-run parity,
  same-evidence replay, catalog replay, overlapping ranges, ticker reuse,
  concurrent import and rollback on a partial failure.
- DAG-12: verify internal preview/preparation parity, no Symbols ancestor in the
  bounded branch, exact output identity, claim-time base eligibility, immutable
  replay, scheduled-edge regression and failure preservation. Use existing
  worker and Query paths in a disposable fixture to verify exact-day results.
- Cleanup: check application queries and writers, diagnostics SQL and stored
  dependencies before removing a field. Verify old-intent/message replay and,
  for physical removals, test upgrade from the previous supported schema in
  an isolated database.
- Map critical import, resolver and admission branches to focused Platform Nx
  tests and obtain at least 80% line and 80% branch coverage per critical
  component. Record attributable verification with `tools/check_result.py`.
  Provider HTTP observations above are separate from implementation evidence.

### Acceptance Criteria

- [ ] **DAG-11:** In a disposable stack, ZXT resolves to HNX on November 23–24,
      confirmed no-trade on November 25, and HOSE on November 26–27, 2026. Both
      listings share one security ID and the HOSE period is current as-of the
      fixture observation. Re-import and catalog replay preserve the confirmed
      HNX close. A current-only observation resolves on its supported date. An
      unproven earlier date and unproven effective-date-only bounds are `UNKNOWN`.
- [ ] **DAG-12:** With two compatible pinned non-empty bases, preview and
      preparation produce exactly four matching exchange/day work items without
      a Symbols ancestor. November 25 has no work, outbox publish or READY.
      Query returns the four dates through existing READY refs and validated
      listing periods. Missing exact-day provider data leaves coverage incomplete
      and preserves the last accepted version.
- [ ] **DAG-12:** A confirmed historical listing still resolves with an inactive or
      missing `symbols` row. A stale active `symbols` row cannot override a closed
      period, confirmed interruption or `UNKNOWN` date. A confirmed current
      listing resolves independently of the catalog flag.
- [ ] **DAG-12:** A missing, empty, incompatible or unproven base leaves the
      affected scope waiting before dispatch, including a base that fails
      revalidation at claim. The mixed-exchange cold-start fixture produces no
      EOD publication for the gated work. Replay uses the frozen listing and
      base, and scheduled or downstream paths retain their barriers.

November 24 completion: [owner-verified DAG-10 closure](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion)
records parent PASS 28/28, reconciled graph/source/test/coverage and explicit owner
review. The owner removed mandatory verifier ID; optional legacy attribution and
all summary/manifest guards remain. DAG-10 is completed for the approved session
scope, with TD-020/TD-018 and unrelated runtime deferrals unchanged. No CI,
deployment, Git publication or new retained operation is inferred.

November 24 parent review: [complete verification package](../../references/019-i10-review-20261111.md#november-24-parent-verification-and-owner-review-package)
now binds current results and dated retained evidence under DAG-10. Graph impact
is refreshed and reconciled across services. New VND coverage is 100%/100%;
Ingestor passes 141 tests. Shared-attempt/overlap fixtures use PostgreSQL and
preserve cancellation, terminal replay, offsets and approved-version safety.
Read the parent recorder for its final result. The last combined criterion and
in_progress status remain until a passing parent gate and explicit owner review;
no deferred runtime or deployment is activated.

November 24: [verification continuation](../../references/019-i10-review-20261111.md#november-24-verification-continuation)
executes the new safety tests and full Platform coverage: 992 cases, zero failures,
13 opt-in skips. WorkExpansion and SchedulerOutboxService exceed 80% lines/branches;
Ingestor's cold-start Symbols fix passes 134 tests and lint. Necessary verification
follows updated AGENTS.md. Current worker-chain E2E passes 14/14 without skips;
scoped gate P14-I10-coverage-20261124 passes 10/10 including Platform/Console builds;
complete parent manifest and owner review remain open. DAG-10 stays in_progress and
TD-020/TD-018 remain.

November 23: [session acceptance reconciliation](../../references/019-i10-review-20261111.md#november-23-session-acceptance-reconciliation)
consolidates the PostgreSQL-reader criterion from existing source/runtime evidence
and confirms an idle current DB/Kafka snapshot. The final current-source coverage,
verification manifest and owner-review criterion remains open. Twelve added safety
regressions are not yet executed; no new test/coverage pass or DAG-10 completion is
claimed. Continuous fleet recovery, 12-hour reconciliation and watchdog remain
deferred under TD-020/TD-018.

November 20 retained checkpoint: [full physical baseline maintenance](../../references/020-i10-postgres-only-cutover.md#november-20-full-physical-baseline-maintenance)
verifies 2,748/2,748 EOD/Indicators/Signals containers, with 2,745 missing heads
pinned and logical proofs preserved. The earlier remaining-56 snapshot is historical.
DAG-10 remains in_progress. TD-020 still defers continuous rollout/recovery and
12-hour activation. The [original BANKS scope recovery](../../references/020-i10-postgres-only-cutover.md#november-20-original-banks-request-recovery)
separately passes 355/355 unique attempts via 22 scoped requests and three shared
Symbols attempts, with 352 proofs and exact out-of-scope preservation in all 44
containers. Original FAILED history remains; ABB/BVB/HDB expansion was not run.
No full DAG-10 acceptance or numeric regression coverage is inferred from this run.

November 11 acceptance review: [findings, fresh checks and retained preflight](../../references/019-i10-review-20261111.md).
Frozen proof history under concurrent refresh now has owner-approved V26/API source
and passing focused regressions. Retained DB is V25 and bucket versioning is not enabled; DAG-10 remains
in_progress until the source and coordinated-cutover gates are satisfied.
The follow-up full integration run passes 14/14 without skips, including drained
canonical repair with PostgreSQL authority and preserved post-cutover history.
Retained baseline/parity, coordinated cutover/rollback and owner acceptance remain
open; disposable evidence is not permission to activate the live environment.

November 11 terminal-replay approval: [V26 rejection audit](../../references/017-i10-versioned-storage.md#terminal-completion-replay-audit-owner-approved-november-11)
handles valid completion of terminal VERSIONED attempts without changing accepted
outputs. Local E2E passes 14/14 and the scoped regression gate passes 3/3;
historical failures remain evidence and retained rollout gates remain open.

November 11 owner revision: automatic execution expiry is disabled and deferred
to [TD-018](../../technical-debt/018-execution-watchdog-observation.md), outside current
DAG-10 completion gates. Retain diagnostics and recovery safety; observe real requests
before deciding whether watchdog reactivation is necessary. The historical DAG-10
title and original watchdog specification below are retained for traceability.

November 10 owner amendment: [unified worker completion](../../references/018-i10-worker-completion.md)
replaces separate terminal status/registration for new commands. Local verification
is in progress; unchanged timeout/late-evidence gates still require explicit evidence.

DAG-10 physical-safety amendment (November 9): owner approved [version-addressable
canonical objects and frozen merge bases](../../references/017-i10-versioned-storage.md).
The additive V26/contract/reader implementation is under local verification; this
does not activate WRK, retained migrations, bucket changes or global reader cutover.
November 10 disposable physical-baseline/scoped-shadow/Signals E2E passes; the
late-registration partition regression remains failing in the linked closure gate.

DAG-10 closure objective (November 9): [safe backfill through Signals](../../references/016-i10-signals-backfill-closure.md).
This API/verification extension is in progress and does not close writer-safety or
coordinated-cutover acceptance. DAG-10 remains in_progress.

DAG-10 polling checkpoint: [request discovery and per-job summaries](../../references/014-atomic-request-polling.md).
[Delivery review and remaining gates](../../references/015-i10-review-20261108.md)
retain DAG-10 in_progress; no new increment or coordinated cutover is introduced.

November 19 Console scope follow-up: Sector codes now uses a level-specific
Platform dropdown with code/name options from active-symbol membership. Level 2
is the recommended UI default; changing level clears selection. The additive
read-only sectors GET does not change POST validation, frozen membership,
readiness, persistence schema or job activation. See
[scope discovery](../../references/009-indicators-backfill.md#sector-discovery-and-recommended-console-default---november-19).
Focused gate BACKFILL-SECTORS-20261119 passes 5/5 with 220 Platform and 135
Console tests; sector GET coverage is 100% line/branch. Frontend numeric coverage,
live browser/backend deployment and full DAG-10 acceptance are not claimed.

Backfill execution/data policy: [automatic sharing and EOD data policy](../../references/013-backfill-attempt-and-data-policy.md).
The current HTTP contract uses dataPolicy (PREFER_EXISTING by default, or REFRESH).
Compatible in-flight work shares automatically; only never-dispatched pending EOD
may be promoted. Terminal attempts are not reused. Focused local gate
BACKFILL-POLICY-20261119 passes 6/6, including 211 Platform tests. Whole shared
component coverage and current worker E2E remain open; older E2E checks cover the
former flags contract. Sharing remains IN_FLIGHT_ONLY; DAG-10 remains in_progress.

DAG-10 closed-owner checkpoint: [reuse fence, never-dispatched reconciliation and
attempt/output diagnostics](../../references/012-i10-closed-owner-reconciliation.md).
Focused PostgreSQL regressions pass; DAG-10 stays in_progress.

DAG-10 delivery (2026-11-07): [bounded commit checkpoints and unresolved runtime blockers](../../references/011-i10-delivery-checkpoints.md).
The owner requested no per-checkpoint verification rerun. DAG-10 remains in_progress;
delivery does not replace the acceptance or coordinated-cutover gate.

Owner lifecycle decision (2026-11-06): continue healthy branches after a target
failure and finalize only when all request members settle. Add PENDING preparation,
worker RUNNING receipts and settlement diagnostics; see [source/test matrix](../../references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).
This bounded correction does not change DAG-10 in_progress or reopen terminal history.

Indicators backfill follow-up (2026-11-05): the owner requested a bounded
sector/date Indicators API with EOD registration/READY. See [scope, contract impact,
cross-service matrix and checks](../../references/009-indicators-backfill.md). This
default-off exception does not activate general manual triggering, complete Plan
028, or change DAG-10's in_progress status and coordinated cutover requirements.

DAG-10 downstream-guard repair (2026-11-04): exact dated feature dependencies,
frozen predecessor declarations, approved worker reads and typed-date publication
regressions are covered by the [current repair matrix](../../references/008-p14-i10-dispatch-guard.md).
DAG-10 remains in_progress; required checks, attributable coverage and cutover remain.

DAG-10 migration packaging (2026-11-04): the owner requested ordered V19-V23 stages.
Final schema/runtime contracts and DAG-10 status are unchanged. See
[local V18 cleanup and transaction-only SQL verification](../../references/007-p14-i10-work-identity.md#migration-stages-and-local-v18-reconciliation--2026-11-04).

The [current end-to-end flow](../../architecture/flows/007-p14-end-to-end.md) maps scheduler,
preparation, worker publication, Platform READY and Query/Console to the existing
DAG tickets, including Mermaid and deferred writer review boundaries.

DAG-10 review correction (2026-11-04): signal scope retains model_version, workers
preflight bounded registration before canonical replacement, and catalog bounds
cover all work proofs. See [source, regressions and writer TODOs](../../references/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04).
DAG-10 remains in_progress; this fix does not activate WRK or waive cutover gates.

Owner scoped-data amendment (2026-11-03): READY covers exact registered work rows
already present in canonical Parquet, not the whole file. Additive workScope and
row-based versions preserve unrelated days/symbols; new enrollment does not require
whole-file snapshots. Frozen approvals remain provenance, separate from perpetual
freshness. See the current identity handoff for compatibility and cutover gates.

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. The DAG-10 migration sequence and the private work lookup
are documented in the [current identity handoff](../../references/007-p14-i10-work-identity.md). DAG-10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

Owner revision (2026-11-02): immutable output snapshots are approved within DAG-10;
additional durable worker publication recovery is deferred. No recovery journal,
new writer service, batching or concurrency activation. Existing duplicate safety,
durable Platform completion correlation and failure/late-attempt guards remain.
Snapshot/registration/READY integration has opt-in source; local and runtime gates remain open.
See [current scope and matrix](../../references/005-p14-i10-completion-watchdog-handoff.md).

DAG-10 READY integration (updated 2026-11-03 UTC+7): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 implementation started (2026-11-01): shadow registration contract/inbox source is present, NOT RUN. See [checkpoint and remaining acceptance](../../references/004-p14-i10-registration-checkpoint.md). Current increment is `in_progress`; DAG-10.a is incomplete and readiness/watchdog remain planned. Earlier pending statements below are dated baseline history.

Main-source reconciliation (2026-11-01, `4cc0011`): [commit/source mapping and remaining gates](../../references/003-p14-main-source-reconciliation.md). DAG-10 remains planned/pending; DAG-11 has no confirmed registry/plan scope on this baseline. Existing diagnostics do not implement PostgreSQL readiness, a watchdog or tracing.

Current local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending; no default activation, retained-environment deployment,
PostgreSQL readiness or WRK writer is implemented by this closure. Earlier dated
handoffs below record their historical status and do not override this result.

## DAG-09 worker coverage completion — 2026-11-01

Close the remaining Analyzer handler coverage gaps: indicator and Sector Wave
100% line/branch; signals 98.88% line/95.83% branch. Eighteen added cases produce
192 full-suite and 100 focused passing tests. Resolve pre-existing Analyzer Ruff
issues with scoped format/import-only changes and normalized AST equivalence;
rerun actual worker workflows on those inputs. See the
[current coverage matrix and source attribution](../../../database/diagnostics/p14/v2/i9-verification-20261031.md#worker-coverage-completion--2026-11-01).
No thresholds/exclusions change. The follow-up gate is
`P14-I9-worker-coverage-20261101`. MCP graph tools are not exposed; the installed
CLI fallback supplies fresh update/impact/change analysis, reconciled with executed
coverage rather than treating heuristic test links as proof.
The final follow-up gate PASS (18/18) includes renewed full Platform/shared suites,
all four worker workflows without skips, all 22 Java thresholds and clean build.
DAG-08/DAG-09 remain verification_pending, with DAG-08 prerequisite and retained rollout still
open. This closes the listed worker coverage gaps, not increment completion.

## DAG-09 acceptance verification — 2026-10-31

Extend the bounded repairs with date-range overlap, terminal retry ownership,
stale claims, cancellation after publication, consolidation lease/operator conflicts
and V16-to-V18 historical-data preservation. The recorded full local gate,
attributable coverage and cross-service/documentation matrix are in the
[DAG-09 verification report](../../../database/diagnostics/p14/v2/i9-verification-20261031.md).
Local gate `DAG-09` PASS (17/17): 69 focused tests, 539 full-suite entries
(535 executed; four opt-in workflows verified separately), and all 22 critical
Java components above 80% line/branch. The report preserves whole-worker gaps.
This supersedes earlier verification wording only where the report supplies fresh
source-bound results. DAG-08/DAG-09 remain verification_pending; no runtime activation,
retained-data operation, writer/WRK or DAG-10 implementation is inferred.

## DAG-09 review repairs — 2026-10-31

Preserve nested ancestor preset parameters before graph projection and qualify
strategy from the effective DAG-08 configuration. Align consolidation rollback UUID
locking with PostgreSQL order. Add focused mapping regressions and a deterministic
real PostgreSQL lock-contention case, then rerun shared-worker and legacy workflows.
See [source/impact/test matrix and gate](../../../database/diagnostics/p14/v2/i9-review-fixes-evidence.md).
Final combined run: 38 tests, zero failures/errors/skips, unchanged source bindings.
GraphWorkExpansion coverage is 93.8% line / 83.5% branch; consolidation/request
service branch coverage remains 72.0% / 73.3%. Gate P14-I9-review-fixes-20261031
PASS (5/5), including scoped format/Ruff and final docs format.
DAG-08/DAG-09 remain verification_pending;
full critical coverage, retained migration/consolidation and rollout remain open.

## DAG-09 shared-attempt worker scenario — 2026-10-31

Add a distinct graph-enabled real-worker integration story for DAG-09. Three requests
share the same catalog/stock/indicator attempts and one-step JobRuns; cancelling one
owner preserves the other two, which must complete through real Kafka statuses.
The scenario checks atomic plus manifest barriers, frozen approvals, idempotent
request/command replay, broker counts/commit and Query Service output. The original
many-step fixture is explicitly graph-disabled and remains a separate regression.
See [scenario, execution and limits](../../../database/diagnostics/p14/v2/i9-atomic-sharing-evidence.md).
Combined gate P14-I9-atomic-sharing-20261031 PASS (1/1): two executed integration
tests, zero failures/errors/skips, with unchanged source bindings. GraphWorkRequestService
coverage is 86.0% line / 60.5% branch in this bounded run. DAG-08/DAG-09 remain
verification_pending; the later review-repair section above addresses mapping/lock
order separately, while full coverage and retained migration/rollout gates remain open.

## Unfinished-work integration follow-up — 2026-10-31

Owner requested integration checks for the unfinished/backlogged job scenarios.
[Scenario mapping and limits](../../../database/diagnostics/p14/v2/runtime-failure-audit.md#unfinished-work-integration-follow-up--2026-10-31)
separate broker redelivery, acknowledged ERROR, persisted orphan state and real
worker recovery. Gate P14-unfinished-integration-20261031 PASS (3/3): five Kafka,
36 PostgreSQL and three real-worker tests passed, zero failures/errors/skips in the
final runs. The initial weekend fixture-clock failures were corrected and all three
worker workflows rerun. Fixture clocks use the latest weekday and preserve the
accepted business date across restart, without changing production expansion.
No live database/offset/worker or runtime contract changes. DAG-08/DAG-09 verification and
DAG-10 recovery/readiness gaps are not closed by this bounded test follow-up.

## Live failure audit and regression scenarios — 2026-10-30

Owner requested read-only database grouping and reconciliation with unit/integration
tests. The local database has V16 and no JobRuns/DAG-09 atomic tables. The
[runtime failure audit](../../../database/diagnostics/p14/v2/runtime-failure-audit.md)
records capture limits, full failure categories, backlog versus unfinished state,
new signal/Sector Wave regressions and the disposable stale-READY cross-service
scenario. Exact-date admission and terminal-status watchdog gaps remain open.
Local gates P14-live-error-audit-20261030 (4/4) and P14-live-error-ingestor-20261030
(1/1) PASS: Analyzer 174, shared 200, Platform focused 55, Ingestor 73 and one
cross-service workflow passed; four shared Kafka tests skipped. Stale READY
admission is reproduced, with worker ERROR and preserved output. Whole-handler
branch coverage remains below the increment threshold (signals 58.3%, Sector Wave
71.4%); this does not close DAG-08/DAG-09 or implement DAG-10. No live cleanup, offset change,
provider call, migration or runtime activation. Detailed source/test mapping,
coverage limits and the independent cache/version window are in the report.

## DAG-09 scheduled coverage correction — 2026-10-30

Owner requested the non-signal P1 repair after the static review below.
`GraphScheduledEntries` now retains every active, schedule-enabled, non-retired
non-signal preset as an independent scheduled entry. A JobType edge is not proof
that a downstream request covers all upstream membership, days and parameters.
The existing strategy/timeframe/exchange/request checks for signal/evaluation
selection remain unchanged. Preset consolidation eligibility, graph expansion,
atomic identities, attempts, leases and batch-size limits are unchanged.

This conservative policy can create more scheduled requests than the old terminal-
only heuristic; shared-work acquisition still owns reuse. It preserves work when
coverage is unknown without claiming writer exclusion or lower execution counts.
The former seven-entry seed expectation is historical. The canonical seed test
expects all presets except the matching TREND signal covered by evaluation, and
the database test drains successive bounded claim batches without duplicate IDs.

Regression source: `GraphScheduledEntriesTest` adds narrow symbol/date/nested
overrides and sector-level/timeframe/source differences; existing signal and
disabled/retired cases remain. `SchedulerEntryClaimTest` checks the candidate-list
handoff. `GraphWorkRequestsPostgresTest` proves that an indicator graph containing
only HOSE-VCB stock work does not remove the broad HOSE stock schedule, and checks
all seed entries through bounded database claims.

Local gate **PASS `P14-I9-schedule-coverage-fix-20261030`, required=1/pass=1**:
`nx run platform:test --skip-nx-cache --args="--tests *GraphScheduledEntriesTest --tests *SchedulerEntryClaimTest --tests *GraphWorkRequestsPostgresTest"`.
Read through `python tools/check_result.py conclusion --increment P14-I9-schedule-coverage-fix-20261030`.
The final run passed 26 tests with zero failures/errors/skips (7 selector, 3 claim,
16 PostgreSQL). Source hashes were unchanged during the final run; copied JUnit,
JaCoCo and source binding are in `.agent/check-results/P14-I9-schedule-coverage-fix-20261030/`.
The test target also generated JaCoCo: selector 100% line / 92.9% branch and
`SchedulerClaimService` 100% line / 100% branch. No separate full-Platform coverage,
build/lint/format, Console/browser, retained environment or deployment pass is claimed.
The first run failed two existing diagnostics fixture lookups due to ambiguous
JsonMapper beans; both now explicitly select `jsonMapper`, and the full approved
scope was rerun without waiving failures. Production diagnostics are unchanged.

| Criterion                                                                             | Source / executed tests                                                                                                                      | Evidence                                  |
| ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| Unknown membership/date/parameter coverage retains independent schedules              | `GraphScheduledEntries`; narrow indicator/catalog/date/override and sector/timeframe/source unit cases                                       | 7/7; selector 100% line / 92.9% branch    |
| Existing signal strategies and inactive/disabled/retired behavior remain              | Existing selector strategy/default/restriction cases                                                                                         | Same passing selector suite               |
| Candidate list reaches bounded claim query                                            | `SchedulerClaimService`; `SchedulerEntryClaimTest`                                                                                           | 3/3; service 100% line/branch             |
| Narrow VCB graph does not remove broad HOSE stock schedule; seed claims honor batches | `GraphWorkRequestsPostgresTest.narrowIndicatorGraphDoesNotRemoveTheBroadStockSchedule` and `.graphSchedulerClaimsAllUncoveredSeedStrategies` | Real PostgreSQL; 16/16 suite cases passed |

Blast radius: Platform graph-mode entry selection, scheduler claim candidates and
regression tests. More requests may reach the existing DAG-09 shared-acquisition path.
Analyzer, Ingestor, Query Service, Console and shared libraries/contracts require
no source or wire change; their execution/storage/READY semantics are unchanged.
No schema/migration, configuration/default flag, outbox payload, public API, dataset
owner/path, provider or deployment changes. Existing timeout and mutable-output
exclusion gaps remain separate; DAG-08/DAG-09 stay verification_pending and DAG-10 pending.

Documentation synchronization: registry, release notes, job execution flow,
Platform guide, index evidence note and diagnostic review/entry-count explanation change. Architecture,
ADR, Kafka/lake/database, deployment, ownership and agent instructions need
no change: same services, schema/wire/storage boundaries and existing opt-in path.
Graph index was refreshed to the current source; bounded impact has unresolved
Java call sites, so direct selector/claim/graph reconciliation supplies the scope.

Static documentation audit: current statuses/dependencies, mandatory plan sections,
owned links/anchors, conservative selection rules and evidence scope agree across
the touched documents. Earlier seven-entry and NOT RUN statements are historical;
the later bounded gate does not close full-increment acceptance. Post-edit graph
change detection is analysis only; executed JUnit/JaCoCo supplies test evidence.

## Whole-DAG review and diagnostics preparation — 2026-10-30

Historical review baseline: the scheduled-coverage repair and its later executed
scope are recorded above; NOT RUN statements in this section describe that review.

Owner requested review of delivered and planned DAG plus SQL/dashboard preparation.
See [review and findings](../../../database/diagnostics/p14/v2/review.md),
[SELECT-only v2 SQL](../../../database/diagnostics/p14/v2/README.md) and
[offline dashboard](../../../database/diagnostics/p14/v2/dashboard.html).
Review-baseline P1 (source repair above): GraphScheduledEntries only proved restricted coverage for
SYNC_SIGNALS; a narrow non-signal descendant can suppress uncovered scheduled work.
That review included no runtime fix or regression execution. Existing published-unfinished
reuse and mutable-output exclusion gaps remain visible; indicator byte binding is
present and the old failed overlap evidence does not verify current HEAD.

Prepared v2 observes request pages, distinct attempts, shared owners/upstreams,
publication/leases, identity and definition inventory without changing v1. Dashboard
is now integrated into Console Work Operations through authenticated bounded GET APIs
after the owner selected Console. The offline HTML remains optional. Canonical SQL
is packaged in Platform and shared with psql wrappers. No browser DB connection or
write controls; worker processing/READY/DAG-10 registration/query traces stay unknown
or planned. No schema, topic, configuration or default flag change. Source
review and artifact preparation do not reopen DAG-05 or create a new registry increment.
DAG-08/DAG-09 remain verification_pending; DAG-10 pending; DAG-06 superseded. No build/test/lint/
format, SQL/browser/performance checks ran. Added validation/PostgreSQL/HTTP/Console
regression source is NOT RUN. Graph tools unavailable. Detailed
cross-service impact, limits and owner-local handoff are in the linked review.

## DAG-10 — Output metadata registration and execution watchdog

Status: **completed** for the approved PostgreSQL-only session scope, after
DAG-09. See the [November 24 closure](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).
DAG-10.a/b/c are internal checkpoints. The descriptions below retain the delivery
sequence and original criteria, as amended by the approved session scope.
TD-018 and TD-020 retain the watchdog and continuous-operation deferrals.
Durable worker recovery and WRK writer/concurrency remain deferred.

Architecture decision: [ADR-008](../../adr/008-postgres-output-readiness.md).

### Goal

Replace object-store readiness discovery with Platform-owned PostgreSQL output
registrations. Producers publish a new metadata topic after durable output writes;
a new Platform consumer accepts bounded arrays. Preserve work identity and make the
contract reusable by the later writer without giving workers direct database access.

### Outcome

Readers/admission query exact work/date coverage in PostgreSQL. Normal publication
no longer waits for periodic SYNC_METADATA. A 12-hour reconciliation job repairs
missing registrations, while a watchdog scans every 2 minutes (configurable within
1–5 minutes) for published executions without terminal status after 30 minutes.
Timeout is an execution outcome, not proof that a worker has stopped writing.

### Dataset Outputs

No new logical analytical dataset. Canonical paths, analytical ownership, schemas
and date types remain; owner-approved immutable physical snapshot copies are added.
Operational readiness moves to Platform only after the verified cutover.

### Metadata Outputs

Add forward migrations for durable registration events, per-output versions and
work/date coverage, plus pending terminal-status correlation. Use rows indexed by
logical dataset/partition, workKey, businessDate and parameter identity, not one
unbounded date-array cell. A request for a range becomes an exact required-date/work
set lookup; min/max dates alone never prove complete coverage. Keep schema, row
count, checksum/fingerprint, exact input lineage and current-version references
required by existing discovery, admission and Query Service behavior.

Output coverage dates describe actual data, not automatically the work's date.
Sector outcomes work day D can register origin dates T < D. Historical/object-wide
coverage is not inferred from a single successful atomic work. Missing output and
valid-empty output are distinct; valid-empty completion carries an explicit reason
and grants no invented dataset coverage.

### Algorithm Feature Outputs

No direct algorithm feature output.

### Algorithms Unlocked

Existing algorithms gain immediate, queryable output availability and exact input
lineage after registration. No new analytical formula or strategy is introduced.

### Contract Impact

November 19 DAG-10 amendment: bounded backfill HTTP/Console replaces rerun/force with
one dataPolicy. New HTTP bodies reject the retired fields; previously emitted
worker commands retain read compatibility. Existing execution parent JSON adds a
guarded dispatchDataPolicy overlay for never-dispatched EOD only; sealed intent,
upstream bindings, protobuf schemas, paths and readiness ownership remain unchanged.
Sector selection additionally exposes read-only GET /api/v1/jobs/backfills/sectors
with code/name DTOs from active-symbol membership. It does not change POST scope
validation, schemas or job activation. No migration or deployment activation is
introduced. See the
[current contract and evidence](../../references/013-backfill-attempt-and-data-policy.md).

November 18 bounded-goal amendment: owner-approved SYNC_SYMBOLS is discoverable
and accepted through the existing backfills API for one configured EXCHANGE and
today's Vietnam snapshot only. Optional exchange scope is additive to the JSON
request; Indicators/Signals sector/date behavior stays compatible. Graph
preparation freezes exactly the selected exchange and supports empty metadata
bootstrap without analytical READY enrollment. No protobuf/topic/path, database
schema or dataset owner changes. See the [request contract](../../references/009-indicators-backfill.md#current-symbols-snapshot-goal---november-18).

- **Kafka/service-to-service protobuf:** add a versioned output-registration contract
  under libs/contracts/proto and a new logical metadata-updates topic/group in shared
  topic configuration. Generate boundary types through the contracts project only.
  Define the paired Java/Python JSON adapters and array validation for the active
  JSON wire; adding schema does not authorize migrating existing topics to Proto3.
  The literal topic/group names are frozen during DAG-10.a, not activated by this plan.
- **Object-storage JSON manifest:** after a verified cutover, PostgreSQL replaces
  \_metadata/metadata.json as readiness authority. Retain the legacy manifest during
  shadow comparison; stop its readiness reads/writes only after all readers migrate.
  This is the scoped ADR-008 exception to the existing JSON-manifest baseline.
- **Storage path/dataset ownership:** owner-approved immutable output snapshot paths
  under `_output-snapshots/{dataset}/{partition_hash}/{data_version}.parquet`; retain
  logical ownership/canonical version semantics. No new analytical writer service.
  Metadata events use logical dataset/partition references; approved storage builders
  derive snapshot paths. Never send arbitrary object paths/buckets as business-routing fields.
- **Public Java/Python API:** shared publisher/read-provider ports and a bounded,
  authenticated Platform metadata lookup API change. Python readers, including Query
  Service and Analyzer, use that API/provider, never Platform DB credentials. Preserve
  Console's discovery/schema/partition/query capabilities through compatible DTOs.
- **Configuration/environment:** topic/group, payload/batch limits, shadow/cutover
  flags, API authentication/timeouts, reconciliation schedule and watchdog intervals.
  Keep disabled by default until acceptance; never add worker PostgreSQL credentials.

### DAG-10.a — Registration topic, array consumer and durable completion

1. After writing and validating all required Parquet outputs, Ingestor/Analyzer emit
   an immutable registration event. Envelope: schemaVersion, eventId and a bounded
   registrations array. Each item binds executionId/atomicAttemptId, unchanged atomicWorkId,
   JobType/workType/workKey/work businessDate/parameters identity and a bounded outputs
   array. Each output has logical dataset/partition, actual coverage dates, version/
   fingerprint, schema/statistics and exact approved input lineage. Include a complete
   required-output declaration or explicit valid-empty reason so a partial array cannot
   complete a work. No output bytes or physical paths travel on this topic.
2. Separate event/item idempotency from atomicWorkId: repeated refresh attempts have
   distinct execution attribution. Freeze canonical event/item identities, ordering key,
   size/count limits and conflict semantics in shared fixtures. Reject changed content
   under the same immutable identity. Partition by logical output ownership where
   possible; use DB version/attempt guards for overlap across keys or multi-output events.
3. A new Platform consumer validates every item against persisted execution/work and
   output ownership; validates the complete record before mutation and applies it in
   one bounded transaction. Store inbox identity, output versions and coverage together.
   Duplicate identical events are no-ops; stale/conflicting events cannot replace a newer
   READY pointer. Batch acceptance never silently drops an invalid member. Pause/report
   poison records and retry DB failures without committing past the failing partition
   offset. Unrelated partitions may progress; no new automatic DLT/discard policy.
4. Owner amendment November 10: keep RUNNING separate, but newly declared commands
   send terminal status and registration together in one WorkerCompletionEvent. Kafka
   ACK is durable transport, not DB acceptance. Platform commits registration, status
   and eligible READY in one transaction. Queued legacy commands retain the separate
   registration/status protocol: either arrival order, duplicates, restart and replay
   remain supported. Missing registration cannot fall back to SUCCESS on enrolled work.
5. New publication order is data write -> validation -> acknowledged completion ->
   source-command commit. Legacy commands retain registration ACK -> terminal status
   ACK -> command commit. Platform completion requires committed evidence. Storage-success/event-
   failure leaves no new READY and reports explicit failure/pending until bounded
   timeout or operator resolution. Additional durable worker recovery/journaling is
   owner-deferred. Identical event/status redelivery remains idempotent; do not claim
   automatic crash recovery or silently promote an unproven orphan.
   Metadata success/failure is independent from the prior READY version: failure never
   clears the last validated pointer or treats a broken replacement as readable.

### DAG-10.b — PostgreSQL readiness, reader cutover and reconciliation

1. Implement a bounded metadata read provider/API; migrate DependencyRegistry/admission,
   exact approved-input binding, worker input validation, Query Service and Console
   discovery. Keep byte-fingerprint validation on actual reads, including indicators.
   Dataset READY and work SUCCESS remain different claims.
2. Backfill validated existing metadata/Parquet, compare DB and manifest reads in shadow,
   then cut over all readers together. Database/API failure fails closed; no mixed-source
   choice of the newest or most convenient READY. Snapshot/rollback recovery must retain
   registrations committed after cutover; stale JSON is not a safe automatic fallback.
3. Repurpose SYNC_METADATA as 12-hour reconciliation/backfill, emitting the same events
   rather than writing canonical readiness JSON after cutover. Normal output registration
   is immediate. Scope scans to affected dataset/partitions; require no relevant pending
   or running mutator and recheck an output generation/ownership fence at commit. An
   unlocked idle check followed by a scan has a race and is insufficient.
4. Timed-out workers may still write. Quarantine unresolved output ownership, reject
   late-attempt pointer replacement and retain operator diagnostics. DB fencing alone
   cannot stop MinIO mutation: cutover requires existing exact-byte checks plus a proven
   write-exclusion/version-addressability protocol for affected mutable outputs. If that
   protocol is unavailable, keep the affected reader on the guarded old route and the
   cutover gate open; never claim two matching scans prove writer termination.
5. Recovery scans validate actual dates/schema/bytes/lineage; they cannot invent execution
   ownership or promote an unproven orphan. Preserve manual recovery for uncertain output.

### DAG-10.c — Timeout watchdog and query diagnostics

Owner revision 2026-11-11: automatic expiry described below is a deferred design
under [TD-018](../../technical-debt/018-execution-watchdog-observation.md), not an active
DAG-10 acceptance gate. Keep the source/flag disabled during observation. Read-only
diagnostics, terminal-state immutability and late-writer/READY safety remain active.
The original deadline/cadence details below describe the parked implementation.

Bounded, indexed, multi-instance-safe scans select actual child executions whose outbox
is PUBLISHED, terminal status is absent and published_at is older than 30 minutes.
Do not time out unpublished dependency WAITING, infer start from preparation's RUNNING,
or extend the deadline through mutable updated_at. Transactionally recheck status and
apply FAILED/EXECUTION_TIMEOUT through normal parent/request/dependency aggregation.
A received SUCCESS awaiting registration has a separate visible completion-pending reason
and retains the same bounded published deadline; metadata lag must not wait forever.

Exclude timed-out attempts from in-flight reuse; retries create a new attempt, never
rebind frozen dependents. Late status/metadata cannot reopen FAILED or overwrite a
newer attempt's pointer. Do not auto-rerun timed-out workers before write ownership is
safe. Query diagnostics expose publish age, pending registration/status, output pointers,
attempt/request owners, consumer lag and unresolved writer ownership. Watchdog cadence
is 2 minutes by default, timeout 30 minutes; reconciliation is every 12 hours. Make units,
UTC persistence, timezone for schedule and rollout settings explicit in implementation.

### DAG-10 implementation handoff — 2026-11-01

Execute DAG-10.a -> DAG-10.b -> DAG-10.c as internal checkpoints of one increment. Do not
start reader cutover merely because DAG-10.a accepts events. Keep registration/shadow,
readiness cutover and watchdog enablement separately configurable and disabled by
default. DAG-10 is planned source work; the commands below are proposed, not run for DAG-10.

| Checkpoint | Bounded delivery and owners                                                                                                                                                                                                                                                                      | Verification required before advancing                                                                                                                                                                                                                                                                                                                               |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DAG-10.a   | Contracts/shared config: immutable IDs, bounded wire and canonical fixtures. Platform: inbox/version/coverage and transactional completion acceptance. Shared Python/Ingestor/Analyzer: one terminal completion with output evidence for new commands; legacy separate streams remain supported. | Cross-language round trip, exact coverage/valid-empty, complete-record rejection, duplicate/conflicting/stale attempts, DB/ACK failures and rollback, restart/partition replay, both legacy arrival orders, real worker -> completion -> Platform fixture.                                                                                                           |
| DAG-10.b   | Platform metadata API/provider and admission; shared reader port; Analyzer, Query Service and Console adapters; validated backfill/shadow comparison; SYNC_METADATA reconciliation every 12 hours.                                                                                               | Auth, bounded reads, exact lineage/bytes/coverage holes, API failure closed, output D versus origin T, concurrent scan/commit fencing, all-reader parity and rollback retaining post-cutover registrations. A stale worker that can still overwrite mutable bytes blocks that output's cutover; record the ownership/version-addressability prerequisite explicitly. |
| DAG-10.c   | Existing diagnostics remain active; automatic expiry/watchdog is owner-deferred to TD-018 during observation, source retained and disabled.                                                                                                                                                      | Current scope: truthful completion/ownership diagnostics, immutable terminal state and safe late completion. Future watchdog deadline/scan/recovery acceptance belongs to TD-018; no automatic unsafe retry is authorized.                                                                                                                                           |

Cross-service impact: Platform owns schema/consumer/API/watchdog; Ingestor and
Analyzer own actual output declarations and registration publication; py-common
owns reusable publisher/read ports; contracts owns schemas/fixtures; Query Service
and Console preserve discovery/schema/partition/query behavior through the provider.
Database indexes/transactions, shared Kafka config, deployment authentication,
topic provisioning, backfill/shadow/drain runbooks and diagnostics all change.
Reconcile fresh graph impact with these owners before editing shared boundaries.
WRK workers/writer/concurrency and trace/query-snapshot implementation stay deferred.

Proposed Nx verification, after the relevant source exists:

```text
nx run contracts:test --skip-nx-cache
nx run platform:coverage --skip-nx-cache
nx run analyzer:coverage --skip-nx-cache
nx run ingestor:coverage --skip-nx-cache
nx run py-common:coverage --skip-nx-cache
nx run py-common:test-integration --skip-nx-cache
nx run query-service:test --skip-nx-cache
nx run omni-console:test --skip-nx-cache
nx run platform:test-integration --skip-nx-cache
nx run platform:test-atomic-sharing --skip-nx-cache
nx run platform:test-overlap --skip-nx-cache
nx run platform:build --skip-nx-cache --args="-x test"
```

Add focused tests for the new DAG-10 consumer/readiness/watchdog symbols through the
existing platform:test target; establish the exact names after implementation.
Require attributable >=80% line/branch, a source/criterion/test matrix, graph change
detection, docs synchronization and a complete DAG-10 check_result manifest. Native
Windows compiler prerequisites must be resolved or an equivalent pinned generation
fallback explicitly recorded. Broad DAG-08/DAG-09 PASS is not DAG-10 evidence. Commit each
checkpoint only when separately authorized; no runtime activation is authorized here.

### End-to-end work identity and reserved query tracing

Owner clarification (2026-10-30): work identity must survive every boundary from
accepted atomic expansion through outbox, worker, future writer, registration,
Platform persistence and output-version provenance to queries consuming that output.
Prepare the trace extension contract now; **do not implement tracing in DAG-10**. No
tracer SDK, span collection/export, query schema migration or new telemetry service
is authorized by this plan update. DAG-10 registration must preserve provenance; future
trace instrumentation/persistence remains separately scoped, not an DAG-10 completion gate.

#### Canonical names and current-source mapping

| Meaning                 | Canonical boundary name                        | Existing source/storage and planned handling                                                                                                                                                                                                                                                                                                                                                                                                  |
| ----------------------- | ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Immutable atomic work   | `atomicWorkId`                                 | DAG-08 JSON/Pydantic alias; Python attribute `atomic_work_id`. Platform snapshot stores the same value as `meta_json.workIdentity` and `meta_json.workExpansion.atomicWorkId`; status helper carries `metaJson.atomicWorkId`. Treat `workIdentity` as the existing persisted alias, not another ID. At DAG-10 boundaries normalize to `atomicWorkId`, compare all present aliases and reject mismatch; do not rewrite old snapshots/triggers. |
| Atomic attempt          | `atomicAttemptId`                              | Existing graph parent `meta_json.atomicAttemptId` maps to `atomic_work_attempts.id`. Resolve child -> attempt through persisted execution membership; do not assume every current command carries it. Replace the generic proposed DAG-10 `attemptId` with this exact name.                                                                                                                                                                   |
| Work day                | `businessDate`                                 | Atomic envelope day; persisted/status `workBusinessDate` is the same day. Parent `businessDate` can be a different preparation anchor; output coverage may contain historical T. Never overwrite these meanings.                                                                                                                                                                                                                              |
| Executions              | `executionId`, `parentExecutionId`, `jobRunId` | Existing execution/run fields; preserve each separately from work hash and attempt.                                                                                                                                                                                                                                                                                                                                                           |
| Accepted graph request  | `graphRequestId`                               | Existing requester metadata; do not overload HTTP `requestId`. Shared work can have multiple graph-request owners.                                                                                                                                                                                                                                                                                                                            |
| Diagnostic flow/request | `correlationId`, `requestId`                   | LOG names; HTTP X-Correlation-ID/X-Request-ID and Kafka x-correlation-id/x-request-id. Diagnostic only, never ownership/dedup/authorization.                                                                                                                                                                                                                                                                                                  |
| Query                   | `queryId`                                      | Existing Query Service public alias; Python/SQLite/audit use `query_id`. Do not create `queryExecutionId` or equate queryId with a work/execution ID.                                                                                                                                                                                                                                                                                         |
| Version                 | `dataVersion`                                  | Existing logical output/input fingerprint; current Query Service persists `data_versions`. Work identity alone cannot identify the exact bytes read.                                                                                                                                                                                                                                                                                          |

The canonical work tuple remains jobType/workType/workKey/businessDate/effective
parameters. Trace context, query IDs, registration IDs, attempt IDs, cron and definition
IDs never enter that hash. Re-execution keeps atomicWorkId but gets a new execution/
atomicAttemptId; transport replay preserves its original attempt. A business-changing
parameter/date/scope creates a different atomicWorkId. Every registration array member
and every future writer intent retains its own provenance; no batch-level work ID can
replace per-member IDs. Output versions may combine several works: preserve many-to-many
provenance with bounded/paged links, not a single last-writer work ID.

#### Reserved trace context and persistence boundary

Reserve an optional diagnostic `traceContext` extension, with W3C `traceparent` and
`tracestate` transport semantics; future derived diagnostic field names are `traceId`,
`spanId`, `parentSpanId`. These are not new business-envelope routing fields. Keep them
out of parameters, work hashes, writeKey, intentId and dataVersion. Do not generate fake
trace values or require tracing to dispatch/read/complete work. Preserve existing
correlation/request header names rather than inventing another debug identifier.

`meta_json` is the physical Platform storage column; `metaJson` is the existing wire
alias and `meta_json` the Python attribute. Future optional persistence may use
`meta_json.traceContext` (wire `metaJson.traceContext`) with a structured object, while
correlationId/requestId and existing identity keys keep their established names.
Current Platform metadata merge stringifies values, so nested typed context preservation,
reserved-field validation and delayed outbox propagation need an explicit future adapter/
migration design; a documented JSON key does not mean the current code preserves it.
Trace context must not overwrite immutable accepted work or approvedInputs.

A shared ancestor or a physical writer batch can serve several request/trace roots.
Reserve multiple span/provenance links rather than choosing one root and erasing others.
Future instrumentation propagates through preparation -> outbox -> Kafka consume ->
compute -> storage -> writer intent/batch -> registration -> Platform upsert/status.
Replay records additional processing spans linked to the original attempt, while query
reads start their own trace and link to producer provenance instead of reusing producer
trace/span IDs. Optional trace absence leaves an explicit unknown, never inferred ancestry.

#### Query-level persistence extension — reserved, not implemented

Prepare a per-query diagnostic snapshot contract in Query Service's durable query/audit
boundary, keyed by existing queryId, with optional meta_json/traceContext storage when
implemented later. QueryStore currently uses SQLite and has no meta_json column;
QueryAuditEvent already has query_id, sql_hash and data_versions. Do not imply these
currently persist traces or move query history into Platform PostgreSQL in this plan.

Reserve trace linkage at both the query request and the actual read/statement level:
metadata lookup, version binding, DuckDB execution, storage read and cache hit. Persist
query -> exact logical inputs/dataVersion -> registration/provenance -> atomicWorkId +
executionId + atomicAttemptId where known, and upstream version links. Capture the
versions actually bound/read during the query; never reconstruct provenance later from
current READY pointers. Multi-dataset/multi-work queries retain all bounded/paged input
links; cached responses retain the originating data versions/provenance but have a new
query invocation/context. Distinguish request context from the producing work context.

Future query diagnostics can record operation, timestamps/duration, result/error, cache
state and sql_hash alongside optional trace/span context. Never persist raw SQL, provider
secrets, credentials or arbitrary payloads in trace metadata by default. Define retention,
size limits, authorized lookup and indexed queryId/work/version linkage when activating
this work; no high-cardinality trace/work/query IDs in metrics labels. Query tracing must
cover failures/timeouts/cancellation as well as successful reads. Internal metadata SQL
calls may have operation spans; they do not borrow Query Service queryId unless invoked
within that actual query context. No query-level runtime collector/store change now.

### Writer reuse and separation

After DAG-10 implementation, consumers publish registrations individually or in bounded arrays. The future
WRK writer will collect compatible durable write intents, batch physical output
writes, then publish the same registration arrays carrying each original execution/work
identity. Platform remains sole metadata DB owner and performs bounded bulk upserts;
no writer PostgreSQL access, graph expansion or new definition catalog is needed.
Carry canonical atomicWorkId/atomicAttemptId and optional diagnostic context per item,
including all producer links when several works share one physical output batch.

Keep atomic work identity, output writeKey, intentId and registration event/item identity
separate. Buffering is future WRK work; DAG-10 does not implement a writer or RAM-only durable
handoff. WRK source-after-intent and writer-after-output/status offset boundaries
must also include acknowledged registration and Platform's metadata completion gate.

### Cross-service impact and required evidence

Graph discovery/impact/change tools are unavailable in this session. The following is
manual documentation impact reconciliation, not graph output or executable evidence.
Refresh graph analysis and concrete source/test inventory at implementation.

| Surface                            | Planned impact / regression obligation                                                                                                                                                                                                                                               |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Platform                           | New array consumer/inbox, bulk metadata transaction/API, READY provider, pending-status correlation, attempt/terminal fences, watchdog, parent/request/dependency aggregation.                                                                                                       |
| Analyzer                           | Emit complete validated outputs after storage, preserve as-of/output dates, exact-byte approval checks and no-output reasons; no direct DB access.                                                                                                                                   |
| Ingestor                           | Same publisher contract for prices/symbols/other outputs; preserve provider retry, data validation and offsets.                                                                                                                                                                      |
| Query Service                      | Replace manifest discovery/READY provider through authenticated API; preserve bounded DuckDB queries, schema/partition browsing and version checks. Reserve queryId-level durable trace/input-provenance snapshots; no tracing implementation or QueryStore schema change in DAG-10. |
| Console                            | Retain discovery and data-health behavior; use existing proxy/auth boundaries, no DB credentials or browser-to-Kafka.                                                                                                                                                                |
| Shared contracts/py-common/configs | Versioned envelope, identity alias fixtures, generated boundary types/adapters, shared publisher/read provider, topics/groups and limits. Reserve optional diagnostic traceContext extension without changing hash or requiring tracing; no hand-edited generated code.              |
| Persistence                        | Forward-only inbox/version/coverage/completion schema, uniqueness, indexes, transaction/concurrency/migration/backfill and rollback evidence; do not change V1–V18.                                                                                                                  |
| Operations/tests                   | Topic provisioning/ACL/retention, consumer lag, poison recovery, failure/restart/rebalance, idle-scan races, 12-hour/2-minute/30-minute schedules and retained-data rollout.                                                                                                         |
| Writer/WRK                         | Reuse metadata contract after durable batch writes; independent service/concurrency/buffer/intent implementation stays deferred.                                                                                                                                                     |

### Repository Guidance Updates

Plan/registry/roadmap, release notes, ADR-008/ADR registry, architecture, Kafka/data-lake/
database/flow/deployment docs and documentation indexes record planned scope now.
AGENTS and plan governance retain current manifest rules with a link to the future scoped
exception; CLAUDE and .roo rules delegate the boundary to canonical guidance. Existing
service guides, ownership map, analytical flows and historical metadata DATA remain
current-runtime references: no source, endpoint, output path or owner changes in this
planning-only patch. At implementation update each directly impacted guide, source field/
DTO inventory and API contract, plus operational runbooks; do not present planned behavior
as implemented. No new verification permissions or tooling workflows are introduced.

### Static documentation review — 2026-10-30

Reviewed DAG-10's unique registry ID, reciprocal DAG-09 dependency, mandatory plan sections,
contract/ADR exception, canonical links, writer reuse and current-versus-planned
wording. Identity naming was reconciled against AtomicWorkEnvelope/carry_work_status,
JobService snapshots/status merging, GraphWorkRequestService and QueryStore/audit.
This identifies existing aliases and missing nested/query trace persistence, not a
claim of runtime propagation. Trace reservations are aligned with LOG
correlation/header names, existing no-trace MVP scope and deferred LOG/WRK status.
Registry, roadmap, ADR/indexes, field inventory, release notes and directly
impacted canonical docs agree on pending DAG-10; no runtime/source completion is claimed.
CLAUDE delegates to AGENTS and needs no duplicate rule. Static review found no remaining
contradiction in the changed planning scope. Required graph impact/change detection
remains unavailable; graph-backed synchronization evidence is incomplete and must be
refreshed at implementation. No executable checks or link checker were run.

### Verification

No checks are run or authorized by this planning change. At implementation, map every
changed/directly impacted production symbol and acceptance criterion to executed tests;
require >=80% attributable line and branch coverage of critical components, not aggregate
suite totals. Cover Java/Python producer-consumer parity, malformed/oversized arrays,
empty output, immutable duplicate/conflict, overlapping versions/attempts, both stream
orders, timeout races/late writes, DB/Kafka/storage outages, partial multi-output writes,
restart/rebalance/offset prefixes, auth, exact date gaps and READY-last failures. Exercise
real PostgreSQL migration/bulk upsert/locks and retained-data shadow/cutover/rollback.
Select concrete Nx commands from declared project targets within the authorized
implementation scope under AGENTS.md; routine verification needs no separate
command approval. Record required checks through tools/check_result.py under
DAG-10. Explicit owner review remains required for owner attestation; agent-run
PASS alone cannot provide it. Never fabricate test, coverage, CI, provider or
deployment evidence.

### Acceptance Criteria

November 18 owner scope amendment: [TD-020](../../technical-debt/020-session-runtime-operations.md)
defers fleet-wide continuous rollout/recovery qualification and 12-hour schedule
activation for session-based operation. They are nonblocking for current DAG-10;
affected-scope pinning, proof/byte validation, matched services and bounded recovery
remain required. This supersedes broader operational-blocker wording in earlier
dated checkpoints without changing their recorded results or completing DAG-10.

November 18 retained amendment: [MBB Signals and reader/repair checkpoint](../../references/020-i10-postgres-only-cutover.md#november-18-retained-signals-and-readerrepair-checkpoint)
executes the subsequently approved HOSE Symbols prerequisite and bounded MBB run.
All four members succeed; exact Query/frozen-input reads and accepted-byte repair
preserve ownership/history. Full read-only parity is 59/59; 56 partitions remain
unpinned. Full rollout/recovery, 12-hour reconciliation activation and owner review
remain open, so no additional completion checkbox or status promotion is inferred.

November 17: optional symbolKey for the approved bounded backfill API is implemented
and verified (4/4 gate), preserving complete declared membership and request-bound
idempotency. PostgreSQL-only Signals/canonical-repair E2E passes on disposable
infrastructure. The retained MBB preview preserves all three work IDs but requires
an additional exchange-wide Symbols prerequisite outside the approved output
boundary. That scope awaits approval; no retained dispatch or acceptance checkbox
is inferred. See [current evidence](../../references/020-i10-postgres-only-cutover.md#november-17-postgresql-only-e2e-and-retained-scope).

November 16 owner amendment: [PostgreSQL-only readiness and JPA schema](../../references/020-i10-postgres-only-cutover.md)
retires legacy JSON/shadow parity as an authority gate. Replacement evidence must
prove registered PostgreSQL work/attempt/version coverage, exact bytes and no
fallback with missing/corrupt JSON or API failure. The earlier failed legacy
comparison remains historical; full inventory, reconciliation and rollout/recovery
requirements are not waived. DAG-10 remains in_progress.

November 12 reconciliation: the seven checked criteria below are proven by the
recorded local/disposable evidence in [the criterion matrix](../../references/019-i10-review-20261111.md#acceptance-criterion-reconciliation).
They do not imply retained deployment, reader cutover or overall DAG-10 completion.
The three unchecked criteria retain their operational/owner evidence requirements.

The [November 16 main review and fresh preflight](../../references/019-i10-review-20261111.md#november-16-main-reconciliation-and-fresh-preflight)
observe V26/versioning already present, but no pinned storage heads or immutable
READY history. This refresh does not close any of the three operational criteria.

Later November 16, the [owner-approved retained pilot](../../references/019-i10-review-20261111.md#november-16-approved-retained-pilot)
pins three physical baselines and preserves logical history. Legacy manifest/byte
parity fails, so cutover, dispatch and retained rollback remain unexecuted. No
unchecked criterion is closed and no acceptance scope is changed by this result.

- [x] Versioned topic/array contract, paired producers and Platform consumer agree;
      bounded size/count, idempotency, validation and partition-offset behavior are proven.
- [x] Only durable validated outputs grant exact work/date coverage; valid-empty never
      fabricates READY, and failed replacement retains the last valid version.
- [x] Both stream orders/replay/restart converge; authoritative SUCCESS requires complete
      metadata registration or explicit valid-empty, and failures cannot reopen terminal work.
- [x] All applicable readers use PostgreSQL via approved boundaries after verified
      registered-output coverage/cutover; exact work/attempt/version and byte/lineage
      checks remain required, with no retired JSON dependency or API-error fallback.
      Consolidated November 23 from the November 16-20 source, retained reader/
      repair, full physical baseline and BANKS evidence; this does not make
      unregistered history READY or qualify continuous fleet recovery.
- Deferred to [TD-020](../../technical-debt/020-session-runtime-operations.md) by the
  owner on November 18: fleet-wide continuous rollout/recovery qualification and
  activation of reconciliation every 12 hours. Omni currently runs by session.
  Affected-scope pinning, matched services, safe ownership, exact proofs/bytes,
  READY-last and bounded recovery remain mandatory; scan/write races cannot
  promote unproven data. No automatic startup catch-up is introduced.
- Deferred to TD-018 by the owner on November 11: automatic watchdog cadence,
  published deadline, scan races and activation. Keep the source disabled during
  observation; terminal immutability, late-writer safety and diagnostics remain active.
- [x] Late workers/status/events cannot corrupt current readiness or substitute attempts;
      mutable-object safety is proven before each affected reader cuts over.
- [x] End-to-end atomicWorkId and per-output provenance retain execution/atomicAttemptId;
      aliases normalize consistently and batch/multi-work attribution is not lost.
- [x] Optional trace/query extension names, durable query snapshot boundary and
      multi-root linkage are documented; no tracing implementation is required in DAG-10.
- [x] Writer can emit the same metadata arrays after future batches; no WRK activation,
      direct worker DB access, new topology authority or physical-path business routing.
- [x] Source/field/test/coverage matrix, migrations, affected-scope rollout/recovery, cross-service docs
      and owner-local verification gates are complete before DAG-10 completion.
      November 24: parent DAG-10 PASS 28/28 plus explicit owner review;
      [completion scope and evidence](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).

## Sector Transition outcomes as-of correction — 2026-10-30

Owner approved: an outcomes command on day **D** scans saved predictions from
origins **T < D**, scores every configured horizon with sufficient subsequent
trading-session observations available by D, and appends only missing outcomes.
ANALYZE remains independent; the outcomes graph still depends on sector features,
not ANALYZE, and never generates missing predictions itself.

Wire fields and atomic identity are unchanged. For outcomes specifically,
`businessDate` and existing `evaluationDate` mean scan/as-of day D; for ANALYZE,
`evaluationDate` still means forecast origin T. Output `evaluation_date` remains
that original T, `resolved_date` is the horizon's realized session date <= D, and
`target_date` preserves the saved prediction value or resolves a missing target
from the observed horizon. One GLOBAL work for D can append many T/horizon rows.
Legacy JSON without the atomic envelope also uses its evaluationDate as D.

The worker filters strategy/timeframe/classification/universe/focus/horizons,
excludes saved outcome identities before loading features, and cuts all feature
reads and calculation inputs at D. Horizons count distinct observed sessions,
not calendar-day offsets. Duplicate sessions, missing origin history/sector rows
within an otherwise mature session window, non-finite returns and malformed keys
are errors; they are not silently converted into zero-return observations.
No external market-calendar completeness guarantee is added by observed-session
validation. Immature horizons remain pending for a later day.

Valid no-op jobs return SUCCESS with recordsProcessed=0, no output write, and
`metaJson.resultReason`: NO_PREDICTIONS, NO_ELIGIBLE_PREDICTIONS,
NO_MATURED_PREDICTIONS or ALREADY_EVALUATED. A successful append uses
OUTCOMES_APPENDED and counts only newly inserted rows. Status also carries
`asOfDate` and `evaluationDateRole=AS_OF_DATE`; genuine failures remain ERROR with
as-of/domain context. SUCCESS alone does not assert an outcomes dataset exists or
is READY. This is an explicit valid-empty policy for this job, not global closure
of the separate empty-output debt.

Prediction, decision and probability writes now use immutable identity merges:
identical replay is a no-op, changed stored values under the same key are rejected.
All three analysis outputs are checked for conflicts before any is written.
Outcome appends also reject conflicts at the final re-read/merge, retain old facts
and never revise an already evaluated row after historical feature corrections.
Paths, row keys, analytical columns, metadata discovery ownership and canonical
Parquet business-date types stay unchanged. There is no retained-data rewrite.
Existing malformed/duplicate identities fail explicitly and need a separate repair;
there is no automatic historical dedup or destructive migration.

This remains application-level read/merge/write. It does not provide distributed
writer exclusion, atomic publication across the three analysis objects, new model
version management or protection from unrelated external object writers. Coordinate
Analyzer rollout/drain old workers because outcomes date semantics and append
behavior change; do not roll back to an upsert writer over frozen predictions.
Future WRK writer can reuse result + unchanged atomic identity/execution
context, with its own output writeKey/intentId and durable output guarantees.

| Impact/source                                      | Regression source and owner-local evidence needed                                                                                                                                                                       |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Analyzer calculations/selection                    | Multiple historical origins, 1/5/10-session maturity, D cutoff/future poison, origin preservation, legacy prediction aliases, invalid sessions/returns: `test_sector_transition_as_of.py`, existing calculation suites. |
| Analyzer handler/records merge                     | Atomic/legacy command interpretation, missing predictions and immutable replay/append/conflict, no writes for valid-empty or error, preserved facts: new as-of suite and adapted `test_sector_transition_handler.py`.   |
| Analyzer Kafka/message model                       | SUCCESS reasons/asOfDate/role and unchanged atomic attribution; real-error status; analyze status remains compatible.                                                                                                   |
| Platform/graph/Ingestor/shared contracts/py-common | No production/wire/schema/graph changes. GLOBAL work day D and existing feature ancestors are reused; no new Java fields or protobuf/generated output. Uses existing py-common cutoff and date contracts.               |
| Storage/Query/Console                              | Same paths/keys/columns and existing authenticated execution status; additive status metadata. No Query/Console API/UI edits. Discovery remains SYNC_METADATA.                                                          |
| Writer/deployment/operations                       | Sequential immutability only, coordinated worker rollout, no migrated environment, writer/WRK remains deferred.                                                                                                         |

New and adapted regression source is **NOT RUN** under the owner's local-verification
preference. DAG-08/DAG-09 remain verification_pending; no closure, coverage, attestation,
provider/container/CI or deployment PASS is claimed. Recommended owner targets:
`nx run analyzer:test`, `nx run analyzer:coverage` plus declared Analyzer lint/build
and scoped Platform/worker integration replay/metadata gates. Require attributable
coverage for calculations/selection, immutable merge, handler and Kafka branches
rather than broad totals. Record required checks with `tools/check_result.py` under
DAG-09, summarize and confirm the conclusion is ready before agent consumption.

Documentation synchronization: this plan, registry, release notes, Sector Wave flow,
Kafka/data-lake contracts, Analyzer guide, deployment, empty-output debt and writer
boundary/field inventory are updated. Architecture, database, indexes, ADR and agent
rules need no change: same services/ownership/paths/schema, no tool or permission
change and no new increment. Graph tools remain unavailable; direct caller/contract
review and static link/status consistency review are not executed verification.

## DAG-09 signal entry correction — 2026-10-30

Fixed the source-only DAG-09 selector introduced in `771d03c`: treating the entire
SYNC_SIGNALS JobType as covered by TREND evaluation removed standalone ICHIMOKU
and CONFIRMED entries. `GraphScheduledEntries` now shares the strategy-qualified
edge predicate in `StaticTopologyDeclaration` with `GraphWorkExpansion`. Only a
matching evaluator suppresses its signal preset; different timeframe, narrower
exchange coverage, restricted date/scope or nested request overrides conservatively
retain a standalone entry. Inactive, schedule-disabled and retired evaluators
cannot suppress work. Default strategies normalize through JobConfigMapper.

Seed-based expected entry count is **7**, not 5: EVALUATE_SIGNALS, standalone
ICHIMOKU and CONFIRMED signals, rotation backtest, transition analyze/outcomes and
metadata. This is a static expectation, not an executed scheduler measurement.
CONFIRMED retains its intraday ancestor path. Definition consolidation counts and
atomic identities are unchanged: symbol jobs remain symbol + day + parameters;
other job types retain their declared EXCHANGE/SECTOR/GLOBAL units.

Regression source: `GraphScheduledEntriesTest` covers seed count, matching/default
strategies, disabled/retired evaluators and partial timeframe/exchange/request
coverage. `SchedulerEntryClaimTest` checks the bounded repository handoff;
`GraphWorkRequestsPostgresTest` adds real claim selection of all seven seed entries.
These and existing graph/Platform coverage suites are **NOT RUN** at owner request.
DAG-08/DAG-09 remain verification_pending. No activation or migration changes.

Blast radius: Platform graph predicate, scheduler selection and regression source
only. Kafka/worker/writer/Query/Console contracts, schema, storage, defaults and
historical V1 paths are unchanged. Graph tools remain unavailable; direct caller
inspection supplies the impact boundary, not graph/test evidence. Registry, release
notes, execution flow and Platform guide carry the corrected selection rule.
Architecture/data/deployment/ADR/agent guidance need no additional change because
the correction restores planned strategy coverage within the documented DAG-09 route.
Static documentation review preserves status/dependencies, links and writer scope;
no executable checker or fresh coverage claim is made.

## DAG-09 full source delivery and review handoff — 2026-10-30

**DAG-09 verification_pending: DAG-09.a/b/c source delivered, verification not run.** Owner
requested latest branch plus all remaining DAG-09 implementation and a commit, with
implementation decisions recorded for later review. The previous owner-local
verification preference remains in force. This authorizes source development over
DAG-08's still-open closure prerequisite; it does not close DAG-08 or any DAG-09 acceptance/
coverage/deployment gate. Base: `5eb0cbc`. Earlier local DAG-09.a and indicator-binding
PASS evidence below is preserved and does not verify these runtime changes.

### Goal and outcome

Compose the existing JobType graph with DAG-08, make each atomic ancestor an independent
one-step JobRun, acquire matching in-flight attempts once, attach request membership
and dependencies, and consolidate equivalent scheduled presets in the existing
`job_definitions` catalog. No second definition catalog or physical dataset path.
The existing definition-scoped V1 route remains available when the new flag is off.

### Dataset, metadata and algorithm outputs

No new analytical dataset, discovery document, algorithm feature or strategy.
Operational outputs are V17 atomic work slots/attempts, immutable upstream-attempt
bindings, accepted request graph/membership, requester execution status and V18
consolidation inventories/history aliases. SYNC_METADATA remains discovery owner.
DAG-08 worker semantics, logical paths and READY-last/exact-version guards are reused.
Metadata publication remains independently scheduled/triggered: graph completion
does not refresh discovery. Operators must retain discovery refresh after writes;
WAITING on stale/missing READY metadata is deliberate, not a graph success bypass.

### DAG-09.a runtime graph composition

`GraphWorkRequestService` uses the existing `GraphWorkExpansion` and real producer
preview to capture descriptors once; `persistAtomicRunStep` allocates real execution
IDs without a second expansion/catalog-membership read. Strategy, timeframe,
classification level, date/current catalog and scope projections remain owned by
existing static rules/presets. Definitions are locked in UUID order for one accepted
configuration/catalog snapshot; these deliberately coarse locks serialize competing
preparations until commit. A transaction-level SHARE lock on symbols freezes membership/classification through
all projected previews, including inserts. This temporarily blocks catalog writers;
measure retained-catalog latency/contention before activation. Membership is
materialized once per expansion.
The existing graph bounds (20,000 works, 100,000 edges, 1,024 expansions and 200,000
candidate visits), transaction timeout and provider/current-snapshot limits apply;
large retained catalog/latency behavior still needs local performance evidence.
JPA tracking clears after each closed one-work run to avoid graph-wide dirty checks.

Each work gets a one-step V1 JobRun with its original definition identity/scope/day,
parent, one child and one outbox command. Existing V12/V13 closure and path checks
still apply. Cross-work dependency instances live in V17, without rewriting old
frozen paths/fingerprints. A requester has a separate execution and accepted graph;
its returned execution UUID remains usable by the existing status endpoint.
The separate read-only `planGraphExpansion` API remains a preview and does not acquire.

### DAG-09.b acquisition, completion, cancellation and retry decisions

- Work identity remains the unchanged DAG-08 hash. Attempt UUID, execution UUID and
  requester UUID have separate meanings. A slot row locks acquisition; sorted slot
  locking plus atomic DB transactions prevents duplicate overlapping acquisitions.
- Policy is **IN_FLIGHT_ONLY**: reuse PENDING/RUNNING work only when the exact sorted
  upstream attempt UUID list also matches and no upstream has failed. Completed,
  failed or differently bound work creates a new attempt. There is no permanent
  SUCCESS/freshness cache and no automatic in-place retry of an immutable attempt.
- A request freezes target IDs, definition provenance and its attempt membership.
  Exact idempotency replay returns that request's original execution, including
  FAILED/CANCELLED; changed target/parameters under the same key is rejected.
  Internal `retry` requires an owned terminal request and a new manual key; it
  prepares a new graph with `retryOf` correlation. Scheduled refresh uses the next
  due key. Old dependent attempts never switch to a newer ancestor attempt.
- V17 guards prohibit changing/deleting accepted bindings/membership and require
  both graph and attempt closure before commit. Reuse is execution sharing, never
  dataset READY, approved-version safety or writer exclusion by itself.
- `atomic_work_admissible` is applied before candidate limits in planned, legacy,
  disabled-planner and fallback paths and again at claim/publish renewal. It checks
  an active requester and SUCCESS of the exact referenced upstream child attempts.
  Existing JobRun checks, DependencyRegistry, approval binding and fenced outbox
  claims remain separate and mandatory.
- Cancel is owner-scoped and removes only the request's interest. Other owners keep
  the work eligible. No in-flight worker is killed; already-publishing work may
  finish. The November 7 DAG-10 closed-owner checkpoint supersedes ownerless
  reattachment: new requests require a live owner to share an attempt. Safely
  never-dispatched orphans settle as FAILED/REQUEST_CLOSED; uncertain dispatch
  stays for review. Membership/history are never deleted. No public generic
  manual/cancel/retry command API is enabled here.
- The bounded reconciler propagates upstream FAILED/ERROR/BLOCKED to unpublished
  dependents, closes atomic parents/runs, and aggregates target status into requester
  executions. Request pages use a rotating advisory cursor; cursor loss on restart
  does not change durable membership. Parent/run/failure pages are bounded to 100.
- Expired leases retaining tokens can now save WAITING/retry and BLOCKED decisions;
  live claim tokens remain fenced. This removes the reviewed stale-token persistence
  gap in source; READY-row progress and failure propagation still need execution.

### DAG-09.c definition inventory, consolidation and rollback decisions

`DefinitionConsolidationService.inventory` groups active scheduled presets only
when source, JobType, fallback order and all non-selector configuration match.
Strategy, classification, readiness policy and global output universe differences
stay separate. SYMBOL and sector-feature presets may union `sectorCodes`; an empty
selector means the full universe and absorbs subsets. Global writers require exact
configuration equality. Groups of one are retained unchanged.

The retained definition is deterministic by cron string then UUID; the first next_run
is the earliest former next_run (or immediate if any was null), then its retained
cron governs the combined scope. Former staggered cron cadence is intentionally
consolidated, not claimed equivalent. Inventory records every old source/type/cron,
config/fallback, schedule flag and next_run for review. Active leases reject the
operation. `schedule_enabled=false` and `canonical_definition_id` retire scheduling
on redundant rows while preserving their original configs, IDs, cron, active/manual
capability, history FKs and frozen paths. No old rows are deleted or reparented.
Graph ancestor selection uses retained presets; explicit internal manual targeting
of an old row keeps its original subset preset. Scheduler selects terminal entries with strategy-qualified signal coverage
from the active scheduled catalog; metadata remains independently eligible. This affects only
the opt-in graph route; legacy terminal-definition selection remains unchanged.

Seeder synchronization preserves applied retained/retired presets. Historical
`findLastOffset` includes the alias group, keeping offsets available from retired
IDs; DAG-08 atomic dates remain the execution authority. `rollback(changeId)` restores
preset config/schedule links only if config/source/type/cron/fallback/lease state
still matches the inventory. It does not rewind next_run or alter past executions.
Conflicting operator edits fail explicitly. V18 is additive and changes no schedules
by itself; `consolidate` is explicit or enabled by the startup flag below. No retained
consolidation or rollback was executed in this task.

### Contract and cross-service impact

| Owner / source                                    | Impact and local evidence to obtain                                                                                                                                                                                                                                                            |
| ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform graph/producer/preparation               | New runtime materialization and returned requester status; existing composer/route tests plus `GraphWorkRequestsPostgresTest` overlap, concurrent acquire, exact replay, failure/refresh/rollback and status cases.                                                                            |
| Platform outbox/planner/claims                    | Atomic barrier on every candidate/claim/renew path, terminal JobType scheduling and expired-token repair; planned/fallback/disabled/retry and stale/live lease cases must run.                                                                                                                 |
| Platform definition/catalog/seeder/offset readers | Canonical selector union, stopped redundant schedules, preserved seed/manual/history/offset behavior; `DefinitionConsolidationTest` and PostgreSQL migration/consolidation/rollback cases.                                                                                                     |
| Platform operations/security                      | Additive authenticated GET `/api/v1/jobs/atomic-work/requests/{id}` and `/consolidations` (last 100); existing status endpoint retained. Request UUID is in request execution metadata. No public mutation API; auth/not-found/diagnostic regression required.                                 |
| Database                                          | Forward V17/V18 only; guards, FKs, deferred closure and alias view. V1–V16 checksums/data/paths unchanged. Latest migration-count assertions move to 18. Upgrade, dirty-data, rollback-conflict and concurrent isolation checks required.                                                      |
| Analyzer/Ingestor/py-common/contracts             | No source or wire change in DAG-09: unchanged atomic envelope/approval/status fields; actual workers must be exercised with shared attempts. Existing indicator READY/approved metadata plus exact-byte binding repair remains, not broader version safety.                                    |
| Query Service/MinIO                               | No read schema/path/owner changes; concurrent different identities can still target the same object. Container integration/READY/lineage remains required; no writer exclusion claim.                                                                                                          |
| Console                                           | Existing definition/execution DTOs unchanged; requester execution reports aggregate status. New diagnostic endpoints are additive; no new UI. Old rows remain active presets even when scheduling is disabled; inspect consolidation inventory rather than infer scheduling from active alone. |
| Configuration/deployment/writer                   | Opt-in flags below; writer/result intents, physical output writeKey, intentId and durable writer offset loops stay WRK/WRK. Accepted work identity/execution context is reusable unchanged.                                                                                                    |

The code-review graph connector is unavailable in this environment. Source impact
and post-edit analysis use direct Java/SQL/Kafka/status/storage/deployment ownership
inspection; no graph impact/change-detection PASS is claimed. No test/build/lint/
format, migration, provider, container, coverage or CI command ran in this delivery.
New test source is NOT execution evidence. Existing DAG-09.a/DAG-08 repair reports are
historical source-bound evidence; they do not cover these edits. Require the full
criterion/source/test matrix and >=80% attributable line/branch coverage for every
critical changed/directly impacted component before closing DAG-09.

### Flags, rollout and rollback

Defaults remain preparation=false, planning=true, graph-expansion=false and
consolidation=false. Set `app.scheduler.job-run.graph-expansion-enabled` (env
`APP_SCHEDULER_JOB_RUN_GRAPH_EXPANSION_ENABLED`) only with preparation and planning;
invalid combinations fail startup. Definition consolidation is explicitly separate:
`app.scheduler.job-run.definition-consolidation-enabled` (env
`APP_SCHEDULER_DEFINITION_CONSOLIDATION_ENABLED`) applies after seeding at startup.
Prefer a maintenance window with scheduler claims paused; active leases reject
consolidation. Baseline graph checks do not activate retained environments.

Deploy V17/V18 with the matching Platform build; keep matching DAG-08 workers. To stop
new graph requests while draining existing ones, pause scheduler scanning externally
and keep graph reconciliation, preparation and guarded dispatch configured; graph
requires preparation at startup. Do not set an invalid flag combination. Disable graph only after active graph requests drain/cancel;
otherwise the graph-only reconciler stops. Old V1 runs continue on the existing
path. Keep V17/V18 functions and snapshot-aware build while graph outbox/work remains;
rolling back to binaries that omit the atomic barrier can publish downstream early.
Rollback consolidation through the stored change IDs before returning to old catalog
scheduling. Do not drop migrations, rewrite frozen paths or re-expand old requests.

### Owner-local verification handoff and documentation audit

Recommended **NOT RUN** targets: `nx run platform:test`, `platform:coverage`,
`platform:build`, project Java format target, `platform:test-integration` and
`platform:test-overlap`; re-run impacted `py-common`, Ingestor, Analyzer and Query
Service targets through their declared Nx projects. Cover graph flags/default
compatibility, all job types/strategies/scopes, concurrent overlap, restart,
idempotency conflicts, immutable/missing closures, failures and retry, cancellation
before/after publish, no-owner parking, stale/live leases, fairness with READY work,
upgrade from V16, existing V1 snapshots and seed/consolidation/offset/rollback parity.
The overlap probe must retain all version/lineage assertions. Do not infer PASS from
source, fixture counts, previous gates or commit/push.

Record each required local check with `tools/check_result.py init` and `run` or
`import-log` under DAG-09, then summarize and confirm the compact conclusion is
ready. Agent reads only `python tools/check_result.py conclusion --increment P14-I9`.
No completion/attestation was fabricated. DAG-08 remains verification_pending; DAG-09 is
verification_pending until owner-local full acceptance and documentation closure.

Documentation synchronization covers registry, plan, release notes, architecture,
execution/data/database/Kafka flows, deployment, ownership, index, Platform and
worker guides plus WRK/writer debt/field inventory. ADR lease/outbox/READY
policies are retained; AGENTS/CLAUDE/editor rules require no tool/permission change.
BFL backfill and OPS ETA/UI are not activated. Static audit checks IDs,
statuses/dependencies, source paths and links, graph/request/attempt distinctions,
writer boundaries and deployment warnings; executable/graph audit remains unavailable.

### Review flow — old and new

```mermaid
flowchart TD
    due["OLD: Scheduler due and definition claim"] --> flag{"NEW DAG-09: Graph route enabled?"}
    flag -->|No| legacy["OLD: Existing definition-scoped route"]
    flag -->|Yes| graphPlan["NEW DAG-09.a: JobType graph and preset projection"]
    graphPlan --> expand["EXISTING DAG-08: Atomic scope, day and parameters"]
    expand --> acquire{"NEW DAG-09.b: Matching in-flight attempt and dependencies?"}
    acquire -->|Yes| attach["NEW: Attach request to existing attempt"]
    acquire -->|No| createRun["NEW: Independent one-work JobRun and outbox"]
    attach --> barrier["NEW: Exact upstream attempts must succeed"]
    createRun --> barrier
    barrier --> guard["OLD: Dataset READY, version guard and fenced claim"]
    legacy --> guard
    guard --> kafka["OLD: Kafka JSON and worker"]
    kafka --> status["OLD: Output and execution status"]
    status --> aggregate["NEW: Complete shared attempts and requester status"]
    consolidate["NEW DAG-09.c: Consolidate scheduled presets; preserve history"] --> due
```

## DAG-09.a acceptance hardening — 2026-10-30

`planGraphExpansion` starts a separate read-only repeatable-read transaction, so a
writable/read-committed caller cannot weaken the planning snapshot. The caller's
transaction is suspended and restored; planning does not see its uncommitted
configuration changes. Call the Spring service proxy, not a self-invoked method.
No scheduler, preparation or dispatch route is switched to this internal API.

Sector-feature projection now carries the dependent's `sectorLevel` along with
`timeframe`. A level-1 analysis must not depend on level-2 feature work from the
upstream preset. Tests keep levels 1/2 as distinct atomic identities and verify
that projection does not mutate that preset's configuration.

Additional regressions cover exchange-to-symbol and strategy selection, global
sector ancestors, timeframe/classification-level projection, immutable definition
provenance, duplicate/oversized/wrong-type expansions, malformed symbol keys,
date mismatches and the distinct-expansion bound. Real PostgreSQL/Spring cases exercise preview parity,
weekday ranges/current catalog dates, unchanged cadence/leases/no durable intent,
failure without partial work, concurrent committed catalog changes, and isolation
from an existing writable caller transaction.

Local planning gate: **PASS `P14-I9a-8219aff`, required=1/pass=1** through
`nx run platform:coverage --skip-nx-cache`, read with
`python tools/check_result.py conclusion --increment P14-I9a-8219aff`.
The final run executed 486 tests with zero failures/errors and two opt-in skips;
`GraphWorkExpansionTest` passed 12/12 and `JobRunPreparationPostgresTest` 36/36.
All 295 tracked Java production/test files matched the hashes captured before that
run. HEAD was `69f1154`; the gate suffix retains this task's starting `8219aff`.
Copied JUnit/JaCoCo reports, source binding and detailed impact/test matrix are in
`.agent/check-results/P14-I9a-8219aff/`. The initial attempt's repository-spy setup
failure was repaired and rerun; no failing check was waived. Existing closed-test-
container/Hikari shutdown warnings persist, with final Gradle/Nx exit code zero.

| Criterion / source                                                                                                 | Executed evidence                                                                                                                  | Line / branch                    |
| ------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| Graph composition, scope/strategy/date/projection, provenance, invalid membership and bounds: `GraphWorkExpansion` | 12 composer cases, including classification levels 1/2 and distinct-expansion budget                                               | 92.7% / 84.2%                    |
| Immutable work/plan: `GraphWorkExpansion.Work` / `.Plan`                                                           | Composer identity rejection and immutable collection/provenance cases                                                              | 100% / 100% where branches exist |
| Existing static edges/presets: `StaticTopologyDeclaration` / `StaticDefinitionDependencies`                        | Composer strategies plus existing topology/path suites                                                                             | 100% / 100%                      |
| Shared DAG-08 producer boundary: `JobProducer`                                                                     | `ExpansionRoutesTest`, real producer/date/sector parity and existing producer/preparation suites                                   | 94.3% / 83.1%                    |
| Detached preview/context: `JobRunWorkContext`                                                                      | Preview no-write route, PostgreSQL parity and existing preparation suites                                                          | 87.3% / 94.4%                    |
| Date/default/atomic identity: `WorkExpansion`                                                                      | Composer, route, work-expansion and PostgreSQL suites                                                                              | 96.9% / 87.2%                    |
| Snapshot/isolation/no durable side effects: `JobRunPreparationService`                                             | Four `graphPlanning*` PostgreSQL cases; concurrent catalog commit, writable caller, leases/failure and real producer/sector parity | 99.4% / 91.9%                    |

`planGraphExpansion` and its producer/membership callbacks have 100% line coverage;
they contain no instrumented branch counter. These results supersede the earlier
DAG-09.a 67% branch and unexecuted-transaction limitations below. Source and local
planning acceptance are verified; checkpoint completion still depends on the
unclosed DAG-08 prerequisite. DAG-08 stays `verification_pending`, DAG-09 `in_progress`.
No build/lint/format, cross-service integration rerun, CI, deployment, activation
or owner attestation is claimed by this continuation.

Blast radius: Platform planning transaction/projection/tests only. The real
producer preview and membership query execute within one database snapshot;
persisted JobRun, execution/outbox, definitions, schema, flags and production scheduling are unchanged.
Analyzer, Ingestor, Query Service, Console and shared libraries/contracts have no
source or transport changes in this continuation. No worker/storage/provider or
deployment behavior changes, and no integration result is carried forward as proof
of the changed planning transaction. Writer, durable dedup/completion and definition
retirement remain DAG-09.b/c or WRK scope. DAG-08/DAG-09 status is unchanged.

Documentation scope: this plan, ReleaseNotes, registry continuation note and Platform
guide own the new evidence/transaction semantics. Existing architecture, ADR, flows,
Kafka/lake/database, deployment, ownership/index and agent guidance remain accurate:
there is no new runtime route, wire/schema/storage/configuration or workflow policy.

Static documentation consistency audit: CONSISTENT for the touched plan, release
notes, registry, roadmap index and Platform guide. IDs, statuses/dependencies,
required plan sections, owned links/anchors, contract boundaries and evidence
wording agree; historical results remain historical. Graph change detection against
`69f1154` covers nine files/18 symbols with four heuristic test gaps; the executed
source/test matrix above covers those planner/projection symbols. Graph hints are
not test evidence. No additional concrete defect was found in the scoped self-review.

## Preparation, diagnostics and EOD binding repairs — 2026-10-30

The eight failing Platform cases and two integration findings recorded below are
resolved by the local `P14-I8-I9a-repair-ac1f800` gate, **PASS 6/6**. This repair does not finalize DAG-08
or DAG-09.a, enable preparation, add a writer or alter applied V1–V16 migrations.

- Preparation resolves each step exactly once into accepted descriptors, checks
  the aggregate run budget, then allocates persistent child UUIDs and enqueues
  those descriptors. Materialization does not reread catalog membership or expand
  again. Snapshot/membership lookups are indexed in memory and dirty checking is
  bounded to one closed step. The existing transaction timeout is unchanged.
- Offset, migration-count, canonical-order, manual-request, immutable-guard and
  producer-fixture assertions now exercise the DAG-08 contract. They still assert
  rollback/no partial intent, preserved history/cadence, exact membership and
  rejected identity mutation. The old root-message metadata test now follows its
  actual atomic child.
- A successful metadata parent projects `PARTIAL_SUCCESS`, skipped-object count
  and warning from its children without changing SUCCESS into a blocking status.
- Outbox publication carries the execution's first `approvedInputs` in command
  metadata. Retry/replay preserve that binding; status handling keeps its structured
  form and rejects worker attempts to replace it. The persisted intent payload is
  unchanged; replay uses `boundPayload` to reconstruct the published context.
- Atomic indicator handling requires the matching EOD approval and checks current
  READY metadata plus the fingerprint of the exact bytes decoded before output.
  This closes the exercised approved-version and stale-metadata/read race on this
  path. It does not provide all-consumer binding or writer/concurrency exclusion.

Current local execution: Platform coverage PASS (476 tests, zero failures, two
opt-in integration skips); the whole-run budget regression completes in 2.33 s.
Shared Python coverage PASS (200 tests, four opt-in Kafka skips), Ingestor PASS
(73) and Analyzer PASS (153). Cross-service container integration and the separate
shared-ancestor version/replay probe both PASS. The adverse overlap invalidates
both existing approvals: both attempts and replay return ERROR before output;
all three consistency assertions are true. This is fail-closed execution, not a
claim that overlapping jobs transparently succeed or that writer exclusion exists.
No failing check is waived. Compact conclusion is read through
`tools/check_result.py conclusion --increment P14-I8-I9a-repair-ac1f800`.

Attributable Java line/branch coverage from the saved full-suite report:
`JobProducer` 94.3%/83.1%, `JobRunWorkContext` 87.3%/94.4%,
`JobRunPreparationService` 96.0%/91.9%, `SchedulerOutboxService` 99.1%/90.0%,
`JobService` 95.2%/87.5% and `WorkExpansion` 94.7%/83.9%. The separate DAG-09.a
`GraphWorkExpansion` has 86.2%/67.0%; its branch/transaction/complete acceptance
gate remains open. DAG-08 remains `verification_pending`, DAG-09 `in_progress`.

Evidence directory suffix records the starting base `ac1f800`. HEAD was externally
amended to `8219aff` while work continued; the final production/test files are in
that commit, with source hashes and copied reports saved in the ignored repair
evidence directory. No new commit or push is performed by this repair turn.

Blast radius: Platform preparation/outbox/status and Analyzer indicator input
handling change; py-common adds binding validation and byte-verified reads. Ingestor
and Query Service have no production edits, but their real workers/readers are in
the container story. Console has no API/UI change. JSON command metadata gains
logical approval context; Proto/generated code, storage paths/owners, database
schema and flags are unchanged. Kafka/lake/indicator/job flow, service guides,
rollout notes, this plan and release notes own the repair documentation. Writer
WRK/WRK and shared ownership DAG-09.b remain deferred. No build/lint/format,
CI, live provider or retained-environment deployment result is claimed.

Documentation reconciliation: the registry retains DAG-08 `verification_pending` and
DAG-09 `in_progress`; mandatory plan sections and the repair links remain present.
Architecture/ownership/index/database references retain their existing boundaries
and point to the bounded repair. ADRs need no change because durable outbox,
ownership and READY-last decisions are preserved. AGENTS, CLAUDE, editor rules and
shared skills need no change because command permissions and agent workflow are
unchanged. Static consistency review found no conflicting current completion or
activation claim. Graph change detection against `ac1f800` inspected 48 files and
89 symbols; its 38 heuristic test gaps are navigation hints, not executed coverage.
The saved impact/test matrix and reports establish the repair evidence; the open
DAG-09.a branch/transaction acceptance gaps above remain unresolved.

## DAG-09.a read-only graph expansion development — 2026-10-29

**DAG-09: in_progress; DAG-09.a: source present, verification pending.** DAG-08 remains
`verification_pending`. Owner explicitly directed DAG-09.a development after the DAG-08
test amendment; this supersedes the previous start-after-completed-DAG-08 restriction
for source development only. Completion and activation gates remain unchanged.

`JobRunPreparationService.planGraphExpansion` is an internal read-only planning
API under a repeatable-read transaction. It uses active `job_definitions`, the
source-controlled static edge rules and each real producer's `previewAtomicWork`.
Preview calls the same DAG-08 expansion boundary through a detached work context; it
does not create history, claim work, insert outbox intent or publish Kafka.
Existing scheduled/manual preparation, frozen V1 paths and fingerprints retain
their current execution path. This API is not a public manual endpoint.

`GraphWorkExpansion` returns accepted time, atomic target IDs, immutable work
descriptors, deterministic dependency instances and definition provenance. Matching
atomic IDs are coalesced only within one plan; there is no cross-request database
deduplication or execution reuse. DAG-09.b must bind a closed plan to durable attempts,
dependencies and ownership without silently re-expanding it. Replay/publication
still use stored execution/outbox membership, not this planning API.

Scope mapping supports SYMBOL-to-SYMBOL, SYMBOL-to-EXCHANGE and the reverse,
SECTOR-to-SYMBOL through current active membership, and existing GLOBAL units.
Signal edges use effective strategy, including intraday ancestors for
`CONFIRMED_TREND_EQUALS`; cron is not the strategy selector. Evaluation selects
matching signal strategies. Upstream date/parameter projection preserves the
business day and selected timeframe/indicator input, keeps source/strategy defaults
owned by each upstream preset and drops target-only parameters. Catalog ancestors
use the accepted current Vietnam snapshot, explicitly distinguished on the edge;
this is current-membership planning, not historical catalog reconstruction.

Unsupported/missing scope mappings, malformed identities, unknown strategies and
missing required ancestors fail rather than returning partial plans. Bounds are
20,000 selected works, 100,000 edges, 1,024 expansions/catalog definitions, 200,000
candidate rows/visits and depth 32. Candidate expansions are cached by definition
and canonical request. Cached membership is indexed by work key/exchange; sector
membership selections are cached by scope, business date and classification level.
This avoids rescanning the whole symbol universe for every dependent symbol.
Generated rows, real membership scans and selected visits remain bounded; all
scope/date/strategy checks and definition bindings remain authoritative.
Reversed catalog order and transient execution UUIDs do not
change the logical graph result.

| Area                       | Impact / no-impact reason                                                                                  | Regression evidence                                                                            |
| -------------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Platform                   | New graph composer, shared static edge rules, detached producer preview/context and read-only planning API | `GraphWorkExpansionTest`, `ExpansionRoutesTest`, existing topology/preparation suites          |
| Analyzer, Ingestor         | No production changes in DAG-09.a; existing DAG-08 atomic consumers remain authoritative                   | DAG-08 worker evidence above; no new worker behavior claimed                                   |
| Query Service, Console     | No endpoint, read schema, dataset or UI change                                                             | No new application integration claim                                                           |
| Shared contracts/libraries | Existing DAG-08 envelope/hash reused; no Proto/generated/config catalog added                              | Existing Java/Python fixture evidence retained                                                 |
| Persistence                | Read-only catalog/membership snapshot; no new tables, migrations, FKs or attempt ownership                 | Preview test asserts no service/Kafka writes; transaction integration evidence remains pending |
| Configuration/operations   | Same definitions/presets and flags; no scheduler activation, cron consolidation or rollout change          | Existing activation/version gates retained                                                     |

Verification used only the approved `platform:coverage` target. The initial run
found two test compilation issues, corrected before rerun. The rerun compiled
production/tests and executed 471 tests: eight existing failures and two skips.
All six `GraphWorkExpansionTest` cases and all three `ExpansionRoutesTest` cases
passed (including the new actual-producer no-write preview case). The local gate
`P14-I9a-development-ac1f800` concludes FAIL; individual passing cases do not
promote it to PASS. Fresh attributable JaCoCo thresholds, transaction-level API
integration, complete strategy/scope/date/route acceptance and the existing DAG-08
failures remain unresolved. No formatter/lint/build/CI/deployment or integration
rerun result is claimed. DAG-09.a is not finalized.

Documentation reconciliation: update registry/current-status notes, this plan,
release notes, Platform guide and job flow. Architecture/Kafka/lake/database,
deployment, development ownership, service/index and WRK/TD-009 notes retain
their existing contracts, with status wording synchronized. ADR, AGENTS.md,
CLAUDE.md and editor rules need no behavioral rule changes: no public/wire/storage,
writer or deployment authority is added. Graph impact remains bounded navigation;
direct Java/producer/Python/storage reconciliation supplies the no-impact reasons.

## Additional DAG-08 unit coverage and owner-directed DAG-09.a continuation — 2026-10-29

Owner requested additional unit tests, amendment of the current DAG-08 commit and a
force push, then DAG-09.a source development. This explicitly permits DAG-09.a development
while DAG-08 remains `verification_pending`; it does not waive either increment's
completion, migration, integration, coverage or activation gates. DAG-09.b/c and writer
activation remain outside this continuation.

New regressions exercise non-finite numbers, malformed atomic envelopes, snapshot
day validation, status attribution, legacy bypass, invalid stored dates and
no-write failures. Stock tests cover missing/empty/existing history, provider date
bounds, empty/malformed fetches and failed writes. Java tests cover malformed
scope/parameters, detached preset overrides and deeply immutable snapshots.
The shared Python suite passed 190 tests (four opt-in Kafka cases skipped), and
Ingestor passed 73. Attributable line/branch coverage: atomic contract 94.3%/90.4%,
atomic storage helpers 100%/100%, stock handler 100%/100%.

Full DAG-08 prerequisite checks on `209ee9e` failed: Platform had 461 tests, eight
failures and two skips; cross-service integration could not read metadata
`PARTIAL_SUCCESS` diagnostics from the parent after child expansion. The separate
shared-ancestor probe reached its intended approved-EOD-version assertion and
failed for both successful workers and replay. These findings remain open; added
unit coverage is not a passing full DAG-08 gate. The Platform coverage rerun executed
464 tests with the same eight failures and two skips; all eight `WorkExpansionTest`
cases passed. `P14-I8-add-unit-209ee9e` concludes FAIL (two checks passed, Platform
coverage failed). Owner-requested amendment is a test-source delivery, not increment
finalization or a passing gate. No formatter/lint/build target is
authorized for this continuation; no such execution is claimed.

Documentation scope: plan and release notes record this bounded test addition and
owner sequencing decision. Registry status is unchanged at this stage. No source,
Kafka schema, paths, database migrations, configuration, deployment or repository
guidance changes are introduced by the test amendment; existing canonical owners
and rollout gates remain applicable.

## DAG-08 source delivery and local verification handoff — 2026-10-29

Review repair follow-up (2026-10-29): the original no-verification delivery below
is historical. Stock bootstrap now retains provider history through the requested
day on missing/empty output, without integration-only history seeding. Python
numeric canonicalization no longer uses context-rounding `Decimal.normalize()`;
Java/Python share exact decimal vectors in
`libs/contracts/fixtures/atomic-work-numbers-v1.json`. Java inline qualified class
references were replaced with imports in the DAG-08 source/test selection.

Local repair gate `P14-I8-review-fixes-20261029` concludes **PASS 3/3** via
`tools/check_result.py conclusion`: `ingestor:test --skip-nx-cache` (59 tests),
`py-common:test --skip-nx-cache --args="tests/messaging/test_atomic_work.py"`
(9 tests), and `platform:test --skip-nx-cache --args="--tests
com.omni.platform.modules.scheduler.expansion.WorkExpansionTest"` (5 tests).
Java formatting and scoped Python lint-fix/format passed for the DAG-08 file set.
The stock regression exercises existing/missing/empty output, missing-day no-write,
future-row exclusion, correction and status attribution. Numeric regression maps
both canonical implementations to shared long-integer/decimal/exponent/zero vectors;
Python runs them at precision 6, 28 and 50. This proves canonicalization of supplied
numeric values, not lossless arbitrary-precision fractional JSON decoding.

This bounded repair gate does not replace the full DAG-08 gate or establish numeric
coverage thresholds. Integration containers, migrations and live providers were
not run. DAG-08 remains `verification_pending`, DAG-09 pending. No flags were enabled.
Production impact: Ingestor bootstrap and shared Python numeric canonicalization;
Platform canonicalization is unchanged (new regression/import/style only).
Analyzer imports the shared validator; its source edits here are formatting only.
Query Service and Console have no production changes; shared contracts add only a
fixture. Persistence schema, paths, configuration and rollout gates are unchanged.

Documentation repair scope: updated this plan, Ingestor guide, stock flow and root
release notes. Registry/roadmap statuses need no update; architecture, ADR, Kafka
wire schema, data-lake ownership/paths, database, deployment, development ownership,
indexes and repository guidance retain their existing contracts. Graph tools are
unavailable; no graph change-detection result is claimed. Static consistency review
is limited to the repair scope and does not finalize DAG-08.

**Status: verification_pending.** Owner requested implementation, commit and push
without running verification; no build, test, lint, format, migration, runtime or
coverage execution is claimed. DAG-07 evidence is unchanged; DAG-09 remains pending and
blocked on the complete DAG-08 gate. Preparation flags remain disabled. This section
supersedes earlier pending/design-only DAG-08 statements, not historical evidence.

### Implemented contract and boundaries

`JobProducer` now uses `WorkExpansion` for legacy scheduled, internal manual and
JobRun preparation. Definitions remain configuration/presets and execution FKs.
Requests accept `scope: {type,key}`, inclusive `dateFrom`/`dateTo`, and `parameters`.
Missing dates resolve once to the accepted Vietnam calendar day; market jobs
produce no weekend work. Current SYNC_SYMBOLS/SYNC_METADATA snapshots may run on
weekends, including the shared worker validation correction recorded on
[2026-11-07](../../references/009-indicators-backfill.md#current-symbols-snapshots-on-weekends---2026-11-07).
Selection is current active membership at acceptance, not a historical
listing universe. Exchange scopes resolve to symbol work for symbol job types.
Explicit unknown/empty symbol scopes fail closed; limits are 366 calendar days and
5,000 atomic works per parent, with transactional failure rather than truncation.
No paging, public manual API, cross-run reuse or graph mapping is added in DAG-08.

Every persisted command adds flattened `jobType`, ISO `businessDate`, effective
`parameters` and `atomicWorkId`. The ID is `work:` plus SHA-256 of UTF-8 canonical
JSON `[jobType,workType,workKey,businessDate,parameters]`: sorted object keys,
ordered arrays, normalized finite decimal numbers, no whitespace. Known set-like
parameter arrays are sorted/deduplicated before hashing. Definition/execution UUIDs,
cron, offsets and timestamps are excluded. The shared Java/Python fixture lives in
`libs/contracts/fixtures/atomic-work-v1.json`; no protobuf/generated file changes.
`KafkaPublisher` flattens the additive envelope through the existing publishing
port; ordinary messages retain their existing serializer path.

Atomic units: SYMBOL for stock/indicators/signals/intraday/symbol features;
EXCHANGE for symbol catalog and signal evaluation; SECTOR for sector features;
GLOBAL for metadata, rotation backtest and transition analysis/outcomes. A GLOBAL
operation is the existing processor's smallest supported transaction, not individual
rows/outputs. SYNC_SYMBOLS and SYNC_METADATA support current snapshots only and
reject historical requests, including commands delayed across a Vietnam day.

Parents retain `acceptedExpansion` and closed `expandedWorkIds`; children retain
`workExpansion` (including accepted configuration), `workIdentity` and
`workBusinessDate`. V16 adds immutable snapshot guards and updates the prepared-work
unique index. Existing step `businessDate` stays the V13 anchor; atomic child dates
are separate. V1–V15 and historical rows are not rewritten or re-expanded.
Outbox readiness uses the accepted configuration; publication/retry/fallback/replay
uses stored payload membership and performs no second expansion.

Python accepts legacy commands only when all four new fields are absent; partial
or inconsistent envelopes fail. Atomic workers restrict inputs through the work
day, keep lookback, require a requested EOD day where applicable and replace only
that day's output while preserving other dates. Stock uses the provider's recent-N
API and fails before write if the requested date is unavailable. Missing/empty
stock output bootstraps up to 10,000 provider rows through the requested day;
initialized output replaces only that day's prices. Signals preserve later history/current
projection when older work runs. Metadata remains the sole discovery writer.

These are mutable-object read/merge/write operations: concurrent writes can still
lose updates. Atomic identity does not bind approved data versions, fingerprint
Parquet bytes or solve the known metadata/bytes race. The expired-token WAITING/
BLOCKED persistence finding is also unchanged. Keep activation gates in force.

Future writer can reuse the envelope, canonicalization, validation and execution
attribution and accept computed result plus this identity. It still needs operation,
logical output/row identity and deterministic intentId. Work ID, writer writeKey and
intentId are separate; actual durable-intent publication, buffers, offset boundaries,
concurrency and version binding remain WRK/WRK work. JobType alone is not a
safe buffer/exclusion key.

### Cross-service impact and source-to-test handoff

| Area / source                                                                               | Impact and acceptance evidence to run locally                                                                                                                                                                                                 |
| ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform `WorkExpansion`, `JobProducer`, five symbol/intraday adapters                      | Shared route/date/scope/default/bounds/canonical identity; `WorkExpansionTest`, `ExpansionRoutesTest`; broaden to every concrete producer and failure/rollback path.                                                                          |
| Preparation/context, `JobService`, outbox candidate snapshots                               | Closed membership, per-day children, JSON status preservation, readiness against accepted config; run existing JobRun/outbox suites plus source regressions.                                                                                  |
| V16 and shared Kafka serialization                                                          | Forward migration from V15, legacy history, immutable descriptors, two days in one anchored step, flattened payload; `AtomicWorkExpansionPostgresTest`, updated migration assertions and `WorkExpansionTest`. No retained migration executed. |
| py-common envelope/storage                                                                  | Shared fixture parity, legacy/partial/tampered contracts, lookback cutoff, missing-day no-write and history preservation; `tests/messaging/test_atomic_work.py`.                                                                              |
| Ingestor stock/catalog/status                                                               | Exact-day writes and unavailable-day errors; `test_atomic_stock_work.py`; catalog current-day/delayed rejection needs executed coverage.                                                                                                      |
| Analyzer indicators/signals/evaluation/sector wave/transition/metadata and status producers | Cutoffs, historical writes and attribution; `test_atomic_work_handler.py` plus existing handler suites. Signals/sector/current-snapshot failure and retry branches still require local attributable evidence.                                 |
| Query Service                                                                               | No production change: paths, discovery and read schema remain. Integration fixture expects one indicator day; cold stock ingestion supplies lookback without test-only history seeding. Run `platform:test-integration`.                      |
| Console                                                                                     | No API or UI fields changed; existing execution/status contract retained. Check diagnostics accept structured metadata; no new UI feature.                                                                                                    |
| Contracts/configuration/operations                                                          | Additive JSON fixture only; no generated files, seed/cron edits, new flag or writer service. Coordinated rollout below is required even with preparation disabled.                                                                            |

Shared-ancestor integration now changes the same day's price instead of appending
an unrelated future day; the exact approved-version safety assertion is retained.
It is an unresolved-blocker probe, not an expected passing DAG-08 claim. Integration
fixtures use the current Vietnam weekday; run these current-snapshot stories on a
weekday. Historical 180/181-row evidence remains historical and is not rerun here.

Graph discovery/impact/change-detection tools are unavailable in this session;
manual Java/Python/Kafka/storage/status/migration inspection supplied this impact
inventory. No graph PASS is asserted. Test source presence is not coverage evidence;
all rows above remain NOT RUN. Require an attributable source/branch matrix and at
least 80% line/branch coverage for impacted critical components before closure;
aggregate suite totals alone do not close DAG-08.

### Deployment, rollback and owner handoff

Stop/drain incompatible old consumers and old Platform writers before accepting
expanded commands. Deploy matching py-common/Ingestor/Analyzer and Platform with
V16; never allow old workers to silently ignore the new day/identity fields.
The legacy scheduler also emits the new envelope, so the preparation flag does
not isolate this change. V16 is a forward startup migration; apply the normal
retained-data review/backup procedure. No environment was migrated in this task.
Rollback must retain snapshot-aware status handling until expanded work drains;
old metadata stringification can violate immutable guards. Do not drop V16 or
rewrite stored membership as a rollback shortcut.

Owner-local recommended targets, **NOT RUN**: `nx run platform:test`,
`nx run platform:coverage`, `nx run py-common:test`, `nx run py-common:coverage`,
`nx run ingestor:test`, `nx run ingestor:coverage`, `nx run analyzer:test`,
`nx run analyzer:coverage`, `nx run platform:test-integration` and the separate
known-blocker probe `nx run platform:test-overlap`. Run project build/lint/format
targets as part of the full accepted local gate. Record each required check using
`tools/check_result.py init` and `run` (or `import-log`), then `summarize` and confirm
when the compact conclusion is ready. Agent reads only
`python tools/check_result.py conclusion --increment P14-I8`; no PASS or owner
attestation has been created here. Fill missing route/concurrency/failure evidence
and reconcile the impact matrix before marking DAG-08 completed or starting DAG-09.

Documentation reconciliation: registry, numbered plan, roadmap/index, release
notes, architecture, execution/data flows, Kafka/lake/database, deployment,
ownership, service guides, field inventory and writer plan/debt updated together.
ADR lease policy, AGENTS/CLAUDE/editor rules, seeds, BFL/OPS and Console/Query
production guides need no changes: no lease-policy/tooling/graph/API/dataset-path
change. Static document review only; executable checks and graph audit remain
unavailable/not run and increment closure is explicitly deferred.

## Current DAG-08/DAG-09 handoff — 2026-10-29

Historical October 29 scheduling was DAG-07 completed -> DAG-08 verification_pending -> DAG-09 verification_pending in the
[increment registry](../registry.md#increment-registry).
DAG-08 first unifies request-to-atomic-work expansion and dated consumer semantics.
DAG-09 then delivers graph composition (a), shared ancestor work (b), and definition
consolidation including history/offset/migration/diagnostics/rollback (c).
Definitions remain the single configuration/preset source; neither full cron
removal nor definition-free runtime nor a second configuration catalog is scope.

The [isolated DAG-07 local completion](#dag-07-isolated-local-completion--2026-10-28)
records the latest source-bound gate; the old cloud download failure is historical.
This audit reads that recorded evidence, not a fresh test/coverage execution or
owner attestation. Pending does not mean DAG-07 is incomplete; DAG-08 still needs normal
readiness/contract-task handoff review before autonomous selection.

Writer consumes computed result plus unchanged work identity/execution context in
a future validated intent. Work key, logical output writeKey and operation
intentId remain distinct, as specified in the
[handoff](#dag-09-checkpoints-and-writer-result-handoff--2026-10-28) and
[WRK](../WRK-worker-throughput/design.md#dag-expansion-reuse-boundary--2026-10-28).
The writer does not expand requests or resolve static graph. WRK, concurrency,
public manual APIs, version binding and default preparation activation remain
outside this documentation change. The core normalized day/work identity is
prepared by DAG-08/DAG-09; actual durable-intent publication and both writer offset
boundaries are later writer implementation, not a prerequisite to finish DAG-08.

### Documentation reconciliation boundary

Scope: registry/order, DAG/WRK, roadmap/index, field inventory, writer debt,
architecture/flow/data/development ownership and service guides. Current planned
notes are distinct from historical source/test records. DAG-07 counts/gate evidence
and historical failed attempts are preserved rather than rewritten as new PASS.
No production source, schema, generated contract, configuration or flag changes.
Platform/Analyzer/Ingestor and shared contracts are planned DAG-08/DAG-09 impact; Query
Service/Console remain compatibility review unless output/read contracts change.
Future writer and shared output ownership remain deferred to their existing plan.

AGENTS.md, CLAUDE.md and .roo/rules were reviewed: no update needed because this
change adds no new tool, permission, source ownership or verification rule.
ADR-007 remains the current runtime boundary; planned changes link here rather
than silently changing an accepted lease policy. Deployment runbook keeps
retained-data/activation gates; backfill BFL and operator OPS remain
separately scoped. No extra service or dataset readiness authority is introduced.
Static review checks current IDs/status/dependencies, required DAG-08/DAG-09 sections,
writer contracts, relevant links and introduced claims. Graph tools are unavailable:
no graph impact/change-detection PASS, executable test/lint/build/format,
numeric coverage, CI, deployment or increment completion is claimed by this audit.

Historical delivery checkpoint before the November 24 DAG-10 closure.
DAG-01?DAG-05 and DAG-07?DAG-09 had recorded local evidence. DAG-06 was consolidated into DAG-05.
DAG-10 was still in progress at this checkpoint. See the [owning increment
table](increments.md) for current status and the dated closure above for
the approved PostgreSQL-only session scope. Preparation was disabled in
this checkpoint.

Owner decisions recorded: 2026-10-08; scope clarified on 2026-10-13.

October 27 [shared-ancestor integration](../../operations/004-job-run-admission-rollout.md#shared-ancestor-integration--2026-10-27)
reproduces an activation blocker on disposable PostgreSQL/Kafka/MinIO: two runs
approved against V1 report SUCCESS using V2 after a shared ancestor replaces EOD;
same-identity replay also uses V2. The dedicated `platform:test-overlap` gate fails
its safety assertion. Prior local story completion does not establish input snapshot
safety, and no increment status is changed. Owner confirms retained V15 applied;
that report does not resolve this worker/input-version mismatch.

Default-flow review (2026-10-25): **not ready to remove preparation/planning flags**.
The [rollout readiness review](../../operations/004-job-run-admission-rollout.md#default-flow-readiness-review--2026-10-25)
records 351 passing Python tests, reused source-bound Platform evidence, a real
disposable-broker reproduction of premature offset commit, the Analyzer/Platform
partial-status mismatch, entry-target decisions and the required whole-chain gate.
It prepares removal scope without enabling preparation or changing increment
statuses; local DAG completion is not operational activation.

Offset follow-up: the
[sequential manual-commit/startup fix](../../operations/004-job-run-admission-rollout.md#offset-safety-follow-up--2026-10-25)
is locally verified separately under `P14-offset-safety`. The original loss probe
is historical evidence of the repaired defect. The October 26
[partial-result policy](../../technical-debt/001-p3-i5-metadata-reconciliation.md#temporary-warning-policy--2026-10-26)
now uses owner-approved temporary SUCCESS-with-warning semantics for returned
partial results, retaining counters; exceptions remain ERROR/FAILED. Expected-object
classification remains open under that temporary tolerance. The initial
[October 26 disposable integration](../../operations/004-job-run-admission-rollout.md#disposable-cross-service-integration--2026-10-26)
verified worker/status persistence, READY/exact lineage, Query Service reads and
metadata-failure preservation for one bounded scope. It exposed the failed-worker
HTTP 200 defect and required explicit recovery at that time.
The subsequent [worker/entry follow-up](../../operations/004-job-run-admission-rollout.md#worker-recovery-and-terminal-entries--2026-10-26)
fixes symbol warning completion and truthful health with automatic session recovery.
Owner selected terminal definition entries, including standalone metadata; enabled
claims filter them before batch limits. The bounded indicator integration uses
explicit preparation, while full-catalog terminal selection is tested in PostgreSQL.
Cross-run shared-writer safety, retained rollout and remaining workload integration
still prevent activation. No WRK scope or DAG increment status is promoted.

## Historical execution-cohort revision — 2026-10-13 (superseded by 2026-10-15 canonical sequence)

This section supersedes the earlier backlog-only selection design, not the historical verification evidence below. The static DAG remains a map of job types; executions populate each node with independent business-group/run/business-date scopes. BANKS and REAL_ESTATE can progress independently inside the same logical node. No outbox processing-success status, execution dependency DAG, new manifest evaluator, or workflow engine is introduced.

Completion ordering is based on persisted execution parent–child evidence for the matching cohort. Dataset readiness and exact input versions remain exclusively evaluated by the existing DependencyRegistry/DependencyGuard before each candidate claim. Execution SUCCESS is not dataset READY. JobScheduler prepares due execution/outbox intent; SchedulerOutboxDispatcher is the existing guard/claim/publish boundary.

Current source is not yet compliant: DispatchScope groups by definition UUID; the outbox-only summary loses published-but-running work; the planner can descend past an upstream node with no dispatchable work even when its executions are unfinished. DAG-02 remains verification_pending with reimplementation required; DAG-03 remains pending. Earlier PASS/owner attestation is historical, not evidence for this revision. DAG-01 remains completed: reuse its verified static graph and validate the new runtime population mapping in DAG-02 rather than reopening historical topology verification.

## Goal

### Current architecture — 2026-10-15

Provide one validated static DAG that accepts a **target job definition** and resolves all required upstream jobs. Persist each requested workflow as a single **JobRun** with immutable planned dependency path. Prepare/enqueue dependency messages before downstream/target messages; the existing FIFO outbox/DependencyRegistry pipeline remains unchanged in DAG-03. DAG-04 enables **JobRun-aware** selection based on persisted step completion, not merely enqueue order, while preserving guard and fenced claims. DAG-05 measures throughput/query behavior; DAG-05 supplies the read-model handoff to OPS.

**The target/entry job is often a DAG sink, not a root node in graph theory.** “Reduce job definitions” means reduce separately cron-scheduled **entry targets**; ancestor definitions, producers and configurations remain. Existing jobs may remain independently triggerable where operationally required.

Current stories and statuses are defined solely by the [canonical DAG-01–DAG-07 story sequence](#canonical-revised-delivery-sequence--2026-10-15). Requirements elsewhere labeled historical must not override it. No runtime implementation, migration, benchmark or test execution is claimed by this documentation revision.

## Outcome

A reusable static definition-path handoff in DAG-02, followed by durable JobRun preparation
in DAG-03 and guarded runtime admission in DAG-04. DAG-02 and DAG-03 are completed on source-bound
local acceptance/test/coverage/build and documentation evidence below. DAG-04 admission is integrated and locally verified below; preparation remains disabled.
No new owner attestation or deployment is asserted.

## DAG-08/DAG-09 expansion-first scope revision — 2026-10-28

Owner revised the unimplemented DAG-08/DAG-09 draft: common expansion first, then static
graph composition and definition consolidation. This replaces the earlier draft
for cron isolation and definition-free runtime. Existing definitions/configJson
remain the sole preset/configuration source; no second definition catalog.
Full cron removal, definition-free runtime and historical definition-FK removal
are outside these increments. Both remain pending; no runtime/flag change.

### Shared expansion and writer contract for DAG-08/DAG-09

Request tuple: <JobType>:<scope>:<dateFrom>:<dateTo>:<parameters>.
Atomic work tuple: <JobType>:<workKey>:<businessDate>:<parameters>.
Use typed scope/workType and canonical encoding, not ambiguous concatenation.
Freeze exact Java/Python fields, map/default/null/value/collection normalization
and hash fixtures before coding. Existing definition defaults and supported
overrides resolve once, including source/strategy/timeframe and other effective
values. Snapshot them. Definition UUID, cron, actor and diagnostic IDs are
provenance, not atomic dedup keys. No new identityVersion/computationVersion field.

Default both date bounds once to today's Vietnam local date. Expand inclusive
weekdays excluding Saturday/Sunday; retry retains dates and snapshotted membership.
Holiday/lifecycle, historical symbols and provider no-data need explicit support
policy; weekdays are not a trading calendar. Only symbol-capable jobs derive
EXCHANGE input to SYMBOL work. SYNC_SYMBOLS remains EXCHANGE, sector features
SECTOR, universe/metadata jobs their supported atomic unit. Output businessDate
and input lookback differ; enforce historical cutoff and no future-data leakage.

All creation routes normalize -> expand -> persist closed membership -> enqueue
once. Planned/legacy/fallback/retry outbox dispatch only delivers stored work;
never fan out twice or re-expand on replay. Bound/page expansion and partial failure.
DAG-08 preserves existing graph and definition-selection behavior. DAG-09 maps static
dependency scope/parameters through the same DAG-08 expander, projects upstream-relevant
parameters and atomically shares matching work across overlapping requests.
Different target strategies must not duplicate identical stock-price ancestors.

Graph stores relations/mappings, not copied definition configuration. Select/merge
existing definitions by explicit source/strategy/scope/default parity; conflicting
or missing configuration fails, never an arbitrary first match. Keep execution
UUIDs, parent aggregation, fencing and V15 execution-FK/payload guards. Shared
work needs durable requester/dependency ownership and explicit retry/rerun/refresh/
cancel/failure policy, not a second parent_log_id.

### Writer reuse and separation

| Surface            | Reuse and source/plan state                                                                               | Limit                                                                                                                                        |
| ------------------ | --------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Atomic envelope    | Existing executionId/parentExecutionId/workType/workKey; DAG-08 defines businessDate/effective parameters | Carry through intents; request/definition/parent IDs do not determine output locks                                                           |
| Parameters         | DAG-08 normalization, validation, accepted snapshots and fixtures                                         | Never reinterpret delayed work using mutable config                                                                                          |
| Logical outputs    | Current DatasetRef, dataset registry, storage ports and path builders                                     | Derive output writeKey from logical dataset/partition; no physical path business routing                                                     |
| Dedup              | DAG-09 unique acquisition is planned                                                                      | Work identity is not writer intentId; one work can produce several operations/outputs                                                        |
| Kafka/status       | Source-present factory, JobStatusPublisher, supervision and manual commit loop                            | Current consume_job_records commits after acknowledged terminal status, not durable successor intent; needs a separate reviewed handoff loop |
| Safe-write         | Source-present Java SafeWriteIntent validation/mechanics                                                  | Reuse semantics/tests; not a Python writer implementation                                                                                    |
| writeMode/writeKey | Planned WRK-02/WRK-04 policy/resolver                                                                     | JobType selects policy, output selects buffer/exclusion, compatible operation selects batching                                               |
| intentId           | Planned execution + operation + logical row/output + schema/model identity                                | Freeze exact envelope/hash; stable on retry, distinct operations stay distinct                                                               |

Example: two HOSE-HPG signal days are different work but mutate the same strategy/
timeframe/HOSE history. EVALUATE_SIGNALS also touches that history despite another
JobType. Share output exclusion, not work identity; a batch may cross parents/dates
only where ordered operation semantics are compatible.

Preserve two offset boundaries: source commits after durable intent acknowledgement
(or authoritative error); writer commits after all outputs plus per-child terminal
status. RAM expansion/buffer admission is not durable handoff or SUCCESS. No WRK/
writer activation or concurrency increase. Version binding stays a separate
unresolved writer/storage slice; selected signal batching and ancestor dedup do
not solve EOD/indicator approved-version or metadata/bytes races. Preserve READY-last,
DependencyRegistry and exact-lineage requirements; no safety gate is waived.

### DAG-08 — Unified work expansion

#### Goal

Unify request-to-atomic-work expansion across existing creation/dispatch routes before graph or definition consolidation.

#### Outcome

Definition plus scope/date/parameter overrides yields closed, bounded smallest-supported work. Existing fan-out moves behind one boundary; existing graph/definition ownership stays.

#### Dataset Outputs

No new analytical dataset output. Existing schemas/paths/owners remain; dated
cutoff/lookback changes require existing dataset regression.

#### Metadata Outputs

No dataset metadata output. Accepted work/dependency snapshots are operational
evidence, not READY/discovery authority.

#### Algorithm Feature Outputs

No direct algorithm feature output.

#### Algorithms Unlocked

Consistent scoped/day work orchestration; no new strategy, public manual/backfill
API or universal historical provider/version-binding guarantee.

#### Contract Impact

| Surface                           | Decision                                                                                                                                                                                                                                                                       |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Kafka/service-to-service protobuf | HIGH: explicit day/effective-parameter semantics across Java producers, Ingestor/Analyzer, py-common. Retain current JSON unless a schema migration is explicitly chosen; inspect Proto3 foundation, never hand-edit generated output. Freeze fields/defaults/legacy handling. |
| Object-storage JSON manifest      | Unchanged; preserve READY-last/lineage and old READY on failure.                                                                                                                                                                                                               |
| Storage path/dataset ownership    | Unchanged; business day does not imply physical per-day files. Review shared-history writes as work count grows.                                                                                                                                                               |
| Java/Python APIs                  | HIGH: common expander, creation adapters and dated worker behavior; execution/status identity retained.                                                                                                                                                                        |
| Configuration/environment         | Existing definitions/configJson remain source of truth with accepted snapshots. No cron redesign, writer/concurrency increase or flag activation.                                                                                                                              |
| Persistence                       | Inventory current membership fields; forward additions only where missing. Retain definition FKs and applied migrations.                                                                                                                                                       |

#### Repository Guidance Updates

Synchronize architecture, flow, data/Kafka/database, deployment, ownership and service
guides, WRK/TD-009. Review AGENTS.md, CLAUDE.md and .roo/rules; general safety/
verification rules stay authoritative. Do not introduce a second definition catalog.

#### Verification

Plan platform:test/build/coverage and test-integration; analyzer:test/coverage,
ingestor:test/coverage and py-common:test/coverage as impacted. Contract lint/
breaking only for actual schema migration. Cover route parity, canonical defaults,
scope collision, weekends/midnight, bounds/partial failure, membership replay,
historical provider capability, cutoff/lookback/future leakage, status and offsets.
Require executed criterion/source/test mapping and >=80% line and branch coverage
per critical changed/directly impacted component. Inspect declared Nx targets and
obtain applicable authorization. Graph impact/change detection and cross-service
reconciliation are required; unavailable graph tools are not PASS.
No runtime checks/coverage are executed by this planning revision.

#### Acceptance Criteria

- [x] Route matrix covers JobScheduler/JobProducer.prepareDispatch,
      prepareManualDispatch, JobRunPreparationService.prepareScheduled/prepareManual
      and every concrete JobType producer; no public manual endpoint activation.
- [x] All creation routes use one boundary; planned/NULL-run/fallback/retry/replay
      outbox dispatch never performs a second fan-out.
- [x] Per-type atomic scope/default/override/date capability is explicit;
      unsupported units/provider history fail. Existing graph/definition selection stays.
- [x] Same effective input produces same work; closed membership/parameters/dates
      survive restart and mutable configuration changes.
- [x] Inclusive weekday expansion and Vietnam defaults are verified alongside
      actual consumer date cutoff/lookback, not just labels.
- [x] Zero/oversized/partial work, transactions, cancellation and output/status
      failures retain coherent membership, identity and commit ordering.
- [x] Producer/consumer fixtures, impact/coverage, required checks, docs and
      rollout/rollback evidence pass before completion.

#### Field/DTO Inventory and Bounded Delivery

| Surface       | Fields/change                                                                      | Task                                   |
| ------------- | ---------------------------------------------------------------------------------- | -------------------------------------- |
| Request       | definition provenance, JobType, scope, dateFrom/dateTo, effective parameters; HIGH | DAG-08.a capability/default/contract   |
| Expanded work | workType/workKey, businessDate, parameter snapshot; HIGH                           | DAG-08.b bounded closed membership     |
| Routes        | common expander plus producer/legacy/JobRun/internal manual adapters; HIGH         | DAG-08.c no-double-expansion migration |
| Consumer      | day cutoff/lookback and output compatibility; HIGH                                 | DAG-08.d dated worker adaptation       |
| Evidence      | executed regression/coverage, docs/rollback                                        | DAG-08.e verification gate             |

DAG-08 depends on completed DAG-07. All DAG-08.a-e criteria are locally verified in the November 1 closure report above; the old cloud bootstrap failure and missing DAG-08 manifest are superseded by the fresh complete gate. No default flag activation is included.

### DAG-09 — Graph-driven expansion and definition consolidation

#### Goal

Compose static dependencies with verified DAG-08 expansion, share ancestor work, then consolidate redundant definitions without losing configuration/history.

#### Outcome

Target work maps to ancestor work through static scope/parameter edges and DAG-08 expansion. Matching work shares database identity and durable dependency barriers; existing definitions remain the one config source.

#### Dataset Outputs

No new analytical dataset output. Existing schemas/paths/owners remain; dated
cutoff/lookback changes require existing dataset regression.

#### Metadata Outputs

No dataset metadata output. Accepted work/dependency snapshots are operational
evidence, not READY/discovery authority.

#### Algorithm Feature Outputs

No direct algorithm feature output.

#### Algorithms Unlocked

Consistent scoped/day work orchestration; no new strategy, public manual/backfill
API or universal historical provider/version-binding guarantee.

#### Contract Impact

| Surface                           | Decision                                                                                                                                                                                                |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Kafka/service-to-service protobuf | Reuse DAG-08 atomic contract; any additions require explicit producer/consumer tests. Work hash never replaces execution/fencing.                                                                       |
| Object-storage JSON manifest      | Unchanged; version binding remains separately unresolved.                                                                                                                                               |
| Storage path/dataset ownership    | Unchanged; work dedup is not all-writer output exclusion.                                                                                                                                               |
| Java/Python APIs                  | HIGH: resolver/mapping, shared preparation/completion, definition selection and diagnostics; consumers reuse DAG-08.                                                                                    |
| Configuration/environment         | HIGH: consolidate equivalent definitions with source/strategy/default/scope/schedule mapping. Full cron removal is not scope.                                                                           |
| Persistence                       | HIGH: unique work acquisition, requester/dependency membership and immutable attempt policy. Forward migrations preserve historical FKs, paths/fingerprints, offsets, executions/outbox and V15 guards. |

#### Repository Guidance Updates

Synchronize architecture, flow, data/Kafka/database, deployment, ownership and service
guides, WRK/TD-009. Review AGENTS.md, CLAUDE.md and .roo/rules; general safety/
verification rules stay authoritative. Do not introduce a second definition catalog.

#### Verification

Plan platform:test/build/coverage, test-integration and test-overlap, plus impacted
DAG-08 worker/shared targets. Cover strategy edges, upstream projection, symbol to wider
scope, overlapping ranges, concurrent dedup, shared-owner cancel/failure/retry,
old paths/fingerprints/history/offsets and definition consolidation rollback.
Keep known overlap safety FAIL as a separate version activation gate; never weaken
it. Regress expired-lease WAITING/BLOCKED and READY-row progress before activation.
Require executed criterion/source/test mapping and >=80% line and branch coverage
per critical changed/directly impacted component. Inspect declared Nx targets and
obtain applicable authorization. Graph impact/change detection and cross-service
reconciliation are required; unavailable graph tools are not PASS.
No runtime checks/coverage are executed by this planning revision.

#### Acceptance Criteria

- [x] Static graph plus existing definitions derives ancestors through explicit
      scope/parameter mapping and DAG-08 expansion without another config catalog.
- [x] Strategy-specific edges use effective strategy instead of cron identity;
      graph adaptation preserves all existing distinctions.
- [x] Projected upstream parameters share equivalent work despite target-only
      differences; real source/strategy/scope/day/parameter differences stay distinct.
- [x] Atomic DB acquisition/shared ownership handles concurrent overlapping scopes/
      ranges, joins, failures, retry/refresh and multiple-request cancellation.
- [x] Definition inventory maps old -> retained source/strategy/default/scope/
      schedule behavior; conflicts fail explicitly.
- [x] Consolidation follows graph/expansion parity: stop new scheduling on retired
      entries; preserve historical FKs, frozen paths/fingerprints and offset lookups
      through explicit mappings. Do not delete historical data.
- [x] Replay never re-expands or silently substitutes an ancestor attempt.
      Work reuse does not imply dataset freshness/READY.
- [x] Writer work/output/intent keys stay separate; no writer/concurrency/version
      guarantee is added. Existing safety blockers stay visible.
- [x] Complete impact/test/coverage, migration/compatibility, diagnostics,
      docs and rollback gates pass before completion.

All DAG-09.a-c criteria have local source-bound evidence in the November 1 closure report above, including the DAG-08 prerequisite, retained-state rehearsal, migration/rollback, diagnostics and component coverage. The earlier October 31 report is historical. Live retained-environment activation and all-writer/version exclusion are separate gates; this closure does not implement WRK.

#### Field/DTO Inventory and Bounded Delivery

| Surface     | Fields/change                                                    | Task                                 |
| ----------- | ---------------------------------------------------------------- | ------------------------------------ |
| Static edge | dependency type, scope/parameter mapping; HIGH                   | DAG-09.a graph-to-expander parity    |
| Shared work | atomic key, requester/upstream links, retry/refresh policy; HIGH | DAG-09.b unique acquire/barriers     |
| Definitions | old-to-retained config/source/strategy/scope/schedule map; HIGH  | DAG-09.c consolidate after parity    |
| History     | preserved FKs/path fingerprints/offset semantics; HIGH           | DAG-09.c migration/read/rollback     |
| Evidence    | diagnostics/source-test/coverage/docs                            | Each checkpoint; final DAG-09.c gate |

DAG-09 depends on completed DAG-08; DAG-09.a/b/c and the complete local acceptance gate are completed. Full cron removal, definition-free runtime,
writer, public manual/backfill platform and historical deletion are outside scope.

### DAG-09 checkpoints and writer result handoff — 2026-10-28

DAG-09 checkpoints are ordered DAG-09.a -> DAG-09.b -> DAG-09.c. Owner authorized all three source
steps while DAG-08 closure remains open; acceptance still requires its prerequisite.
These suffixes are internal checkpoints, not new scheduled increment IDs or a
reason to mark DAG-09 completed early. At the October 28 source-only handoff, registry DAG-09 was verification_pending; each checkpoint has its own source/test/coverage, compatibility and
documentation gate. Overall DAG-09 closes only after all three gates pass.

#### DAG-09.a — Graph-driven expansion

Compose static edge scope/parameter mappings with the DAG-08 expander. Preserve
strategy-specific ancestors and wider EXCHANGE/SECTOR/GLOBAL capabilities.
Output: deterministic target-to-ancestor atomic work and dependency instances.
Gate: mapping/parameter projection, date/lookback and route parity tests; no
definition reduction yet. No cross-request shared-work claim until DAG-09.b.

#### DAG-09.b — Shared ancestor work

Add atomic database dedup/acquisition, durable requester/dependency membership,
shared completion barriers, retry/refresh and cancellation ownership.
Output: overlapping requests reference the same matching work/execution safely.
Gate: concurrent acquisition, joins, failures, restart/replay, multiple-owner cancel
and immutable referenced attempts. Cancelling one requester cannot terminate work
another still needs. Preserve execution/status and future writer handoff identity.

#### DAG-09.c — Definition consolidation

Consolidate redundant definitions only after DAG-09.a/DAG-09.b parity. Keep the existing
definition/configuration source; do not build another catalog or remove definition
history. Output: reviewed old-to-retained definition/config/scope/schedule mapping,
compatible offset/history/frozen-path readers, diagnostics and rollback.
Gate: behavior parity, preserved V12/V13 history/fingerprints and V15 identity,
migration/offset/rollback tests plus complete DAG-09 acceptance/coverage/docs.

#### Future consumer-to-writer handoff

The intended future flow is atomic work -> consumer computes -> result plus
unchanged work identity -> writer -> durable output -> individual terminal status.
DAG-08/DAG-09 prepare reusable identities/contracts; writer service and two-boundary offset
handoff remain deferred WRK implementation, not runtime changes in DAG-09.b.

The future validated write intent carries:

- Original atomic work identity: JobType, typed workKey, businessDate and canonical
  effective parameters, plus executionId and applicable parentExecutionId.
- Computed result or a bounded durable logical candidate reference, operation and
  logical output/row identity. Large results need a reviewed durable reference
  contract; RAM pointers are invalid. Physical MinIO paths are not business routing.
- Deterministic intentId, schema/model identity and applicable lineage evidence.
  A writer must not infer missing approved versions or invent provenance.

Writer does not rerun static graph or expand requests. It validates the operation,
derives output writeKey and serializes/buffers compatible operations. Work dedup
before compute and operation dedup at write time are separate: the same work can
emit multiple operations/outputs. Duplicate replay preserves intentId and execution
attribution; changed content under one intentId needs an explicit reject/conflict
policy, not silent overwrite. A child reaches terminal success only after all its
required outputs are durable; failures retain attributable execution/work identity.

Source command commit after acknowledged durable intent is a future distinct
boundary. Existing terminal-status consume_job_records cannot be reused unchanged
to acknowledge the handoff. Writer offset commit follows output plus terminal
status, including replay after storage success/status failure. Expansion membership,
RAM queue admission and shared-work acquisition alone cannot acknowledge output.

Contract fixtures planned with DAG-08/DAG-09 must show unchanged identity through consumer
and writer, two dates/symbols sharing one output key, different JobTypes sharing
that key, multiple intents per execution, duplicate/conflicting replay, durable
reference validation, partial output failure and output/status/commit recovery.
DAG-08/DAG-09 cover their producer/identity parts; actual writer execution/offset behavior
is a later WRK gate, not a claimed test PASS here. Version binding stays unresolved.

### DAG-08/DAG-09 cross-service impact reconciliation

| Owner                 | DAG-08 impact                                                                            | DAG-09 impact                                                                                                           |
| --------------------- | ---------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Platform              | All producer/creation routes, expander, accepted snapshots and date/status compatibility | Graph/resolver, definition selection, projection, shared acquisition/barriers, catalog/notifications and offset mapping |
| Analyzer              | Atomic date contract, supported unit, strategy, cutoff/lookback, existing writes/status  | Reuse DAG-08 consumer behavior; regression for mapped inputs                                                            |
| Ingestor              | Historical provider capability, symbol/day work, exchange catalog/status                 | Source/fallback/offset parity through consolidation                                                                     |
| Query Service         | Read/lineage regression; production change only if output contract proves necessary      | Same dataset/API; no new READY authority                                                                                |
| Console               | Existing read compatibility; no manual trigger                                           | Shared request/work progress and old definition provenance where exposed                                                |
| Shared contracts/libs | Java/py-common validation, fixtures, Kafka/status/storage; inspect proto foundation      | Reuse DAG-08 envelope, no generated edits                                                                               |
| Persistence           | Existing membership inventory before additions; keep definition FKs                      | Unique acquisition/shared links; preserve V12/V13 history/V15 guard                                                     |
| Config                | Definitions/configJson authority and effective snapshots                                 | Reduce equivalents with explicit source/strategy/scope/schedule map                                                     |
| Storage               | Same paths/owners/READY; assess dated and shared-history writes                          | No universal output lock or version binding from dedup                                                                  |
| Tests/operations      | Per-route/type capability matrix, bounds/contracts/date regression/coverage/rollout      | Concurrency/migration/history/parity, diagnostics and rollback; retained actions separately gated                       |
| Future writer         | Reuse envelope/params/output/status; terminal-only loop is not handoff                   | Shared execution vs output/operation identity, WRK deferred                                                             |

Graph tools are unavailable. Static reconciliation is fallback, not graph PASS or
executed coverage. Resolve this limitation under policy before completion.

### DAG-07 re-verification boundary

Historical attempt from another environment, superseded by the isolated local
completion below. Its dependency-download failure is not the result of the new
source-bound nine-check gate (the original eight areas, with formatting recorded
separately for Java and docs).

Review baseline: feat/P14-WIP at cfa0a345545f5e80f57fe48ae5fcfd8982e7080e,
reconstructed from main 0c521ef plus all 82 compared files through GitHub reads.
Git transport cannot reach its configured proxy. No branch/ref, commit, push or
retained environment is changed. Original ignored DAG-07 required-check evidence
is absent here: `conclusion --increment P14-I7` returns INVALID
(`cannot_read_required.json`). The new P14-I7-reverify-20261028 focused Nx check
fails before test execution because Gradle 9.2.1 download returns connection
refused. Full build/coverage are not run after this prerequisite failure.
There is no new test PASS, attributable coverage, owner attestation or fresh
DAG-07 closure. Historical `completed` is not relabelled as freshly verified.
Restore the original eight-check manifest/evidence, rerun its complete gate on
the selected source, reconcile source/test/coverage and documentation, then
record a separate closure result. Do not replace that gate with the new manifest.

The known approved-version overlap failure, metadata/Parquet read race and expired
lease WAITING/BLOCKED persistence findings remain activation concerns. DAG-07 owns
legacy outbox alias normalization/retirement; its closure cannot certify these
other behaviors. No production parent-BLOCKED defect is claimed without evidence.

## DAG-07 isolated local completion — 2026-10-28

DAG-07 is locally completed after isolated verification against c20d9cb. This change contains V15,
strict canonical-work candidate validation, nonwaiting work locks and their
regressions only. The verified commit preserves separate DAG-05/DAG-06 identities and excludes DAG-08/DAG-09
planning and later worker/readiness changes. The later documentation consolidation
and plans retained below are outside that commit and its verification scope.

Fresh local source/test/build/coverage verification passed: 444 tests / 67 suites, zero failures/errors/skips; all 31 critical Java components meet >=80% line/applicable branch coverage. Ten migration cases, candidate/admission/preparation regressions and actual SQL/read-model/benchmark cases pass. The final gate is `P14-I7-reverify-20261028` (nine required checks, including owned-file format and static documentation audit). SQL coverage is behavioral, not a Java percentage. Exact source hashes and the executed criterion/source/test matrix are retained under `.agent/check-results/P14-I7-reverify-20261028/`.
No historical PASS or coverage is reused.
No retained migration, deployment, preparation activation or owner attestation
is claimed. Preparation remains false and existing cron selection is unchanged.

V15 validates every outbox identity and projected unique key in one PostgreSQL
transaction, normalizes only validated NULL-JobRun parent-FK/payload-child aliases,
then guards future execution ID/FK identity. Only execution_id changes; payload,
message/execution IDs, keys/topics, delivery/attempts, availability, leases/tokens/
owners, audit fields, metadata and execution/JobRun hierarchy are preserved.
Applied V1–V14 and all membership guards remain untouched. Invalid/ambiguous rows,
linked aliases and collisions abort before updates; lock failure rolls back safely.

SchedulerOutboxService no longer resolves a payload child through a stored parent
FK: missing/mismatching execution IDs and conflicting explicit definition IDs fail
closed. Current parent-input enqueue still persists the actual child FK; work
metadata fallback and parent history lookup remain supported. claimLegacy takes
the actual FK work row FOR UPDATE SKIP LOCKED before outbox/approved-input writes,
preserving child-before-parent status lock order and zero-attempt busy-work skips.
The obsolete findLegacyWorkExecutionId API and alias acceptance branch are removed.
DAG-05/DAG-06's versioned inventory remains useful before/after V15; tests that
intentionally create old poison/alias data target V14 without disabling guards.

| Changed source / acceptance path                                                                 | Attributable executed evidence                                                                                                                                                                                                                                                                                                                                                |
| ------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| V15 normalize only the FK and preserve intent/history in all delivery/lease states               | SchedulerOutboxIdentityMigrationPostgresTest.upgradePreservesEveryIntentHistoryAndDeliveryFieldAcrossStatesAndLeases compares every outbox field except FK and all execution rows across PENDING/PUBLISHED/BLOCKED, live/no lease and an already-current row; zero remaining aliases and unchanged counts are asserted.                                                       |
| Upgrade, fresh install and restart                                                               | restartMigrateAndValidateAreIdempotentAndFreshInstallHasStrictGuard exercises V14→V15, repeat migrate/validate with no repeated intent, and empty V1→V15 installation.                                                                                                                                                                                                        |
| Malformed/missing/invalid/jsonb poison payloads, missing child and conflicting parent/definition | malformedMissingInvalidAndJsonbPoisonIdentityRollBackAllNormalization and absentChildForeignParentDefinitionAndPayloadParentAreRejectedAtomically assert transactional FK/field/history preservation and no V15 schema-history row after failure. No quarantine/delete/guessing.                                                                                              |
| Projected collision and linked-run rejection                                                     | projectedUniqueCollisionStopsBeforeChangingAnyReference and linkedAliasIsRejectedWithoutChangingCanonicalRunOrExecutionMembership fail before normalization and preserve all references and run links.                                                                                                                                                                        |
| Closed JobRun membership and inherited guards                                                    | closedJobRunMembershipRemainsByteIdenticalAndItsGuardsStayEnabled preserves frozen runs/steps/closures and canonical intent through upgrade, then proves the existing immutability guard still rejects mutation.                                                                                                                                                              |
| Incompatible future writer and delivery state                                                    | postCutoverGuardRejectsOldWriterAliasesAndPoisonButAllowsFencedDeliveryUpdates rejects alias/poison/missing IDs and preserves attempts/FK through normal ack fields.                                                                                                                                                                                                          |
| Writer quiescence and retry                                                                      | activeWriterLockStopsMigrationAndAQuiescedRetrySucceeds proves the five-second lock timeout leaves data unchanged; the same forward migration succeeds after writer rollback. Locks do not replace operational drain.                                                                                                                                                         |
| Actual post-upgrade candidate/claim/metadata/retry/ack/status behavior                           | upgradedAliasUsesActualServicesForApprovalRetryAckAndChildStatusAggregation starts the actual Platform on a V14 schema with an alias, applies V15, claims through JobRunDispatchStore, writes approvedInputs only on the child, retries from attempt 7 to 9, fences renewal/ack and calls real JobService.applyStatus to complete child/parent. No real broker/provider call. |
| Strict candidate and safe skips in SchedulerOutboxService                                        | SchedulerOutboxCandidateTest covers normalized child metadata, parent/foreign/missing/invalid execution rejection, explicit definition mismatch, poison-safe batch order/bounds, lost claim and preserved metadata fallback. Removed alias-success expectations now assert rejection.                                                                                         |
| Nonwaiting actual-work locking in JobRunDispatchStore                                            | JobRunAdmissionPostgresTest.normalizedChildStatusCanFinishWhileApprovedInputAdmissionSkipsItsBusyWorkRow runs concurrent actual applyStatus/admission, proves bounded skip without attempts while the worker holds the child and proves later normal claim/approval; inherited JobRun guard/fence/retry/fallback tests remain executed.                                       |

Cross-service impact is reconciled against canonical architecture/data/flow/service
ownership and graph analysis. Platform candidate parsing/admission, approved-input
metadata, enqueue and status callers are reviewed; JobProducer/JobService already
write canonical child FKs and their contracts stay unchanged. Notification outbox
retains its separate table; Sector Transition producers inherit the canonical
JobProducer/JobService enqueue path and downstream state writers stay unchanged.
Analyzer/Ingestor keep Kafka
execution/status identity, providers and Parquet behavior. Query Service/Console
keep APIs/history/read handoff. Contracts/proto/generated code/py-common, Kafka
topics/fields, manifests, physical paths/dataset ownership, READY-last and exact
lineage do not change. Persistence gains V15/identity guard only; configuration,
preparation=false and all 32 crons remain. Operations gain the explicit
[cutover/recovery procedure](../../operations/004-job-run-admission-rollout.md#v15-legacy-outbox-identity-cutover-dag-07).
Graph bounds and untracked-test indexing are not cross-language or coverage proof.

Documentation review: architecture, ADR-007, execution flow, database,
deployment, development ownership, roadmap, service guide and diagnostic
instructions describe V15 and strict identity. Kafka/data-lake contracts,
Analyzer/Ingestor/Query Service/Console guides, shared contracts/libraries,
WRK/OPS, field inventory, indexes and AGENTS/CLAUDE/editor guidance need no
change: message/schema/API/storage/workflow ownership and policy are unchanged.
Applied migrations remain unchanged. Benchmark artifacts are refreshed after
execution because the measured store/service source changed.

Remaining operational gates are inventory/reconciliation, verified backup/restore,
draining incompatible writers, explicitly authorized V15 execution, post-cutover
zero-alias/field-count checks and compatible artifact recovery. No physical
history deletion, live-provider throughput, deployment or hosted CI is claimed.

## DAG-07 local completion — 2026-10-25

Owner requested DAG-05/DAG-06 documentation consolidation followed by DAG-07 implementation.
The existing feat/P14-I6 branch and c20d9cb history are preserved. DAG-05 owns the
combined diagnostics/measurement/read-model delivery; DAG-06 is superseded into DAG-05.
DAG-07 is locally completed on source-bound gate **PASS P14-I7 required=8 pass=8**.
The full clean Platform build executes **444 tests / 67 suites**, zero failures,
errors or skips; all 31 critical Java components meet >=80% line/applicable branch.
Ten real migration cases, candidate/admission/preparation/repository regressions,
eight pre-cutover diagnostics and nine current read-model cases pass. The full
build reruns six measured workloads and 24 actual query plans; artifacts are
refreshed because measured service/store source changed. SQL has a behavior matrix
below, not a fabricated numeric Java coverage percentage. Ignored evidence lives
under .agent/check-results/P14-I7; source hashes bind V15, runtime owners and tests.

This dated record describes the earlier source. The fresh isolated completion
and current acceptance matrix are recorded above; no old PASS is reused.

## DAG-05/DAG-06 consolidation — 2026-10-25

Owner requested a documentation-only consolidation: DAG-05 owns the complete diagnostic,
measured-performance and bounded operator read-model deliverable. Former DAG-06 is
superseded into DAG-05; retain its ID only for traceability, without renumbering DAG-07.
No source, old commit, test name or historical check-result manifest is rewritten.
DAG-05 remains completed on the combined original DAG-05 and former DAG-06 acceptance evidence:
latest executed 434 tests / 66 suites, 31 critical Java components >=80% line/branch,
nine read-model cases, eight diagnostic cases and six-workload/24-plan measurements.
The former DAG-06 gate remains named DAG-06 and commit c20d9cb remains unchanged.
OPS consumes consolidated DAG-05; DAG-07 still depends on DAG-04/DAG-05, never on DAG-06.
Architecture, flows, roadmap, field inventory, operator contract and documentation
navigation now use this ownership. Historical dated checkpoints below preserve
their original scope/status/counts. This decision introduces no implementation,
new verification pass, UI/API, migration or retained-data action.

## DAG-06 bounded read-model completion — 2026-10-25

Historical delivery evidence; this scope is now owned by consolidated DAG-05.

Owner-requested branch `feat/P14-I6` starts at merged main `0c521ef`.
DAG-06 completes the approved SQL/read-contract handoff to OPS, without a
new endpoint, UI, runtime DTO or statistics store. The additive readModel v1 in
run_steps.sql preserves the original v1 diagnostic fields. See the
[operator contract](../../../database/diagnostics/p14/v1/read-model.md),
[executed fixtures](../../../database/diagnostics/p14/v1/read-model-fixtures.json)
and [refreshed measured report](../../../database/diagnostics/p14/v1/benchmark-results.md).
DAG-07 remains ready; DAG-06 does not authorize cleanup or preparation activation.

Local gate **PASS P14-I6 required=8 pass=8**: nine DAG-06 PostgreSQL tests,
eight existing diagnostic tests, focused benchmark, clean Platform build,
coverage, owned-file formatting, source/acceptance audit and document consistency.
The full build executes **434 tests / 66 suites**, zero failures/errors/skips.
All 31 critical Java components meet >=80% line/applicable branch coverage;
the changed SQL has executed behavioral coverage below, not a Java percentage.
Source hashes bind the full coverage owners, SQL, DAG-06 test and fixture bytes.
Ignored `.agent/check-results/P14-I6/` retains the gate and coverage evidence.

| Criterion / changed source                                                                     | Executed test mapping and limits                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Frozen path, explicit scope, bounded run/step progress in run_steps.sql                        | JobRunReadModelPostgresTest.exposesBoundedFrozenPathCountsAndDatabaseCaptureClocks checks fingerprint/version, nested predecessor indices, counts, original envelope compatibility and database clocks. thirtyTwoRunsRemainIsolatedAndNeverBecomeGlobalBacklog exercises 32 runs and exact single-run selection.                          |
| Incomplete windows cannot look idle                                                            | invalidMissingDuplicateAndOverBoundWindowsCannotMasqueradeAsIdle covers empty/missing/duplicate/33-run inputs, suppressed operator runs and malformed JSON failure. Structural completeness remains separate from membership confidence.                                                                                                  |
| Execution SUCCESS, publication and preparation RUNNING do not prove worker processing or READY | publishedAndPreparationRunningNeverInventWorkerProcessingOrReady and completedExecutionPathReportsFractionWithoutClaimingDatasetReadiness check completion fractions, joins, null worker/READY/rates and typed unavailable reasons.                                                                                                       |
| UNKNOWN/blocked/failed fail closed                                                             | missingClosureAndUnsupportedRunStateStayUnknownWithNullFraction covers open membership and terminal lifecycle, including outbox BLOCKED; blockedOutboxOverridesSuccessAndKeepsJoinWaiting retains BLOCKED precedence after execution SUCCESS. Unknown fractions are null and counts_trusted is false.                                     |
| Queue partitions, predecessor waits and empty work                                             | waitReasonsSeparateLiveLeaseRetryFailureAndCandidateEligibility exercises valid fenced-lease state, retry delay, failure and downstream wait. zeroChildClosedStepsStillNeedRootSuccessAndNoQueueDoesNotMeanIdle covers empty eligible queues and root-only completion.                                                                    |
| Freshness and throughput handoff                                                               | Actual SQL capture clocks bracket materialized observations; observedAt remains a separate lease clock. Consumer age/skew policy and stale/unavailable examples are specified, not implemented as Console behavior. Live rate fields remain null without an authoritative counter window; DAG-05 synthetic rates retain their provenance. |
| Cost/regression and inherited safety                                                           | Existing eight diagnostics pass, including jsonb poison pagination and BLOCKED/SUCCESS divergence. Six benchmark workloads, five warmups, 30 samples and 24 actual query plans are rerun against the additive SQL. Full regression and attributable coverage preserve the unchanged guard/claim/status paths.                             |

Cross-service impact starts with graph analysis of SQL/test files and is reconciled
against canonical docs: Platform changes read-only projection and disposable tests,
not admission/status/claim writers. Analyzer/Ingestor keep transport/status/provider/
Parquet behavior; Query Service/Console have no endpoint, discovery or UI changes.
Shared contracts/generated code/py-common, Kafka fields/topics, manifests, storage
paths/ownership, READY-last and exact lineage remain unchanged. Persistence uses
existing schema/indexes; no migration/cleanup, configuration change, retained DB
access or writer overlap is introduced. Preparation stays false and 32 crons remain.
Operations gain a SELECT-only contract and bounded unknown/freshness guidance.
Graph bounds and untracked-file indexing are not coverage proof; actual SQL/JUnit
execution and the source/test matrix establish the changed behavior.

Self-review used review-changes: checked output compatibility and bounds, path/run
isolation, counts without fan-out, unknown/blocked priority, valid lease constraints,
worker/READY/rate nulls, clock provenance, read-only transactions and rollback.
The initial lease fixture violated the existing claim-state constraint and was
corrected; all latest checks pass. Added the root-only/zero-queue regression and
explicitly required consumers to carry outer observedAt when extracting readModel.
No unresolved actionable correctness finding remains in the scoped self-review.
This is local review, not an independent reviewer or hosted CI result.

Documentation synchronization updates DAG/OPS, registry, roadmap index/diagram,
release notes, architecture, job flow, database, deployment runbook, development
ownership, documentation entrypoint and diagnostic contract/dictionary/fixtures/
benchmark artifacts. ADRs need no update: no new runtime architecture decision.
Kafka/data-lake and service guides need no update: producer/consumer, API, storage
and service ownership remain unchanged. Field/DTO inventory needs no update: its
DAG-06 internal read-projection declaration is fulfilled without new runtime fields.
The numbered documentation index needs no row for artifacts outside docs.
AGENTS/CLAUDE, .roo and shared skills need no update: workflow/tooling policy is
unchanged. Post-edit graph detection and static consistency review pass.
No owner attestation, hosted CI, deployment, actual worker/provider throughput,
retained migration or OPS UI implementation is claimed.

## DAG-05 review repairs — 2026-10-25

Historical DAG-05 review checkpoint for its repaired source; DAG-06 above owns the latest
additive SQL and regenerated benchmark evidence.

Both review findings were reproduced by two failing PostgreSQL regression tests
before modifying SQL. The repaired source renews DAG-05's local evidence through
`P14-I5-review-20261025`: PASS 7/7, 425 tests / 65 suites with zero failures,
errors or skips, eight actual diagnostic SQL cases, and all 31 critical Java
components at >=80% line and applicable branch coverage. SQL coverage is the
executed behavioral matrix below, not a numeric Java percentage. The original
423-test gate below remains historical evidence for its original source.

| Changed source / safety condition                                             | Executed regression evidence                                                                                                                                                                                                                                                                                                   |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| run_steps.sql: BLOCKED outbox overrides execution SUCCESS or unfinished state | JobRunDiagnosticsPostgresTest.blockedOutboxOverridesSuccessfulAndRunningExecutionsForChainsAndJoins exercises four chain/join and SUCCESS/RUNNING variants, the real markBlocked SUCCESS path, downstream predecessor waits and parity with JobRunDispatchSnapshot.Step.progress(). Unknown membership still takes precedence. |
| legacy_outbox_inventory.sql: guard jsonb representability before casting TEXT | JobRunDiagnosticsPostgresTest.jsonSyntaxValidButJsonbIncompatiblePayloadsCannotPoisonInventoryPagination proves numeric overflow, Unicode NUL and an unpaired surrogate pass IS JSON OBJECT, become INVALID_JSON_OBJECT, and coexist with a valid alias across two size-one cursor pages.                                      |
| Existing diagnostics and performance handoff                                  | All eight SQL cases, the focused benchmark and clean full Platform build pass. Six benchmark workloads, 30 measured samples after five warmups, 24 actual query plans and synthetic stage/pool observations are rerun; the linked measured report and JSON bind the repaired SQL bytes.                                        |

The version-1 output schema and existing classification names remain unchanged.
`pg_input_is_valid(payload, 'jsonb')` is built into the already-required PostgreSQL
16; no extension or migration is introduced. Inventory cannot let a syntactically
valid but unrepresentable JSON value abort cursor continuation. Outbox BLOCKED
cannot report successful progress or open a successor barrier.

Cross-service reconciliation: Platform owns the two SELECT scripts and actual
PostgreSQL regression tests; scheduler admission/status/claim production code is
unchanged. Analyzer and Ingestor have no transport, provider, Parquet or status
changes. Query Service and Console have no endpoint, discovery or UI changes.
Shared contracts/generated libraries/py-common, Kafka, storage paths, manifests,
READY-last and exact lineage are unchanged. Persistence uses existing tables and
indexes; configuration, preparation=false and 32 cron identities are unchanged.
Operations receive corrected read-only observations; retained data is untouched.

Documentation synchronization updates this plan, the canonical increment registry,
release notes, diagnostic instructions/dictionary and regenerated benchmark
artifacts. Reviewed architecture/ADRs, job flow, Kafka/data-lake/database,
deployment/runbook and service ownership need no changes: these repairs restore
the already documented progress and poison-row guarantees without changing their
contracts or runtime. Roadmap index/diagram, governance, development guidance,
documentation index, AGENTS/CLAUDE and repository rules need no changes: IDs,
DAG-05 completed / DAG-06–DAG-07 ready dependencies, navigation and workflow remain intact.
Post-edit graph change detection and the static document-consistency audit are
part of the renewed gate. No hosted CI, deployment, provider, retained database
execution or new owner attestation is claimed.

## DAG-05 completion and measured evidence — 2026-10-25

Historical original completion checkpoint; the review-repair section above owns
the renewed gate, and the linked benchmark artifacts contain the latest rerun.

DAG-05 is completed on source-bound local evidence. DAG-05.a was separately verified and
committed as `734d2ef`; DAG-05.b adds only a disposable benchmark and its observations.
The [v1 diagnostic pack](../../../database/diagnostics/p14/v1/README.md),
[measured report](../../../database/diagnostics/p14/v1/benchmark-results.md),
[machine-readable observation](../../../database/diagnostics/p14/v1/benchmark-results.json)
and [dictionary](../../../database/diagnostics/p14/v1/metrics.md) are the DAG-06/DAG-07 handoff.
Earlier DAG-05.a in-progress statements below are checkpoint history.

Local final gate: **PASS P14-I5 required=7 pass=7**, including focused benchmark,
six actual SQL cases, clean Platform build, coverage, owned-file formatting,
source/SQL/measurement acceptance and static document consistency. The final build
executes 423 tests / 65 suites with zero failures/errors/skips.
All 31 impacted critical Java components meet >=80% line/branch;
there is no fabricated SQL or test-fixture coverage percentage. Source hashes,
actual JUnit cases/counters and the full acceptance matrix are retained under
ignored `.agent/check-results/P14-I5/`.

| DAG-05 criterion / impacted source                                 | Executed evidence and boundary                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Read-only run/step and DAG-07 legacy inventory SQL                 | Six JobRunDiagnosticsPostgresTest cases execute both versioned SELECT files, covering scoped/closed counts, joins, publication versus completion, UNKNOWN, malformed/identity/collision states, delivery/lease partitions, pagination and actual read-only mutation rejection. SQL is behavioral coverage, not a numeric Java percentage.                                                                                                    |
| Snapshot/planner/query/claim measurement                           | JobRunDispatchBenchmarkPostgresTest executes the unchanged production reader/planner/store/service, 5 warmups and 30 measured samples per stage over six declared workloads. Real claim timing includes rollback; actual claim UPDATE EXPLAIN executes only in the disposable rollback transaction.                                                                                                                                          |
| Query cost and comparisons                                         | 24 actual EXPLAIN ANALYZE BUFFERS plans include production snapshot/scoped SQL, FIFO read reference, claim UPDATE and both diagnostic queries. Report records root rows/loops/buffers, node/index choices and planning/execution time. No forced index, guessed pass threshold or unqualified production speedup.                                                                                                                            |
| Round-trip/pool observation                                        | Test-only JdbcMeasurementProbe wraps the real DataSource before JPA/transaction managers are created. JDBC execute and commit/rollback calls define the measured application database-call boundary, not TCP packets. Hikari gauges, acquisition distributions and four controlled waiters are observed; poolPeak fields are independent maxima. The default startup helper keeps its existing no-op path, exercised by the full regression. |
| Planned → offered → claimed → acknowledged → completed distinction | Real dispatcher/registry/claim/JobService.applyStatus execute; counters record 300 allocated quota, 375 offered candidates, 300 visits/claims/fake acknowledgements/synthetic child SUCCESS calls. Offered rows may recur across ticks; fake broker/status throughput shares a declared orchestration window and is not provider/worker capacity.                                                                                            |
| DAG-06/OPS semantic handoff                                        | Dictionary v1 defines bounds, completeness, UNKNOWN/unavailable reasons, lease/retry, publication versus execution/READY, observation windows, measurement units and low-cardinality label rules. No new endpoint, UI, stored metric or worker timing inference.                                                                                                                                                                             |

Observed benchmark window: 2026-10-25T06:46:53.372300Z to 2026-10-25T06:47:13.957600900Z; Windows/Java
21.0.12.1, PostgreSQL PostgreSQL 16.14,
synthetic GLOBAL/VN three-step runs on business date 2035-01-02. Profiles include
1 run × 100 children, 32 runs × 10, a waiting join, retry/live lease, unknown closure
and failed predecessor. p99 at 30 samples is the observed maximum, not an SLA.
Instrumentation and shared-host effects are included. Real provider/network/worker
processing and pg_stat_statements metrics remain explicitly unavailable; source
hashes bind exact local bytes, including checkout line endings.

Cross-service impact: Platform gains test-only datasource/fixture/harness code;
production dispatcher, JobService, producer and guard methods are unchanged.
PostgreSQL diagnostics use existing schema and indexes, with no migration,
extension or retained-state mutation. Analyzer/Ingestor retain transport, status,
provider and Parquet behavior; Query Service/Console retain APIs, discovery and UI.
Contracts/generated code/py-common, Kafka fields, manifests, dataset ownership,
paths, READY-last and exact lineage are unchanged. Preparation=false, all 32 cron
identities, manual HTTP 410 and existing claim/fence behavior remain intact.
Operations gain read-only instructions and reproducible local measurements;
withdrawing the artifacts needs no data rollback. No provider, deployment,
retained DB, hosted CI or owner attestation is claimed.

Documentation synchronization covers Plan/registry/roadmap index+diagram, release
notes, architecture, flow, database, deployment runbook, development ownership,
documentation entrypoint and OPS handoff. Existing ADR, service guides,
field/DTO inventory and AGENTS/CLAUDE/.roo/skills need no change: there is no new
runtime decision, transport/persistent field, service API, agent command or policy.
The numbered doc registry needs no row because the versioned artifacts live
outside docs. Bounded graph results and untracked-file limitations are reconciled
against these canonical areas; they are not executed coverage evidence.

Direct dependent readiness: DAG-06 and DAG-07 become `ready`, not completed. Their
dependencies and objective checks are present, execution is autonomous and no
owner decision blocks development. DAG-06 is isolated to bounded SQL/docs/read-model
fixtures; any public API change needs its own impact review. DAG-07 is isolated to
historical alias normalization/reader retirement; existing producer, JobService
status, notification and Sector Transition writers stay unchanged, and active
NULL-JobRun dispatch remains supported. Reconcile writer overlap again before
their implementation. DAG-07 retained-row inventory, backup/quiescence and migration
authorization remain rollout gates; readiness does not authorize data deletion.
OPS-01's wider shared execution/status writer reconciliation remains pending.
This task completes DAG-05 only; it does not implement DAG-06/DAG-07 or activate preparation.

## DAG-05.a read-only diagnostic pack — 2026-10-25

DAG-05 is `in_progress`. Versioned SELECT-only artifacts live under
[`database/diagnostics/p14/v1`](../../../database/diagnostics/p14/v1/README.md):
run/step progress and legacy outbox inventory, plus the metric/read-projection
dictionary for DAG-06/OPS. No runtime caller, application API, configuration,
migration, index, worker change or metric persistence is introduced.

The run query takes 1–32 explicit run IDs with a global 1024-step/8192-edge window;
separate execution/outbox aggregates avoid fan-out overcounting. It reports closure,
identity, unknown/failure state, transitive join/predecessor waits and publication
separately from execution completion. The inventory reads at most 400 rows plus
one lookahead in UUID order across all delivery states. Malformed payloads, absent
work, parent/definition/payload-parent/run conflicts and projected unique collisions
remain explicit. Results are page observations, not a global cleanup certificate.

Operational invocations require a read-only repeatable-read transaction, five-second
statement timeout and 500ms lock timeout. Result limits do not cap every underlying
membership scan; query plans and workload measurements remain essential. Tests
bind the actual SQL files against disposable PostgreSQL 16, including read-only
write rejection. No retained database is queried or changed.

Local DAG-05.a checkpoint gate PASS 6/6: six actual SQL/PostgreSQL cases and
422 full Platform tests / 64 suites, zero failures/errors/skips.
All 31 critical Java components remain >=80% line/branch. Clean build,
Platform coverage, owned-file format, source/SQL acceptance matrix and documentation
consistency pass. Exact SQL/test hashes and executed case matrix are retained in
ignored `.agent/check-results/P14-I5a/`. No numeric SQL coverage is fabricated. DAG-05 benchmark distributions, pool/round-trip
observations, comparisons and synthetic stage throughput remain DAG-05.b; no complete
DAG-05, DAG-06 or DAG-07 PASS/readiness is claimed by this checkpoint.

Blast-radius reconciliation: Platform gains test-only fixtures and diagnostics;
production dispatcher/status/producer/guard code is unchanged. PostgreSQL reads
existing V12/V13 state with no schema/extension/retention change. Analyzer/Ingestor
retain command/status, producer scope and Parquet responsibilities; Query Service
and Console retain APIs/discovery/UI; shared contracts, generated protobuf,
py-common, Kafka fields, manifests, paths, dataset ownership and exact lineage are
unchanged. Configuration, preparation=false and cron identities are unchanged.
Tests/operations gain read-only query invocation and a versioned observation
dictionary. Graph results are bounded and cannot prove cross-language isolation;
these boundaries are reconciled against the canonical documents indexed by docs.

Documentation disposition: Plan, registry, roadmap index/diagram, release notes,
database guide, development ownership and documentation entrypoint link the artifact.
The numbered documentation registry needs no new row: artifacts live outside docs.
Architecture/ADR/flow, service guides, deployment runbook, field/DTO reference and
AGENTS/CLAUDE/.roo/skills need no semantic update: this adds no runtime/transport,
writer, rollout switch, persistent field or agent policy. DAG-06 read-model delivery,
DAG-07 normalization, real worker timing, provider/runtime deployment and CI remain
separate; the dictionary explicitly marks unavailable observations as unknown.

## DAG-04 review regressions — 2026-10-25

The current status handler is `JobService.applyStatus()`, not `handleStatus()`.
It calls `saveAndFlush` on the child, then `aggregateParentExecution` locks the
parent for update. Source inspection confirms the review's lock-order concern
despite the incorrect method name. Two real PostgreSQL regressions failed on the
pre-fix implementation: budget-one run rotation selected the first run again,
and legacy approved-input admission timed out waiting for a worker-locked child.
These failures are recorded as `test/reproduce-before-fix`, separate from the
required passing post-fix gate; they are not erased or treated as passing tests.

The coordinator now restores the rotated `findRunPage` order after the snapshot
SQL sorts by request time. The planner's cursor contract and snapshot membership,
freshness and completeness remain unchanged. Four actual dispatch ticks alternate
between two runs at budget one while both still have eligible backlog; no mocked
snapshot ordering substitutes for this regression.

For legacy admission, the store locks the stored execution with SHARE SKIP LOCKED,
then locks the eligible message, resolves work identity without loading the mutable
child, and acquires FOR UPDATE SKIP LOCKED on that actual work execution. Only then
does it load/validate the candidate and invoke the existing claim/version write.
A busy child returns no claim and consumes no attempt, releasing the parent lock
at transaction end. This avoids waiting for child metadata while holding the
parent, and avoids loading stale child state before acquiring its write lock.
The regression holds the child in a worker transaction, verifies admission returns
without waiting, invokes real `applyStatus()`, proves child and parent SUCCESS,
then retries and persists approved versions on the actual child. The status owner
and aggregation algorithm are unchanged; Kafka remains outside admission locks.

Local post-fix gate `P14-I4-review-20261025`: PASS 8/8, 416
tests / 63 suites, zero failures/errors/skips. Focused admission,
coordinator, JobService and candidate suites pass; clean build, Platform coverage,
source-bound attributable coverage/acceptance, owned-file format, explicit
Prettier check and static documentation consistency pass. All 31
critical Java components meet >=80% line/branch. Exact cases and source/test/config
SHA-256 bindings are retained in ignored `.agent/check-results/P14-I4-review-20261025/`.
The 2026-10-24 gate below is historical evidence for its pre-review source, not a
verification substitute for this repair. SQL has no invented numeric coverage.

| Changed / impacted source                                                                   | Executed regression                                                                                                             | Line / branch    |
| ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- | ---------------- |
| JobRunDispatchCoordinator.load                                                              | realSnapshotPreservesRotatedRunPageAtBudgetOne; coordinator fairness/quota cases                                                | 100.00% / 98.15% |
| JobRunDispatchStore.claimLegacy                                                             | legacyChildStatusCanFinishWhileApprovedInputAdmissionSkipsItsBusyWorkRow; existing strict legacy and lock/fence cases           | 100.00% / 89.47% |
| SchedulerOutboxService.findLegacyWorkExecutionId / candidate validation / approved versions | legacyWorkIdentityIsResolvedWithoutLoadingChildBeforeItsLock; PostgreSQL child/status retry regression and full candidate suite | 99.08% / 90.62%  |
| JobService.applyStatus / aggregateParentExecution (unchanged production source)             | Real worker transaction in the new regression; full JobService regression                                                       | 95.12% / 88.76%  |

Cross-service reconciliation: Platform admission/candidate reads and tests change;
persistence uses existing row locks only, without schema/trigger/status/migration
changes. Analyzer/Ingestor command/status consumers and producers are unchanged;
Query Service/Console APIs are unchanged; contracts, py-common, Kafka fields,
manifests, READY-last, dataset paths/ownership and exact lineage remain unchanged.
Configuration, 32 cron entries, preparation=false, retained data and operations
rollout remain unchanged. Graph analysis is bounded and reconciled against the
same canonical architecture/flow/Kafka/data-lake/database/service/ownership owners
as DAG-04.c. Plan, registry, release notes, ADR, flow and database documentation are
updated. Architecture, deployment runbook, service/development guides, indexes,
field/DTO reference, AGENTS/CLAUDE/.roo/skills need no edit: this restores their
existing fairness/nonblocking claim guarantees without adding a public contract,
deployment flag, data field, document or agent workflow.

Legacy retirement is now scheduled as DAG-07 (pending on DAG-04/DAG-05): current `enqueue` already
writes child-FK messages, so old parent-FK/payload-child compatibility can be
retired after retained-row reconciliation; it is distinct from removing the
still-active NULL-JobRun scheduling path. No data deletion or migration execution
is authorized by these two bug fixes. DAG-04 completion and DAG-05/DAG-06 readiness are unchanged
after this renewed gate; no CI, provider, retained rollout or deployment is claimed.

## DAG-04.c integrated admission and completion — 2026-10-24

DAG-04.a (`9c7fbfc`) and DAG-04.b (`7213795`) are verified checkpoints. DAG-04.c connects
`JobRunDispatchCoordinator` to `SchedulerOutboxDispatcher`, completing DAG-04's
Platform-local runtime implementation. The dated inactive descriptions below
describe those earlier checkpoints, not the current dispatcher.

The coordinator rotates a bounded 32-run window, takes a read-only snapshot and
plans the earliest unfinished closed path. Dispatch budget is 1–100; scoped reads
are at most four times allocated quota, with a separate legacy lane, primary
quotas and round-robin overflow. Managed and legacy opportunities alternate at
budget one. Run cursors advance only for visited opportunities or empty scopes;
they are advisory, never completion/identity authority. Normal candidate output
is bounded at 800 and fallback at 400. Stale/incomplete snapshots or planner/read
exceptions enter paginated FIFO fallback. Every linked fallback row still uses
locked JobRun admission; database failure produces no candidates. An enabled
planner never implicitly falls back to the historical unscoped claim path.

Every visited candidate goes through DependencyRegistry before claim. WAITING,
BLOCKED, malformed/failed guard decisions and lost claims leave capacity for
other selected work. Registry errors defer without attempts; BLOCKED is terminal,
not a fabricated worker failure. The store locks run, transitive roots/children
and message using SKIP LOCKED, verifies closed counts and exact definition/scope/
date, and rereads current status on the same connection through the fenced claim.
No Kafka I/O occurs under these locks. Approved versions persist only after a
successful claim, on the actual work execution; legacy parent-FK/child-payload
messages retain that compatibility and cannot alias another definition/run.

Before each Kafka send the dispatcher renews the exact still-live token/owner.
Expired/superseded claims are not sent. Lease duration must exceed the 15-second
publish timeout; the two-minute default is unchanged. Renewal, ack and retry
timestamps use the tick's clock plus elapsed monotonic time, including queue/send
delay. Acknowledgement/retry remain fenced and preserve identity. Delivery remains
at-least-once; consumer idempotency is still required. PUBLISHED never means worker
SUCCESS or dataset READY. No new execution/outbox status is introduced.

### Executed acceptance and impact-to-test matrix

Local gate: **PASS P14-I4 required=8 pass=8 fail=0 unknown=0 missing=0
sources=exit_code**. The final clean build executes 413 tests / 63
suites, zero failures/errors/skips; the seven integrated focused suites execute
88 cases. The full regression also executes planner/snapshot suites.
Required checks are changed-file formatting, focused tests, clean Platform build,
Platform coverage, attributable coverage, acceptance evidence, static documentation
consistency and explicit owned-document Prettier check. No CI, merge, retained-DB
rollout, live provider or deployed worker claim is inferred.

| Criterion / feature                                                                                                                                                     | Changed or directly impacted production source                                         | Executed evidence                                                                                                                                                                                                                                                              | Line / branch                                                                   |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| Closed bounded snapshot, published-but-unfinished work, UNKNOWN, same-connection locked reads                                                                           | JobRunDispatchSnapshot / JobRunDispatchSnapshotReader                                  | Ten JobRunDispatchSnapshotPostgresTest cases: closure, aggregates, bounds, direct root success, transaction boundary; actual snapshot SQL EXPLAIN                                                                                                                              | 100.00% / 81.82%; snapshot records individually >=80%                           |
| Earliest unfinished transitive path, joins, scope isolation, quota allocation                                                                                           | JobRunDispatchPlanner                                                                  | Twelve JobRunDispatchPlannerTest cases and real admission joins/failures/out-of-order SUCCESS cases                                                                                                                                                                            | 100.00% / 100.00%                                                               |
| 100-item budget-75 trace, WAIT then downstream, unused quota and legacy/run fairness                                                                                    | JobRunDispatchCoordinator                                                              | integratedHundredItemBudget75TraceRequiresClosedSuccessBeforeEveryAdvance; waitingBlockedAndLostClaimsCannotConsumeOtherReadyScopeBudget; eight coordinator cases including budget-one A/legacy/B rotation                                                                     | 100.00% / 98.15%                                                                |
| Scoped SQL, admission locking, failed/unknown/incomplete membership, concurrent claims, strict legacy, fallback/restart and planned SYMBOL/EXCHANGE/GLOBAL/date mapping | JobRunDispatchStore                                                                    | Seventeen JobRunAdmissionPostgresTest cases use real JPA/JDBC/PostgreSQL; lock each run/root/child/message, mutate predecessor after snapshot, metadata rollback, cursor wrap and actual scoped SQL EXPLAIN                                                                    | 100.00% / 91.43%                                                                |
| READY/WAITING/BLOCKED and registry error handling, bounded refill, per-send renewal                                                                                     | SchedulerOutboxDispatcher                                                              | Eight dispatcher cases, actual real-registry prepared producer, SUCCESS-without-READY waits, JobSchedulerDependencyPostgresTest and integrated admission tests                                                                                                                 | 100.00% / 100.00%                                                               |
| Ordered poison-safe batch, frozen identity, compatible legacy child identity and approved versions after claim                                                          | SchedulerOutboxService; SchedulerOutboxRepository.findAllCandidates (declarative JPQL) | Nine SchedulerOutboxCandidateTest cases plus real PostgreSQL single-batch query, losing-claim and rollback cases                                                                                                                                                               | 99.04% / 90.48%; no invented JPQL percentage                                    |
| Claim attempts/status/availability, live lease renewal, exact owner/token ack and retry                                                                                 | SchedulerOutboxRepositoryCustom / SchedulerOutboxRepositoryImpl                        | Real concurrent claim/recovery, expired/foreign/superseded/PUBLISHED renewal, steal-later-batch-fence, retry identity and terminal BLOCKED tests; ten JobDefinitionClaimRepositoryPostgresTest cases                                                                           | 99.14% / 88.46%                                                                 |
| Directly impacted legacy execution aggregation and approved version persistence                                                                                         | JobService                                                                             | Full scheduler/JobService regression and actual prepared SYNC_SYMBOLS dispatch without fabricated execution SUCCESS                                                                                                                                                            | 95.12% / 88.76%                                                                 |
| Graph-reached preparation callers and inactive legacy read projection                                                                                                   | JobProducer.prepareRunStep / prepareDispatchInternal; BacklogSnapshotService.capture   | Actual prepared SYNC_SYMBOLS integration, ten JobDefinitionClaimRepositoryPostgresTest cases and full producer regression; BacklogSnapshotServiceTest executes unchanged findBacklogGroups projection. Legacy projection has no runtime caller and no new admission authority. | JobProducer 100% / 100%; BacklogSnapshotService 100% / 87.50%                   |
| Startup/rollout compatibility and configuration bounds                                                                                                                  | application.yaml; coordinator/dispatcher constructors                                  | Real Spring preparation-enabled tests; ApplicationContextRunner rejects preparation=true/planning=false; lease <=15s rejected; V11 legacy PENDING/PUBLISHED/BLOCKED migration tests                                                                                            | Constructor counters included above; configuration/SQL have behavioral evidence |

All 31 critical Java classes/records independently meet >=80% line and
applicable branch coverage. Exact JUnit cases, per-class counters and SHA-256
source/test/config bindings are in ignored
`.agent/check-results/P14-I4/attributable-coverage.json`; acceptance-evidence maps
the five DAG-04 criteria and all ten transferred TD-014 invariants to executed cases.
There is no fabricated SQL coverage percentage. Disposable PostgreSQL query plans
are targeted correctness/cost evidence, not production performance or DAG-05's
environment/window-aware latency, pool and throughput benchmark deliverable.

### Cross-service blast radius and documentation disposition

Graph impact/change analysis identifies dispatcher, admission, candidate service,
repository and JobService/producer callers. Its bounded/truncated edges and
untracked-file limitations do not prove isolation. The following reconciliation
uses the canonical architecture, flow, Kafka, data-lake, database, deployment,
service and ownership documents indexed by docs/README.md and direct source/tests.

| Area                       | Impact / concrete no-impact reason                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform                   | Coordinator/dispatcher/store/outbox service/repository changes above; existing JobService and producer/status boundaries exercised. No notification, Sector Transition or unrelated verification_pending writer edits.                                                                                                                                                                                                                                                                              |
| Analyzer                   | Existing command/status and approved dataset versions unchanged; no analysis handlers, concurrency, producer scope or Parquet writes changed.                                                                                                                                                                                                                                                                                                                                                       |
| Ingestor                   | Existing SYNC_SYMBOLS commands/status and symbol upsert ownership retained. Actual Platform producer tested with mocked Kafka; no provider/worker process activation claimed.                                                                                                                                                                                                                                                                                                                       |
| Query Service              | No endpoint, query engine, dataset discovery or read contract changed.                                                                                                                                                                                                                                                                                                                                                                                                                              |
| Console                    | No view/API/manual-trigger behavior changed; retired routes remain HTTP 410 under TD-017.                                                                                                                                                                                                                                                                                                                                                                                                           |
| Shared contracts/libraries | No protobuf, generated code, py-common, Kafka business field, manifest, path or dataset owner change. READY-last and exact lineage remain existing guard/worker responsibilities; SUCCESS-without-READY rejection is exercised.                                                                                                                                                                                                                                                                     |
| Persistence                | Reads/locks and fenced renewal reuse V12/V13 and existing indexes. No new schema, migration, trigger, status, retention, deletion or applied migration rewrite. V11 retained-row compatibility executes in a disposable DB.                                                                                                                                                                                                                                                                         |
| Configuration              | New APP_SCHEDULER_JOB_RUN_PLANNING_ENABLED defaults true; root local/deployment environment examples document it and remove the retired deployment-only manual allow-list example. Preparation stays false. Startup rejects unsafe combination and lease <=publish timeout. No credentials/topics/regions change.                                                                                                                                                                                   |
| Tests / operations         | Real bounded PostgreSQL races/rollback/restart/query plans, per-class coverage and fake Kafka send/timeout paths; low-cardinality mode/error diagnostics. New rollout/rollback runbook describes controlled historical FIFO rollback without deleting state.                                                                                                                                                                                                                                        |
| Documentation              | Plan, registry, roadmap index/diagram, release notes, architecture, ADR, execution flow, database, development ownership, Platform README, OBX, TD-014/debt index and documentation indexes updated. Deployment gets a dedicated runbook.                                                                                                                                                                                                                                                           |
| Reviewed without edits     | Kafka/data-lake canonical contracts and Analyzer/Ingestor/Query/Console guides: no wire/storage/worker/UI changes. Existing deployment 001–003 keep their separate infrastructure/migration subjects; new runbook owns DAG-04. Field/DTO reference: no transport/persistence field or new table. AGENTS/CLAUDE/.roo/shared skills: workflow/ownership guardrails remain applicable; no new agent command or verification policy. ADR registry: existing ADR-007 is updated, no new decision number. |

### Completion and remaining boundary

DAG-04 is completed on local source-bound evidence; TD-014's transferred safety package
is closed without resurrecting superseded GUARD-03. Planning defaults on, but JobRun
**preparation remains false**, all 32 cron identities remain, and no retained
environment has been activated. See the [rollout/rollback runbook](../../operations/004-job-run-admission-rollout.md).
The owner must select terminal/standalone entry targets and review overlapping
shared GLOBAL upstream work before enabling preparation. Typed future scopes are
tested as storage/admission fixtures, not as supported symbol producer narrowing
or cross-run shared-work coalescing; separate immutable runs remain separate.

DAG-05 is ready for bounded read-only diagnostics/benchmark artifacts and documentation,
isolated from other apps/core execution/status/notification writers. Any production
instrumentation edit must first reconcile that writer overlap. DAG-06 remains pending
on DAG-05. OPS-01's dependencies are met, but remains pending until its wider shared
execution/status/contract ownership is reconciled against verification_pending
CORE-06/NOTIF-01/NOTIF-02/NOTIF-05/INTRA-01. This task stops at completed DAG-04; it does not implement DAG-05/DAG-06,
backfill, provider runtime activation, manual triggers or worker throughput changes.

## DAG-04.b scoped selection and locked admission — 2026-10-24

DAG-04.a was verified and committed as `9c7fbfc`. Owner requested verify/document/commit
after every bounded part and continuation until full DAG-04 completion. Current scope
adds the admission store before wiring the dispatcher; DAG-04 remains `in_progress`.
No production dispatcher uses this store yet. DAG-04.a's dated inactive-API descriptions
below are its checkpoint history, not the current DAG-04 completion claim.

[`JobRunDispatchStore`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/planning/JobRunDispatchStore.java)
adds keyset rotation over at most 32 due JobRuns, candidate reads restricted to one
exact run/step/definition/effective scope/date, and a separate NULL-run legacy FIFO
query. Candidate limits are 1–400. Candidate entities are batch-fetched with their
execution/definition, preserving SQL order and handling disappeared rows without
N+1 work lookups on frozen membership. Prepared payloads cannot retarget another
execution; historical unlinked parent/child payload lookup remains compatible.

Admission runs in a five-second transaction, locks the JobRun, then the selected
step and all transitive ancestor executions (roots before children), then the
message. Every locking read uses SKIP LOCKED. Expected closed membership counts
must match the locked set, bounded at 21024 executions; a busy, incomplete or
oversized set does not claim or consume an attempt. A snapshot reread uses the
same connection under these locks, avoiding a nested pool connection and preserving
current status through claim. Exact scope/definition, closure, all ancestor SUCCESS
and outbox status/availability/lease are revalidated. Input versions are written
only after the existing atomic fenced claim succeeds, in the same transaction;
metadata failure rolls the claim back. No Kafka I/O occurs under these locks.

The pure planner now checks transitive ancestors too: out-of-order intermediate
SUCCESS cannot hide an unfinished earlier ancestor. Neither planner nor store
replaces DependencyRegistry READY/exact-version approval; integrated caller
evaluation, starvation control, fallback and publish handling remain DAG-04.c work.

Shared-path isolation is expanded explicitly: scheduler planning, outbox candidate
loading, repository batch reads and claim metadata ordering are owned by DAG-04.b.
CORE-06/NOTIF-01/NOTIF-02/NOTIF-05/INTRA-01 writers, notification handlers, Sector Transition paths,
worker statuses and producer preparation are unchanged. Legacy claim behavior
changes only by preventing metadata writes from lost claims. New batch APIs remain
scheduler-internal; there is no public HTTP or worker transport change.

| Surface                                 | Reconciled impact / no-impact reason                                                                                                                                                                                                                                          |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform / persistence                  | New scoped SQL/transactional store, transitive planning and batch JPA reads; existing claim/lease/attempt/fence SQL is reused. No migration, index, closure trigger, lifecycle, retention or schema change.                                                                   |
| Analyzer / Ingestor                     | Existing dependency/version inputs and job transport unchanged; no provider, worker concurrency or dataset producer change. No unsupported scope activation.                                                                                                                  |
| Query Service / Console                 | No API, UI, query engine or dataset discovery change.                                                                                                                                                                                                                         |
| Contracts / libraries / storage         | No protobuf/generated output, py-common, Kafka/topic/manifest/path/READY-last/lineage change; the registry retains data-readiness authority.                                                                                                                                  |
| Configuration / deployment / operations | No flag/default/cron/endpoint/deployment change; preparation stays false. All database execution is in disposable PostgreSQL tests.                                                                                                                                           |
| Tests                                   | Actual JPA/JDBC admission tests cover stale/failed/join/identity/legacy/bounds, busy run/root/child/message locks, concurrent claims, lease recovery, fenced retry/ack and metadata rollback; planner/outbox tests cover transitive ordering and batch/losing-claim behavior. |

Initial graph analysis on shared outbox/planner paths found 41 direct nodes, ten
impacted nodes, four additional files, truncation and 148 unresolved call sites.
The exact source/caller and cross-service reconciliation above supplements it.

Local checkpoint gate: `PASS P14-I4b required=7 pass=7 fail=0 unknown=0 missing=0 sources=exit_code`.
Executed 389 full Platform tests / 62 suites and 37 focused cases,
zero failures/errors/skips. Clean build, coverage, changed-file format, explicit
11-document Prettier check, attributable coverage and static consistency pass.
The impact/source/test matrix is bound to actual executed JUnit cases and per-class
JaCoCo counters in ignored `.agent/check-results/P14-I4b/attributable-coverage.json`.

| Critical feature / source                                                                                                                   | Executed evidence                                                                                                  | Line / branch     |
| ------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ----------------- |
| JobRunDispatchStore: page wrap, exact scope, closed transitive admission, locks, fenced recovery, retry/ack, metadata rollback              | Eight JobRunAdmissionPostgresTest cases exercise actual JPA/JDBC against disposable PostgreSQL                     | 100.00% / 87.50%  |
| JobRunDispatchPlanner: earliest unfinished transitive path, joins/fairness/bounds                                                           | 12 JobRunDispatchPlannerTest cases, including out-of-order intermediate SUCCESS                                    | 100.00% / 100.00% |
| JobRunDispatchSnapshotReader: same-connection locked read and independent read-only snapshot                                                | Ten JobRunDispatchSnapshotPostgresTest cases plus admission cases; no new connection while holding admission locks | 100.00% / 81.82%  |
| SchedulerOutboxService: ordered batch reads, frozen-payload identity, losing-claim metadata safety and existing enqueue/claim compatibility | Seven SchedulerOutboxCandidateTest cases, real admission tests and full scheduler regression                       | 99.44% / 92.73%   |

All 18 critical Java components meet at least 80% line and applicable
branch coverage. Declarative JPQL/native SQL are proved by executed PostgreSQL cases;
no Java/SQL coverage percentage is inferred for repository annotations. The batch
test records exactly one JPA prepared statement per candidate batch, plus the
separate bounded JDBC ID read. This is targeted query evidence, not DAG-05 workload
performance. Unsupported/corrupt-schema guards retain explicit unexecuted branches
without weakening the numeric threshold. No owner attestation, deployment, provider
call or complete-DAG-04 result is substituted for this service-level checkpoint.

Documentation disposition: DAG, registry/current roadmap, system overview,
job flow, database boundary, Platform README, ADR 007 and root release notes
describe this service-level checkpoint; TD-014 remains open for final integrated
dispatcher proof. Kafka/data-lake/deployment/index/agent guidance and OBX/BFL/OPS
need no new change because their contracts, rollout, ownership and dependencies
remain valid. DAG-04.c must add actual dispatcher selection/guard/revalidation/fallback
and publish evidence before marking DAG-04 completed; DAG-05/DAG-06 remain pending.

## DAG-04.a bounded snapshot and planner — 2026-10-24

Owner requested continuation after the DAG-02/DAG-03 merge. DAG-04 is `in_progress`;
DAG-04.a is a review checkpoint under that ID, not an independently completed increment.
The current agent owns this bounded implementation. The dated DAG-02/DAG-03 completion
record below retains its earlier DAG-04-pending/readiness assessment; this checkpoint
supersedes that assessment only for the explicitly isolated paths below.

Source added:

- [`JobRunDispatchSnapshotReader`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/planning/JobRunDispatchSnapshotReader.java)
  accepts 1–32 explicit distinct run IDs and rejects missing/unsupported/oversized
  populations. At most 1024 total steps and 8192 edges are accepted per read;
  overflow is incomplete, never a truncated successful path. Three parameterized
  queries run inside a new read-only REPEATABLE READ transaction with a five-second
  timeout. Separate scoped execution/outbox aggregates prevent join overcounting.
- [`JobRunDispatchSnapshot`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/planning/JobRunDispatchSnapshot.java)
  separates population completeness from each run's sealed identity/count/path
  validity. Exact run/step identity, effective scope/date, direct predecessors,
  expected/actual execution/message counts, SUCCESS/failure/unknown counts and
  exclusive eligible/leased/retry-delayed/PUBLISHED/BLOCKED buckets remain visible.
  Every required execution, including the parent, must be SUCCESS; neither
  PUBLISHED nor a parent-only SUCCESS opens the barrier. Zero-child/zero-message
  steps need an explicitly successful closed parent. Legacy optional V12 links
  without V13 closure remain UNKNOWN, never fabricated success.
- [`JobRunDispatchPlanner`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/planning/JobRunDispatchPlanner.java)
  is pure and has no runtime caller. It chooses only unfinished steps whose direct
  predecessors are all successfully closed; independent roots remain eligible
  while joins wait. Bounded round-robin turns are allocated per run, then across
  eligible sibling roots. Unused quota passes to other runs; the returned advisory
  cursor follows the last allocated turn. Stale/future/incomplete population
  snapshots allocate nothing. A malformed/unknown/terminal run cannot dispatch
  and does not block separately valid runs in a complete requested population.

Isolation reconciliation: all five new production/test files are under scheduler
`planning`; no existing producer, claim/status/upsert handler, execution writer,
notification module, Sector Transition path or shared application wiring is edited.
The reader is an injectable read-only bean; only focused tests currently call it.
CORE-06, NOTIF-01/NOTIF-02/NOTIF-05 and INTRA-01 retain their existing source/evidence/ownership; their
pending verification is not borrowed as DAG-04 evidence. This establishes isolation
for DAG-04.a only. Dispatcher/repository admission paths require a renewed ownership
and impact review for the next checkpoint.

Initial graph analysis found 20 direct nodes, two impacted test nodes, 73 unresolved
call sites and a stale pre-merge index. These bounded results do not prove isolation;
the exact new-file scope, caller inventory and canonical documents reconcile it.
Post-edit incremental graph update reached HEAD and change detection ran for the
14 owned paths. It reported zero changed symbols because the five new Java files
remain untracked and were not indexed, even after a full 518-file refresh; Markdown has no execution graph. This is
an analysis limitation, not a zero-impact or test-coverage verdict. Source caller
inspection finds no production caller beyond the reader's constructor and the
pure planner declaration. No staging is performed merely to satisfy graph output.

| Surface                      | Impact / no-impact reason                                                                                                                                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform                     | Add read-only bounded snapshot DTO/reader and pure planning API; no scheduler/dispatcher caller, claim, publish, status or execution mutation. Existing backlog-only scaffolding remains inactive and unchanged. |
| Persistence                  | Read existing V12/V13 frozen paths/closure/execution/outbox indexes; no migration, index, retention, DML trigger or database lifecycle change. No kept environment is accessed by tests.                         |
| Analyzer / Ingestor          | No Kafka payload/topic/producer/consumer, worker runtime, concurrency or provider change. SYMBOL/EXCHANGE/SECTOR fixture reads do not activate unsupported producer scopes.                                      |
| Query Service / Console      | No endpoint, read contract, UI, query engine or dataset-discovery change; no OPS delivery is claimed.                                                                                                            |
| Shared contracts / libraries | No protobuf/generated output, shared JSON contract or py-common change. New Java records remain scheduler-local.                                                                                                 |
| Configuration / deployment   | No property, default, environment, Docker, cron or deployment workflow change. Preparation remains false; all 32 cron identities remain.                                                                         |
| Storage / data safety        | No Parquet/manifest/path/writer change. DependencyRegistry retains READY and exact-version authority; this planner cannot grant dataset readiness or Kafka admission.                                            |
| Tests / operations           | New pure tests and isolated PostgreSQL fixtures, including bounded EXPLAIN evidence when executed. No watcher, application launch, live provider, operational activation or retained-database migration.         |

### DAG-04.a source-to-test matrix and execution boundary

| Feature/source                                                                                                                          | Focused test evidence to execute                                                                                                                                                                                               | Current evidence                                                               |
| --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------ |
| Snapshot records: immutable collections, closure/identity/count consistency, failure/unknown, target ancestor membership                | JobRunDispatchPlannerTest: malformedOrDisconnectedPathsCannotBeInterpretedAsReady; closureIdentityCountsAndUnknownEvidenceFailClosed; snapshotAndPlanCollectionsAreImmutableAndDuplicateRunsRejected                           | PASS; executed in focused and clean-build suites                               |
| Pure planner: 100 items/budget 75, closed SUCCESS barrier, joins, root/run fairness, quota reuse, scope/date isolation, freshness       | JobRunDispatchPlannerTest: hundredItemsBudget75SendsRemainderThenWaitsForEveryExecutionSuccess; joinsRequireAllPredecessorsAndParentSuccessCannotHideRunningChildren; cursor/unusedQuota/siblingRoots/typedScopes/stale tests  | PASS; executed in focused and clean-build suites                               |
| PostgreSQL reader: real V12/V13 closure and status/outbox populations, legacy/missing/terminal/bounds, restart, uncommitted preparation | JobRunDispatchSnapshotPostgresTest: actualHundredItemTrace; joinsFailedBranchesAndOtherRuns; leaseDelayPublicationAndBlockedCounts; missingLegacyUnpreparedTerminalAndBounds; uncommittedPreparation; aggregateStepBound tests | PASS; executed in focused and clean-build suites                               |
| Exact aggregate SQL and nonmutation                                                                                                     | JobRunDispatchSnapshotPostgresTest.boundedExplainUsesActualSnapshotSqlWithoutMutatingOrClaimingWork; report build/reports/job-run-dispatch/snapshot-explain.json                                                               | PASS; actual 3-row aggregate EXPLAIN retained; no DAG-05-scale benchmark claim |

Owner approved automatic verification for this session. Local checkpoint gate:
`PASS P14-I4a required=7 pass=7 fail=0 unknown=0 missing=0 sources=exit_code`.
Executed 20 focused cases and 377 full Platform tests with zero failures/errors/
skips. Clean build, coverage, changed-file format, explicit Markdown format check,
attributable coverage and static document structure all pass. All 15 new Java
classes/records/enums have 100% line coverage; the reader has 80% branch coverage,
and all other applicable branches have 100%. The unexecuted reader defenses
cover unsupported/malformed persisted headers and inconsistent population sizes
currently prohibited by V12 constraints; they are not represented as executed.
SQL is not numerically instrumented by JaCoCo. Nine real PostgreSQL cases and
actual bounded EXPLAIN supplement it; this is not a SQL coverage percentage or
an integrated dispatcher/worker performance claim. The first clean build caught
an invalid lease fixture; it was repaired to supply token/owner/expiry together,
and the final full build passed. Existing shutdown Hikari/JPA warnings are
non-failing. Local evidence and five-file source/test SHA-256 binding are in
ignored `.agent/check-results/P14-I4a/attributable-coverage.json`.
No earlier DAG-02/DAG-03 PASS, owner attestation, CI, runtime activation or full DAG-04
completion is substituted for this new checkpoint evidence.

Remaining DAG-04 work: bounded work discovery and cursor ownership; scoped candidate
queries and no-starvation reallocation on actual WAITING/BLOCKED/lost claims;
existing DependencyRegistry per candidate; atomic predecessor/closure revalidation
at claim under concurrency; unchanged fencing/attempt/retry/publish-ack semantics;
barrier-preserving fallback and old-row compatibility; full TD-014 safety matrix;
startup/query cost/concurrency/restart evidence and a conscious activation/rollback
boundary. This checkpoint cannot safely enable preparation or replace FIFO.
DAG-05 measured diagnostics and DAG-06 operations handoff remain pending on full DAG-04/DAG-05.

Documentation disposition: plan/registry/roadmap summaries and diagram, execution
flow, system overview, database read-boundary description, Platform README and
root release notes reflect this inactive checkpoint. ADR 007 is unchanged because
claim/guard/publish authority is untouched. Kafka/data-lake/deployment documents,
OBX/BFL/OPS, indexes, development ownership, AGENTS/CLAUDE/rules and skills
need no change: no new document, producer/contract/schema/default/command/owner or
policy is introduced. No CI/merge/deployment/whole-DAG-04 completion is claimed.

Static documentation audit: consistent for this bounded source-present checkpoint.
Reviewed current DAG IDs/status/dependencies, the nine documentation surfaces,
new local source/test entrypoints and checkpoint anchors, preserved historical
evidence, explicit no-update reasons and unchanged contract/migration/activation
claims. DAG-04 remains in progress; no unchecked acceptance item is promoted.
The seven-check local checkpoint gate passes. The bounded helper checks 17 added
links/anchors, three plan structures and 61 unique registry identities; manual
status/ownership/contract review supplements it. Documentation edits are formatted
and rechecked after recording evidence. Full DAG-04 acceptance remains unchecked
because discovery, guarded admission and TD-014 integration are still outstanding.

## DAG-02/DAG-03 completion and remaining DAG work — 2026-10-24

Owner requested verification and completion marking. DAG-02 and DAG-03 are now
`completed` in the registry after acceptance-by-acceptance reconciliation, not
merely from a command PASS. The historical checkpoint statuses below retain their
dates; the registry and this completion record describe current status.

Bound gate: `PASS P14-I2-I3-coverage-docs-20261023 required=7 pass=7 fail=0 unknown=0 missing=0`.
The 2026-10-24 source/test/migration hash comparison found zero changes against
the executed clean-build binding, including Console source; no unchanged suite
was rerun. Clean build executed 357 Platform tests / 59 suites, no failures/errors/
skips; 19 focused cases and all 32 audited critical components meet 80% line and
applicable branch coverage. Prior Console test/typecheck/lint/build evidence
covers its unchanged DAG-03.d withdrawal. Static documentation consistency is reviewed
again for the completion edit. No CI/deployment/provider/live gate is asserted or
waived; the bounded inactive handoff/preparation scope does not require activation.

### Acceptance-to-evidence reconciliation

| Increment / criterion                                                                                         | Executed source/test evidence                                                                                                                                                                                | Result                                                      |
| ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------- |
| DAG-02 validated definition-specific closure/order, bounds, roots/joins and invalid mapping/cycle rejection   | RequiredPathResolverTest (11), StaticJobTopologyTest (5), StaticDefinitionDependenciesTest (5); resolver 100% line / 95.83% branch, topology 99.23% / 94.83%                                                 | PASS                                                        |
| DAG-02 versioned immutable handoff and DAG-03 compatibility                                                   | RequiredPathResolver contract v1 and nested records; FrozenJobRunPathTest, JobRunRepositoryPostgresTest and actual preparation consume it; immutable/scoped record coverage as recorded in the DAG-02 matrix | PASS                                                        |
| DAG-02 inactive planner/scaffolding disposition and unchanged startup/dispatcher                              | Existing caller inventory, DispatchPlannerTest/BacklogSnapshotServiceTest, two real startup cases, scheduler/outbox/guard/PostgreSQL regressions; no runtime planner caller                                  | PASS                                                        |
| DAG-03.a one typed definition-edge authority with seed parity and strategy isolation                          | Five typed declaration/parity cases, resolver consumers and startup/reseed; StaticDefinitionDependencies 100% / 100%                                                                                         | PASS                                                        |
| DAG-03.b durable run identity, typed effective scopes, immutable path/predecessors and restart reconstruction | V12, FrozenJobRunPathTest (4), JobRunRepositoryPostgresTest (12), real JPA startup; repository 98.77% / 89.29%, frozen path 96.97% / 100%                                                                    | PASS                                                        |
| DAG-03 retained definitions, reviewed cron/entry inventory and dependency-first complete preparation          | All 32 cron identities retained under the approved DAG-03.d staging boundary; real preparation/order/joins/all-producer tests; no unsupported descendants                                                    | PASS; activation/cron reduction belongs after DAG-04 safety |
| DAG-03.d approved manual withdrawal and forward-only audit removal                                            | HTTP 401/410/no-intent/read regressions; fresh startup and V11→V13→V14 isolated upgrade retain JobRun/execution/outbox while dropping audit; old migrations unchanged                                        | PASS; no retained-environment rollout claim                 |
| DAG-03 compatible FIFO/guard/claim/retry/fencing and disabled new route                                       | Scheduler/dependency/dispatcher regressions, populated serialized outbox root/child candidate tests, claim ownership/release tests; outbox service 99.37% / 91.30%, JobService 95.12% / 88.76%               | PASS; preparation-enabled=false                             |
| DAG-03 transaction/retry/restart/races/rollback/zero-child/failure safety                                     | 29 real PostgreSQL preparation cases, 12 persistence cases, work-context/claim/status tests and V13 SQL case matrix; preparation service 99.35% / 91.67%                                                     | PASS                                                        |

The detailed separate DAG-02 and DAG-03 feature/source/test matrices, per-class/method
counters and SQL/UI instrumentation limits remain in the handoff sections below and
[renewed reconciliation](#dag-02dag-03-coverage-and-documentation-reconciliation--2026-10-23).
Graph impact was refreshed for 12 implemented source surfaces: 90 direct nodes,
55 impacted, 23 additional files, 283 unresolved call sites and truncation.
The recorded cross-service matrix, actual source boundaries and executed tests
resolve this limitation; bounded graph results are not proof of no impact.
Platform/persistence/configuration and Console are covered explicitly; unchanged
Analyzer/Ingestor transport, Query Service reads, shared contracts/libraries and
dataset/storage/READY/lineage contracts retain their no-impact reasons.

This completion follows the existing DAG-03.d decision to retain all cron entries
until DAG-04, not a newly weakened acceptance requirement. The checklist below makes
that already-approved staging boundary explicit. Internal MANUAL compatibility
is not operator triggering; runtime preparation currently supports GLOBAL/VN,
while persisted typed scopes reserve future supported mappings.

### Remaining work and reasons

| Owner / state                             | Remaining deliverable                                                                                                                                                                                                                                                          | Why it remains                                                                                                                                                                                                 |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DAG-04 — pending                          | Bounded PostgreSQL JobRun/step execution snapshots; closed-membership/all-predecessor-SUCCESS barriers and joins; quotas/fairness; scoped candidate reads; admission/claim revalidation; guarded/fenced retry/ack, safe fallback, legacy compatibility and TD-014 safety proof | Current planner/projection is inactive legacy scaffolding. FIFO enqueue and PUBLISHED do not prove worker completion. Targeted SQL/concurrency/restart/scope-isolation evidence is required before activation. |
| DAG-05 — pending, depends on DAG-04       | Versioned read-only diagnostics and bounded EXPLAIN plans; measured latency/buffers/DB calls/Hikari/throughput with environment/window/baseline; bounded metric dictionary                                                                                                     | No final integrated DAG-04 path exists to measure. Necessary DAG-04 safety/query correctness cannot be postponed to DAG-05.                                                                                    |
| DAG-06 — pending, depends on DAG-05       | Bounded run/path/step progress and UNKNOWN/completeness/read-model contract or fixtures; approved API only when needed; OPS handoff                                                                                                                                            | Requires accepted runtime semantics and measured DAG-05 evidence. OPS owns UI; actual worker processing must not be inferred from preparation-time RUNNING.                                                    |
| DAG-04 activation / entry-target decision | Review terminal entries and standalone needs, prevent conflicting shared upstream work, then consider enabling preparation and reducing cron                                                                                                                                   | With preparation disabled, removing upstream cron can remove the only execution path. DAG-03's inventory does not authorize the owner decision or unsafe activation.                                           |
| Retained-environment rollout              | Stop old readers before V14, preserve any required audit backup, apply migration in the deployment workflow and verify rollback/recovery                                                                                                                                       | Disposable PostgreSQL evidence is not deployment evidence; V14 audit loss cannot be reversed by application rollback alone. No rollout is authorized here.                                                     |

DAG-04 readiness was evaluated: DAG-03 is completed, execution is autonomous, no owner
decision flag is set, and objective acceptance/commands exist. It remains
`pending` because isolation from other `verification_pending` apps/core ownership
(CORE-06, NOTIF-01/NOTIF-02/NOTIF-05, INTRA-01) is not yet recorded for the concrete DAG-04 implementation
scope. Reconcile those paths before autonomous selection; this is a scheduling
boundary, not a missing DAG-02/DAG-03 acceptance gate. DAG-05/DAG-06 remain dependency-incomplete.

Operator triggering/audit (TD-017), general backfill rollout (BFL), narrowed
symbol producer activation and speculative runtime caches remain separately
gated/deferred. They are not new mandatory DAG increments or grounds to enable
unsupported behavior. No `owner_verified` attestation, commit, push, deployment
or whole-DAG completion is recorded.

Documentation review disposition: current registry/roadmap/diagram, DAG,
system overview, execution flow and root release notes are updated. Architecture
and ADR ownership, Kafka/data-lake/database/deployment, development/service/index
docs and agent guidance were reviewed; no other update is needed because source,
schema, wire, defaults, rollout instructions, navigation and policies are unchanged.
Historical evidence/status paragraphs remain dated history, not current blockers.

## Historical Source Baseline and Gaps (pre-2026-10-15)

The following baseline/gap inventory records the initial 2026-10-08 design. Current source and story boundaries are described by the canonical 2026-10-15 sequence and DAG-02 handoff below; the 2026-10-13 cohort revision is historical. Do not interpret initial missing-topology claims as current implementation absence.

Source inspection and code-review-graph analysis establish the following planning baseline. Source presence is not implementation or verification evidence for DAG.

| Area                       | Reusable source capability                                                                                                                                                                                                                                                                                                                                    | Gap owned by this epic                                                                                                                                        |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dependency declarations    | [`JobDefinitionConfig`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/constants/JobDefinitionConfig.java) already seeds `dependsOnJobs`, `dependsOnDatasets`, and produced datasets.                                                                                                                                                   | No shared typed topology boundary, stable logical node mapping, validation report, deterministic traversal, or topology export exists.                        |
| Job readiness              | [`PlatformDependencyRegistry`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies/PlatformDependencyRegistry.java) adapts [`JobDependencyGuard`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/dependencies/JobDependencyGuard.java) into READY/WAITING/BLOCKED decisions with approved input versions. | Planner integration must preserve this boundary and must not reproduce manifest, exact-version, or dependency-mode evaluation.                                |
| Candidate loading          | [`SchedulerOutboxService.findCandidates()`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/services/SchedulerOutboxService.java) loads bounded candidate IDs and materializes execution/work identity.                                                                                                                                  | There is no node/scope backlog projection or selected-scope candidate query. Current loading parses payloads before planning.                                 |
| Candidate order            | [`SchedulerOutboxRepositoryImpl.findPendingCandidateIds()`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/repositories/SchedulerOutboxRepositoryImpl.java) selects eligible unclaimed PENDING rows FIFO by availability/creation/ID.                                                                                                   | No pending/dispatchable/in-flight snapshot grouped by topology node and scope, no top-down selection, and no quota result.                                    |
| Dispatch safety            | [`SchedulerOutboxDispatcher.dispatchBatch()`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/SchedulerOutboxDispatcher.java) over-fetches, invokes the registry, claims READY rows atomically, and preserves publish retry fencing.                                                                                                     | The planner is not integrated before candidate fetch. Integration must retain all guard and claim semantics and provide a safe fallback to current selection. |
| Stable definition identity | [`JobDefinition`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/entities/JobDefinition.java) has a UUID plus source/type/cron uniqueness, while several definitions can share one `JobType`.                                                                                                                                           | DAG-01 must freeze a stable static logical node identity and deterministic definition mapping without introducing the deferred persisted graph migration.     |

The graph impact radius is Platform-centered: dispatcher, outbox service/repository, dependency registry/guard, job-definition seeding, producers, job service, blocked-job compatibility, PostgreSQL scheduler tests, configuration, and operations are directly or transitively relevant. Analyzer, Ingestor, Query Service, Console, shared transport contracts, dataset writers, manifests, and storage paths have no runtime change in this epic unless a later story explicitly changes a contract; their no-impact boundaries must still be reconciled during verification.

## Historical Legacy Readiness and Disposition Review (pre-2026-10-15)

Reviewed on 2026-10-08 against CORE, GUARD, GPR, and OBX; TD-005, TD-007, and TD-012; current Platform scheduler/dependency source; database migrations; and code-review-graph relationships. This is a planning classification, not executed verification and not a status promotion.

Classification meanings:

- **MUST COMPLETE** — a canonical dependency or safety contract that must close before the named DAG story can activate;
- **PENDING EVIDENCE** — source exists, but required impact/coverage/runtime evidence is incomplete;
- **MISSING IN DAG SCOPE** — behavior does not exist and is intentionally delivered by a DAG story rather than treated as prior debt;
- **TECHNICAL DEBT / MOVE ON** — useful or corrective follow-up that is not required for the bounded DAG path when the stated guardrail is preserved.

| Legacy plan or source concern                                                             | Current evidence                                                                                                                                                                                                | Classification                                                                     | DAG gate                                                            | Disposition                                                                                                                                                 |
| ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GUARD-02 dependency policy/enforcement foundation                                         | Canonically `completed`; static dependency declarations and manifest guard exist.                                                                                                                               | MUST COMPLETE — already satisfied                                                  | DAG-01                                                              | No further GUARD implementation prerequisite. Preserve GUARD-02 semantics.                                                                                  |
| GUARD-03 dependency-aware outbox dispatch                                                 | Source and focused tests are present, but the old increment is superseded because DAG-03 will materially change the dispatcher path. Its unclosed evidence is retained in TD-014.                               | TECHNICAL DEBT / SAFETY TRANSFER                                                   | No separate gate                                                    | Reuse the source as baseline; prove all transferred safety invariants against final DAG-03 behavior rather than completing the old path first.              |
| Stable logical node identity and unambiguous definition mapping                           | `JobDefinition` has UUID plus source/type/cron uniqueness; multiple definitions can share one `JobType`; no static node-key abstraction exists.                                                                 | MISSING IN DAG SCOPE                                                               | DAG-01 acceptance                                                   | Implement in DAG-01. Stop if mapping requires persisted identity or a product decision.                                                                     |
| One shared topology declaration, validation, traversal, and export                        | `dependsOnJobs` is seeded as untyped config/traceability metadata; no typed topology owner or validation exists.                                                                                                | MISSING IN DAG SCOPE                                                               | DAG-01 acceptance                                                   | Implement in DAG-01, preserving dataset readiness as a separate guard concern.                                                                              |
| Backlog snapshot and node/scope/quota planner                                             | Current repository performs bounded FIFO candidate selection and payload materialization; no grouped snapshot or planner exists.                                                                                | MISSING IN DAG SCOPE                                                               | DAG-02 after DAG-01                                                 | Implement in DAG-02 without activating runtime dispatch.                                                                                                    |
| Scoped candidate query and planner fallback                                               | Current dispatcher over-fetches FIFO candidates, evaluates the registry, and atomically claims READY rows.                                                                                                      | MISSING IN DAG SCOPE                                                               | DAG-03                                                              | Implement after DAG-02 and prove the transferred TD-014 safety contract on the final path. Preserve FIFO fallback.                                          |
| Legacy `blocked_jobs` table and `BlockedJobTracker`                                       | V7 table/entity/service exist, but current `JobScheduler` no longer calls the tracker and graph analysis found no caller of the tracker class; scheduler-outbox WAITING/BLOCKED now owns active dispatch state. | TECHNICAL DEBT / MOVE ON                                                           | None for DAG-01/DAG-02; no runtime dependency for DAG-03            | Do not integrate it into topology/planning. Track non-destructive decommission/schema-retention review separately; never delete audit state as part of DAG. |
| Missing `PARTITION_MATCH`, `SUPPORTED_SCHEMA_VERSION`, and `MAX_FRESHNESS_LAG` evaluators | Enum/config parameter support exists, but no evaluator is registered; unsupported configured conditions fail closed as dependency errors. Current explicit GUARD-02 enforced path uses EXISTS/READY.            | TECHNICAL DEBT / MOVE ON unless a selected active job requires one                 | None for current DAG scope                                          | Keep out of DAG. Promote a bounded guard-contract story only before enabling a declaration that uses one of these conditions.                               |
| Async dependency evaluation lifecycle/admission                                           | Virtual-thread parallel evaluation source exists; executor shutdown, downstream admission bounds, and representative load evidence remain open in TD-007.                                                       | TECHNICAL DEBT / MOVE ON for DAG-01/DAG-02; operational activation risk for DAG-03 | Reassess before DAG-03 load/activation evidence                     | Keep TD-007 separate. Planner must not increase guard concurrency or claim a capacity improvement.                                                          |
| Empty-output versus execution-success semantics                                           | TD-005 confirms execution SUCCESS does not prove dataset completeness; guard readiness remains manifest/version based.                                                                                          | TECHNICAL DEBT / MOVE ON                                                           | None if planner never interprets SUCCESS/backlog emptiness as READY | Preserve the explicit rule that topology position, empty backlog, and execution SUCCESS are not data-readiness evidence.                                    |
| CORE-06 canonical sector writer evidence                                                  | `verification_pending`, but it does not provide scheduler topology identity, candidate selection, or claim safety and is not a DAG dependency.                                                                  | TECHNICAL DEBT / MOVE ON relative to DAG                                           | None                                                                | Retain its independent evidence queue; do not couple DAG delivery to sector-writer completion.                                                              |
| Persisted topology and BFL graph migration                                                | Proposed and unscheduled; DAG-01 intentionally owns static topology only.                                                                                                                                       | TECHNICAL DEBT / MOVE ON                                                           | None                                                                | Keep deferred. If promoted later, require parity and one-authority cutover behind the DAG topology boundary.                                                |
| Provider-aware policy, adaptive quotas, and advanced fairness                             | No approved requirement or measured need for DAG baseline.                                                                                                                                                      | TECHNICAL DEBT / MOVE ON                                                           | None                                                                | Keep deferred under TD-012/DAG deferred scope. Baseline deterministic bounded allocation remains sufficient.                                                |

### Historical move-on decision — 2026-10-13 (superseded)

- **DAG-01 is completed** after its approved local Platform test/coverage/build gate, attributable coverage reconciliation, and owner attestation. GUARD-02 is completed and no unresolved old-plan item is a canonical dependency.
- **DAG-02 is verification_pending** with execution-centered cohort reimplementation required by the 2026-10-13 owner decision; earlier checks and attestation apply only to historical source. Freeze authoritative group/date/run correlation and membership closure before implementing the revised projection and planner. The planner remains inactive.
- **DAG-03 is pending** until corrected DAG-02 passes renewed verification. It owns the final integrated dependency-aware dispatcher proof. TD-014 safety invariants are mandatory acceptance, while a separate GUARD-03 completion is not required. Re-evaluate TD-007 only if measured integration/load evidence makes it relevant.
- Moving residual work to technical debt means retaining explicit activation triggers and safety boundaries; it does not mean marking the work complete, deleting legacy state, or weakening DAG/GUARD acceptance criteria.

## Historical Architecture and Responsibility Boundaries (pre-2026-10-15)

```mermaid
flowchart TD
    Definition[Static dependency declarations] --> Topology[Shared static topology]
    Topology --> Backfill[BFL dependency and backfill trace]
    Topology --> Planner[DispatchPlanner]
    Executions[Executions and persisted parent membership] --> Snapshot[Execution cohort summary and outbox eligibility]
    Snapshot --> Planner
    Planner --> Selection[Node scope quota selections]
    Selection --> Query[Scoped candidate query]
    Query --> Registry[DependencyRegistry]
    Inputs[Manifest and exact version evidence] --> Guard[DependencyGuard]
    Registry --> Guard
    Guard --> Decision[READY WAITING BLOCKED]
    Decision --> Dispatcher[SchedulerOutboxDispatcher]
    Dispatcher --> Claim[Atomic claim and fencing]
    Claim --> Publish[Kafka publish and fenced outcome]
```

| Component                            | Owns                                                                                                                      | Must not own                                                                                       |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Static topology                      | Stable node identity, directed edges, definition mapping, roots, deterministic traversal, validation, diagnostics/export. | Runtime backlog, manifest readiness, claim state, provider quotas, persisted dependency authority. |
| DispatchPlanner                      | Selection of node/scope/quota from one bounded snapshot using top-down traversal and baseline bounded allocation.         | Dependency readiness, upstream enqueue, payload parsing, SQL construction, claims, publication.    |
| DependencyRegistry / DependencyGuard | Required input scope, dependency mode, manifest readiness, exact `dataVersion`, READY/WAITING/BLOCKED decision.           | Cross-node priority, dispatch quota, backlog fairness.                                             |
| SchedulerOutboxDispatcher            | Orchestration of plan, scoped candidate fetch, guard decision, atomic claim, publish, and fenced outcome.                 | Duplicate topology or manifest policy.                                                             |
| Repository/service                   | Parameterized snapshot and candidate projections plus existing atomic state transitions.                                  | Scheduling policy or raw-SQL output from the planner.                                              |

An empty upstream outbox backlog is neither execution-completion nor readiness evidence. A selected candidate can still be WAITING or BLOCKED. Snapshot values are advisory; the atomic claim must revalidate status, availability, lease, and fence identity. Parent relationships identify fan-out membership within a job step, not dependency edges across job steps. Match upstream and downstream parents through explicit cohort identity and the static topology, never by assuming their parent IDs are equal.

## Canonical revised delivery sequence — 2026-10-15

**This section supersedes the earlier 2026-10-13 and prior DAG-02/DAG-03 target scopes and acceptance language elsewhere in this file. Historical verification remains historical evidence, not the current implementation target.** The new architecture is **target-driven JobRun → static-DAG preparation → existing durable outbox → JobRun-aware publish admission**. The goal is not to implement a general workflow engine.

The following table records the original 2026-10-15 scope decision; its pending
statuses are historical. Current status is in the registry and completion sections
above. Former DAG-06 is now superseded into consolidated DAG-05; DAG-07 retains its number.

| Story                                                   | Status        | Independently deployable output                                                                                                          | Runtime boundary                                                                          |
| ------------------------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| **DAG-01** — Static topology                            | `completed`   | Existing validated immutable static DAG                                                                                                  | No dispatcher activation                                                                  |
| **DAG-02** — Static DAG dispatcher contract and handoff | `completed`   | Definitive topology-to-dispatch contracts, traversal/ancestor closure, mapping, validation, tests and handoff for DAG-03                 | **No JobRun schema, outbox changes, runtime activation or dashboard SQL requirement**     |
| **DAG-03** — Unified JobRun + target DAG preparation    | `completed`   | Durable `job_runs` and DAG path/membership; prepare dependencies then target, enqueue messages in stable dependency-first order          | Existing FIFO outbox + existing DependencyRegistry guard/claims/publish behavior retained |
| **DAG-04** — JobRun-aware outbox planner and admission  | `in_progress` | Bounded execution-centered JobRun snapshot; cohort barriers, quota/fairness, scoped candidate reads and atomic admission revalidation    | Planner activated with safe FIFO fallback, preserve fencing/retry and full TD-014 proof   |
| **DAG-05** — SQL diagnostics and performance evidence   | `pending`     | Versioned SQL diagnostics, `EXPLAIN (ANALYZE, BUFFERS)`, measured snapshot/claim/dispatch latency and metrics read-projection dictionary | No dashboard UI or new statistics store                                                   |
| **DAG-06** — Operations/read-model handoff              | `pending`     | Stable bounded JobRun/topology read contract and documentation/fixtures for OPS graph-specific view                                      | API/read model only if actually required and approved; OPS still owns dashboard UI        |

Current dependencies are **DAG-01 → DAG-02 → DAG-03 → DAG-04 → DAG-05**; DAG-05 includes former DAG-06, which is superseded. DAG-07 follows DAG-04/DAG-05 without renumbering. Basic OPS operations/stage work remains separately scheduled. No current status is promoted by this documentation decision.

### DAG-02 — Finalize static DAG for dispatch use

Outcome (completed 2026-10-24): a validated, reusable **static topology contract** for consumers including DAG-03 and future backfill, reconciled with DAG-01 graph source and inactive planner scaffolding. It provides deterministic ancestor closure of a target, topological ordering, multiple roots/joins, stable definition mapping and diagnostics. Version-1 `resolveRequiredPath` returns **definition/node path only**, not runtime execution or message claims.

- No new execution-centered cohort completion logic, `job_runs` persistence, Kafka publication, SQL performance baseline or dashboard metrics under DAG-02. Existing unfinished snapshot/planner classes may remain unused, be adapted atomically, or be marked explicitly as **DEPRECATION CANDIDATE** with caller inventory; never break builds or the current dispatcher.
- **Acceptance:** graph traversal/ordering tests, definition mapping with duplicate/missing/cycle detection, independent root paths, startup/build/regression verification, and an DAG-03 integration contract; scheduler/outbox behavior unchanged. DAG-01 historical PASS remains valid, DAG-02's earlier backlog-only PASS does not close this revised story.

#### DAG-02 implementation handoff — 2026-10-15 (locally verified, verification pending)

Owner approved definition-specific seed dependencies, DAG-01 topology validation/order,
explicit caller bindings for multi-definition upstream nodes (one or many selected
definitions), and explicit scope capabilities/mappings. No runtime defaults are approved.

[`RequiredPathResolver`](../../../apps/core/src/main/java/com/omni/platform/modules/scheduler/topology/RequiredPathResolver.java)
is a pure, non-bean internal API. Contract version 1 returns a target plus an immutable
ordered list of definition identities, node keys, effective scopes and direct scoped
predecessors. It reuses DAG-01 validation and deterministic node order, but follows each
selected definition's own seed dependencies, not the union of all definitions at a node.
This prevents a non-confirmed signal target from inheriting confirmed-trend intraday work.
Within a node, definition identity then scope type/key/date determines order.

- Catalog and path are bounded at 1024 definitions/steps, graph at DAG-01's 256 nodes/1024
  edges, depth at 64. Exceeding requested depth/size fails rather than returning a partial
  closure. Shared scoped predecessors deduplicate; longer join paths still enforce depth.
- Missing multi-definition bindings fail `AMBIGUOUS_DEFINITION`; unknown, empty, duplicate
  or wrong-node selections fail `INVALID_BINDING`. Single-definition nodes can resolve
  without a binding. Target identity remains explicit, never expanded to sibling targets.
- Version-1 scope is type (GLOBAL/EXCHANGE/SECTOR/SYMBOL), opaque exact key and businessDate.
  Key syntax is only nonblank/trimmed/length-bounded; the caller owns canonical source
  qualification and producer support evidence. These are not DAG-03 durable RunScope fields.
  Every scoped definition needs an exact capability, and every traversed dependent→upstream
  pair needs an explicit effective-scope mapping, including identity mappings. Missing
  evidence fails `UNSUPPORTED_SCOPE`. No automatic narrowing, widening or producer fan-out
  changes; cross-date mappings are unsupported in v1. Capabilities are trusted approved
  caller declarations, not producer capability discovery or an authorization boundary.
- DAG-03 must resolve the returned stable seed identities to current persisted UUIDs, validate
  approved bindings/capabilities against producers, deduplicate/reuse shared work safely,
  and persist the complete scoped membership with contract version. No execution, SQL,
  READY verdict, claim, transport payload, JobRun persistence or runtime bean is returned.
  No new target-driven route is activated; DAG-04 admission remains separate.

Renewed local verification — 2026-10-16, documentation reconciled 2026-10-17:
HEAD `b50a1063d5aa13ff9eeb976a0dd122d7bc008603` on branch `WIP`, clean worktree
at execution baseline. The owner explicitly approved rerunning all three targets.
The agent executed them through the existing `tools/check_result.py` required manifest;
all returned exit code 0 and the compact conclusion remained PASS (3/3). Clean build
executed 287 tests with zero failures/errors/skips, including all 11 resolver tests.
The matrix below was rechecked against executed XML and per-class JaCoCo counters:
resolver 100% line / 95.83% branch; topology 99.23% / 94.83%; provider 100% / 100%;
definition identity 93.33% / 83.33%; node key 100% / 100%. Nested resolver records
have 100% line coverage and, where applicable, 100% branch coverage. All critical
components exceed the 80% line/branch gate. Compatibility rows are regression evidence,
not implementation of future JobRun, concurrency or runtime admission behavior.

Pre-clean and clean-build reports are preserved under ignored
`.agent/check-results/P14-I2/verification-mHSZ/` and its `clean-build/` subdirectory
(`jacoco/jacocoTestReport.xml`, `test-results/`); `source-binding.json` binds HEAD and
resolver source/test SHA-256 hashes. The directory name is an artifact identifier,
not a timestamp. Known shutdown Hikari/JPA and compiler warnings did not fail the gate.
No new owner attestation, CI, deployment, provider or live-runtime claim is made.
These results supersede the earlier resolver run as the latest local evidence;
backlog-only historical checks/attestation remain historical.

Earlier 2026-10-15 local evidence: `npx nx run platform:test`, `npx nx run platform:coverage`
and `npx nx run platform:build` all PASSED. Test and coverage were rerun after the
focused test repair. The compact conclusion read through `tools/check_result.py` is
`PASS P14-I2 required=3 pass=3 fail=0 unknown=0 missing=0 sources=exit_code`.
Coverage and executed test XML were preserved before the clean build under ignored
`.agent/check-results/P14-I2/coverage-preserved/` (JaCoCo report:
`jacoco/jacocoTestReport.xml`). The resolver suite has 11 tests, zero skips/failures/errors.

| Source / acceptance area                                                                                | Executed focused methods in RequiredPathResolverTest                                                                                                                          | Attributable evidence                                                                                                                     |
| ------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Definition-specific closure and immutable deterministic diamond order, unrelated exclusion              | `usesDefinitionSpecificDependenciesNotNodeUnion`, `resolvesDiamondDependencyFirstWithoutUnrelatedRootAndIsDeterministic`                                                      | PASS; resolver 83 covered / 0 missed lines, 46 covered / 2 missed branches (100% / 95.83%)                                                |
| Multiple roots and join closure                                                                         | `supportsMultipleRootsAtJoin`                                                                                                                                                 | PASS; same resolver counters                                                                                                              |
| Definition selection: ambiguous, empty, duplicate, unknown/wrong bindings and many selected definitions | `requiresExplicitMultipleDefinitionBindingAndAcceptsMany`                                                                                                                     | PASS; same resolver counters                                                                                                              |
| Reused validation: duplicate/missing definitions and cycles                                             | `reusesTopologyValidationForDuplicatesMissingDefinitionsAndCycles`; existing `StaticJobTopologyTest`                                                                          | PASS; StaticJobTopology 129/1 lines, 55/3 branches (99.23% / 94.83%)                                                                      |
| Explicit capabilities, mapped scopes, missing mappings and cross-date rejection                         | `supportsExplicitScopeMappingWithoutImplicitIdentityOrFanout`, `failsClosedOnMissingCapabilityMappingOrDateExpansion`                                                         | PASS; same resolver counters                                                                                                              |
| Catalog, nested record/scope validation and traversal/closure boundaries, including longer join depth   | `rejectsInvalidContractScopeCatalogAndTraversalBoundaries`, `enforcesClosureBoundsRatherThanReturningTruncatedPath`, `longerJoinPathCannotHideDepthOverflowAfterShorterVisit` | PASS; RequiredPath 6/0 lines, 6/0 branches; Scope 7/0 lines, 6/0 branches (all 100%)                                                      |
| Canonical seed strategy isolation                                                                       | `canonicalSignalStrategiesDoNotInheritConfirmedIntradayDependency`                                                                                                            | PASS; provider 43/0 lines, 12/0 branches (100%); JobDefinitionIdentity 14/1 lines, 5/1 branches; TopologyNodeKey 10/0 lines, 2/0 branches |
| Immutable handoff value records                                                                         | Closure/scope/validation methods above                                                                                                                                        | Handoff 9/0, StepKey 4/0, ScopeEdge 4/0, Step 5/0, ScopeType 1/0 lines (100%, no branches)                                                |
| Unchanged startup and scheduler/outbox FIFO/guard/claim/publish compatibility                           | Existing Platform startup/outbox suite in the approved test and clean-build gates                                                                                             | PASS as regression evidence, not new runtime activation or DAG-03/DAG-04 implementation proof                                             |

All changed/directly impacted critical classes meet the default 80% line/branch gate.
Known Hikari shutdown and unchecked/deprecated compiler warnings were nonfailing.
No CI, runtime, deployment, provider or new owner attestation is claimed. The earlier
backlog-only owner attestation/hash remains historical and cannot attest this resolver.

**Historical scaffolding disposition: DEPRECATION CANDIDATE**, not annotated or deleted.
Static source caller inventory: `DispatchPlanner` has constructor/bean wiring and focused
`DispatchPlannerTest` callers, but no scheduler/dispatcher invocation. `BacklogSnapshotService`
has constructor/bean wiring and `BacklogSnapshotServiceTest` callers; its `capture` path
alone calls `SchedulerOutboxRepositoryCustom.findBacklogGroups`, implemented by
`SchedulerOutboxRepositoryImpl` and directly exercised by
`JobDefinitionClaimRepositoryPostgresTest`. `DispatchScope`, `BacklogCounts`,
`BacklogSnapshot`, `DispatchPlan` and `SchedulerBacklogGroup` support these historical
classes and `PlanningContractsTest`; they are not replacements for the new path contract.
Removal/adaptation gate: DAG-04 defines the JobRun-backed replacement, re-inventory callers
including Spring wiring and repository interface/implementation, change tests atomically,
and obtain approved startup/build/regression evidence. No compatibility adapter or
`@Deprecated` migration is needed now because no existing API is being replaced/removed.

DAG-02-specific cross-service reconciliation against the documentation index, system overview,
execution flow, ADR 007, Kafka/data-lake/database, deployment and ownership references:

| Surface                      | Revised DAG-02 impact / explicit no-impact reason                                                                                                                                                                                                                                                                                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Platform                     | Additive pure topology resolver and focused tests only; DAG-01 source and enabled scheduler, manual, producer, guard and outbox paths untouched. Graph pre-analysis of topology/provider/historical planner found BacklogSnapshotService within two hops, with truncation and 47 unresolved sites; static caller inspection supplements it, not proof from graph bounds.                   |
| Analyzer / Ingestor          | No worker, producer payload, Kafka handler, dataset writer or concurrency change; no runtime scope capability is asserted.                                                                                                                                                                                                                                                                 |
| Query Service / Console      | No endpoint, SQL read model, UI or dataset discovery change.                                                                                                                                                                                                                                                                                                                               |
| Shared contracts / libraries | No protobuf/generated artifacts, Kafka schemas/topics, py-common or cross-service API change; new Java API is scheduler-local and has no runtime callers.                                                                                                                                                                                                                                  |
| Persistence / storage        | No migration, JobRun, query, index, outbox/history mutation, path ownership, Parquet/manifest, READY-last or exact-lineage change. Existing guards retain all readiness authority.                                                                                                                                                                                                         |
| Configuration                | No environment/property/deployment setting or default bindings/capabilities added.                                                                                                                                                                                                                                                                                                         |
| Tests                        | New focused resolver tests and previously existing Platform topology/startup/outbox regression were included in the **locally reported PASS** test/coverage/build gates documented above; this supports unchanged source compatibility but does not demonstrate runtime activation, deployment or DAG-03/DAG-04 behavior. Worker contract tests unaffected because transport is unchanged. |
| Operations                   | No activation, watcher, diagnostics SQL, benchmark or capacity claim. Roll back additive resolver without touching runtime or data.                                                                                                                                                                                                                                                        |

Documentation disposition: DAG, increment registry and root release notes record this
source-present evidence. Existing architecture/flow/ownership and index documents already
describe inactive DAG-02 handoff and DAG-03/DAG-04 ownership; no new endpoint, document, ADR decision,
data/deployment/service workflow or repository coding rule requires changes there.
AGENTS.md, CLAUDE.md and .roo guidance retain the existing verification/contract boundaries.
OBX/BFL/OPS and TD-012 retain their established ownership; no schedule is promoted.
There is no execution-log or separate DAG phase file in the current roadmap directory;
this supporting plan and registry are the evidence surfaces, not a newly invented log.

DAG-02 remains `verification_pending`; DAG-03 remains `pending`. Approved local checks and
attributable coverage are now recorded above. No new owner attestation is recorded;
local PASS alone does not promote completion or dependent readiness.

Documentation synchronization — 2026-10-17: the prior INCOMPLETE review is historical.
This revision reconciles current DAG-02/DAG-03/DAG-04 ownership and renewed evidence in this plan,
the increment registry, roadmap summaries/diagram, documentation indexes and release
notes. Historical cohort/backlog sections retain their dated evidence and are explicitly
superseded; they are not new DAG-02 acceptance requirements. Static audit outcome is recorded
below after post-edit graph analysis. No executable documentation checker is authorized
or run, and no new implementation check is claimed by this documentation edit.

Graph freshness limitation from the earlier untracked-file review is historical:
on 2026-10-16 the graph was updated to the HEAD above and indexed the resolver/tests.
Resolver impact analysis found eight changed nodes, no additional nodes within two hops,
and six unresolved call sites. Static caller inspection found only test callers;
reflection/AOP and bounded hops remain limitations, not proof of no cross-service impact.
The cross-service matrix above remains applicable: no worker transport, dataset/storage,
query/UI, persistence, shared configuration or operations activation change.

Documentation-area disposition: architecture, job flow and developer ownership retain
correct inactive-DAG-02 / future-DAG-03/DAG-04 boundaries; no change needed. ADR 007 retains guarded
outbox authority. Kafka/protobuf, data-lake and database references need no update because
DAG-02 changes no messages, manifests, paths, schema, queries or writes. Deployment docs and
service READMEs need no update because no runtime command, endpoint, environment or rollout
changes. AGENTS.md, CLAUDE.md and .roo rules retain the existing verification and contract
policies; no rule change needed. OBX/BFL/OPS and TD-012 retain canonical ownership;
this synchronization changes no scheduling decision. No separate DAG phase or execution-log
file exists; the plan, registry and root release notes remain the evidence surfaces.
Status promotion and owner attestation are outside this documentation-only update;
DAG-02 stays `verification_pending` and DAG-03 stays `pending`.

Static document-consistency audit — 2026-10-17: **CONSISTENT for the bounded DAG-02
synchronization scope**, not a repository-wide audit or increment-completion verdict.
Reviewed the seven edited documents against canonical governance, the DAG-01–DAG-06
registry chain and OPS-01's DAG-04/QUERY-07 dependency, current architecture/job flow/ownership,
and the recorded 2026-10-16 evidence. IDs, statuses and dependencies are unchanged;
current summaries now match the canonical story boundaries. All ten mandatory plan
sections are present, with explicit no-output statements and contract/no-impact
boundaries. The directly changed DAG links, handoff anchor, evidence paths and
canonical documentation references resolve by static path/heading inspection.
Historical test/attestation records remain dated and superseded, not current runtime
or CI proof. No unresolved finding remains in these changed claims; unrelated legacy
plan content and repository-wide links were not exhaustively audited. No executable
checker, test, lint, format or build was run for this documentation-only update.
Post-edit graph change detection covers the seven edited Markdown files; zero changed
code symbols/affected flows describes this documentation diff only, not behavioral
coverage or proof of global safety. Completion/readiness requires a separate status
reconciliation against the recorded acceptance evidence, not a new CI/runtime gate
or mandatory owner attestation inferred from this audit.

### Static dependency ownership cutover — DAG-03 first checkpoint (owner decision 2026-10-16)

**DAG is the canonical owner** of migrating job-to-job dependency declarations out of `JobDefinitionConfig` seed `configJson.dataDependencies.dependsOnJobs` into one source-controlled, typed, **static definition-level dependency declaration**. This is **not** a PostgreSQL persisted edge graph and does **not** create a new generic workflow engine. The existing DAG-01 static topology/provider is reused as the only graph API/authority; do not create a second topology registry competing with it.

- Declare edges against stable `JobDefinitionIdentity` (including distinguishing multiple `SYNC_SIGNALS` strategies), **not merely `JobType`**, nor any particular SYMBOL/SECTOR/GLOBAL scope. Explicit `RunScope` capability/edge mappings remain a separate resolver/run-preparation concern. Do not clone a definition per symbol.
- Retain seed identity, cron, producer parameters, dataset `dependsOnDatasets` / `producesDatasets` metadata, guard inputs, and operational fields; migrate **only job-to-job topology**. A job with no predecessors has an explicit empty dependency set. Keep seed-to-persisted UUID binding stable and deterministic.
- Adapt `StaticJobTopologyProvider` and `RequiredPathResolver` to read **the same single static declaration boundary**, preserving definition-specific ancestor closure, ordering, ambiguity checks, validation, fail-closed scope mapping and DAG-02 contract v1 unless an independently approved contract version bump is necessary. Preserve the verified DAG-02 tests and historical evidence; no current resolver owner attestation has been recorded.
- **Cutover sequence:** (1) inventory every seed and existing runtime/config reader of `dependsOnJobs`; (2) derive a read-only parity table against the current seed graph, including multiple definitions per JobType and confirmed-vs-nonconfirmed signal paths; (3) introduce typed static definition-level edges, change all applicable topology readers, and run startup/test parity with old and new graphs; (4) remove job-edge declarations from the seed config **only after no active runtime consumer depends on them**. Do not silently delete any still-used `dependsOnJobs` dataset/readiness guard metadata; use compatible adapters or an explicit deprecation/removal gate if required.
- The **pre-cutover implementation can be merged as an independently passing checkpoint of DAG-03**, with legacy FIFO scheduler/outbox and dependency guard unchanged. A single activated owner must be established at cutover; parity-only legacy reads are not a second runtime authority. Rollback must restore source declarations and seed config safely, considering `JobDefinitionSeeder` startup upsert behavior.
- **Acceptance:** complete seed/definition/edge parity (including zero-edge nodes, multi-definition nodes, branch joins, sector configuration, symbol scope independence), startup seeding and resolver regression tests, no new persistence graph or schema, no change to runtime jobs/outbox/producer behavior, and documented caller/contract impact. If scope migration cannot pass unchanged runtime safety, keep the old path enabled and do not proceed to JobRun schema/activation.
- **Story order within DAG-03:** checkpoint **DAG-03.a static definition-edge extraction** → **DAG-03.b JobRun schema + frozen scoped path** → **DAG-03.c target-root schedule/manual preparation + dependency-first enqueue** → **DAG-03.d compatible cutover/decommission manual triggers**. These are checkpoints under one registered DAG-03, **not additional roadmap increments**. DAG-02 remains `verification_pending` and its current locally reported PASS evidence is not reclassified.

### DAG-03.a pre-cutover source — 2026-10-17

The owner explicitly requested this bounded checkpoint while DAG-02 remains
`verification_pending`. Initial source delivery was unverified; the 2026-10-18 full
Platform regression below now passes. DAG-03 remains `pending`.
This is not readiness for DAG-03.b, an DAG-02 completion, or evidence that DAG-03.a passed.
Historical DAG-01/DAG-02 verification and attestation do not cover these provider/resolver edits.

`StaticDefinitionDependencies` owns a frozen map from each `JobDefinitionIdentity`
to its allowed predecessor identities, including explicit empty root sets. Its
canonical factory reads seed identities only, never `configJson`; the confirmed
signal strategy is identified by its stable source/type/cron identity. Unrecognized
signal source/cron identities fail closed until explicitly declared; changing cron
is already a definition-identity change and must update parity evidence. Upstream
types expand to the current definition catalog as candidate identities. This does
not select all candidates for execution: ambiguous choices still need explicit DAG-02
bindings and every scoped step still needs caller-supplied capability/edge mapping.
The typed map projects into the existing validated `StaticJobTopology` API, not a
second topology registry. `StaticJobTopologyProvider.definitionDependencies()`
exposes that same declaration for the typed resolver constructor.
Contract v1 output, deterministic ordering and traversal limits remain the target.
Bindings outside a definition's declared predecessor set fail closed.

Pre-cutover parity inventory (baseline exercised by the tests recorded below):

| Definition family                                              | Required predecessor types; all edges stored by definition identity |
| -------------------------------------------------------------- | ------------------------------------------------------------------- |
| SYNC_SYMBOLS; SYNC_METADATA                                    | Explicit empty set                                                  |
| SYNC_STOCK_PRICE (each sector/cron identity)                   | SYNC_SYMBOLS                                                        |
| SYNC_INDICATORS                                                | SYNC_STOCK_PRICE                                                    |
| SYNC_SIGNALS (trend/Ichimoku identities)                       | SYNC_STOCK_PRICE, SYNC_INDICATORS                                   |
| SYNC_SIGNALS (ANALYZER, `0 10 19 * * MON-FRI`, confirmed)      | SYNC_STOCK_PRICE, SYNC_INDICATORS, SYNC_INTRADAY_EOD                |
| EVALUATE_SIGNALS                                               | SYNC_STOCK_PRICE, SYNC_SIGNALS                                      |
| PRECOMPUTE_SYMBOL_FEATURES; SYNC_INTRADAY_EOD                  | SYNC_SYMBOLS, SYNC_STOCK_PRICE                                      |
| PRECOMPUTE_SECTOR_FEATURES                                     | PRECOMPUTE_SYMBOL_FEATURES                                          |
| SECTOR_ROTATION_BACKTEST                                       | PRECOMPUTE_SECTOR_FEATURES, SYNC_STOCK_PRICE                        |
| SECTOR_TRANSITION_ANALYZE; SECTOR_TRANSITION_EVALUATE_OUTCOMES | PRECOMPUTE_SECTOR_FEATURES                                          |

Caller inventory and removal gates:

- Active provider uses the typed factory. Inactive backlog/planner source and its
  tests retain the same `topology()` API; no runtime planner is activated.
- After the owner-requested cleanup, `RequiredPathResolver` accepts only the typed
  declaration. Its old list constructor, the provider list constructor and `declare`
  helper, and `StaticDefinitionDependencies.legacy` were removed after repository
  caller inventory found no active production entry point using them. All test callers
  migrate in the same change. No compatibility facade remains just to serve tests.
- `JsonSeedDependencyFixture` lives only under test source and independently reads
  JSON baseline/custom fixtures into typed declarations. It preserves parity and
  malformed-input regression coverage without a second production graph authority.
- `JobDefinitionConfig` still emits unchanged nested `dataDependencies.dependsOnJobs`
  JSON, and `JobDefinitionSeeder` still upserts unchanged config. Keep it until
  verification and all consumer-removal gates pass. No seed/cron/UUID identity,
  dataset metadata, producer parameters or scheduling fields are removed.
- `JobOperationsCatalogService.dependencies()` reads a top-level legacy
  `dependsOnJobs`; canonical seeds use the nested form. Its current behavior is
  retained here. Before JSON removal, reconcile nested/top-level/custom-row catalog
  compatibility with the typed authority and preserve the public DTO; do not silently
  remove that reader or treat its current display as parity proof.
- Dataset guard metadata, scheduler, outbox, manual trigger and producers are not
  edited. Before any final JSON removal, repeat the reader inventory beyond this
  bounded source search and execute the consumer/startup regressions.

Impact/source/test matrix (the listed Platform tests execute in the 2026-10-18
full-suite regression recorded below; build and full checkpoint acceptance remain open):

| Impacted source / criterion                                                                                                                   | Tests / evidence required                                                                                                             |
| --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| StaticDefinitionDependencies: full seed/edge parity, immutable roots, multiple definitions, validation and bounds                             | StaticDefinitionDependenciesTest; malformed JSON compatibility in StaticJobTopologyTest                                               |
| StaticJobTopologyProvider: canonical declaration, unchanged node graph/export and startup                                                     | StaticDefinitionDependenciesTest, StaticJobTopologyTest, PlatformStartupPostgresTest                                                  |
| RequiredPathResolver: all target paths and four explicitly supported test scopes, strategy isolation, joins, bindings and fail-closed support | StaticDefinitionDependenciesTest, RequiredPathResolverTest                                                                            |
| JobDefinitionConfig and seed identity/config/cron preservation                                                                                | JobDefinitionConfigTest, JobDefinitionSeederTest, PlatformStartupPostgresTest; unchanged seed JSON and canonical factory independence |
| Inactive planner/backlog callers                                                                                                              | DispatchPlannerTest, BacklogSnapshotServiceTest                                                                                       |
| Catalog/manual/scheduler/outbox compatibility                                                                                                 | Existing Platform catalog/manual/outbox regression suite; production behavior left unchanged                                          |

Critical changed/directly impacted classes still require independently attributable
80% line and 80% branch coverage; neither the new test files nor old DAG-02 coverage
prove this checkpoint. Required gate from workspace root:
`nx run platform:test`, `nx run platform:coverage`, `nx run platform:build`.
Record executed checks through `tools/check_result.py`. The full test target now
passes and produces JaCoCo output; the separate coverage/build gate and complete
checkpoint acceptance have not been closed by this source update.

Checkpoint blast-radius reconciliation:

- **Platform:** topology declaration/provider and typed resolver directly change; seed source Javadoc changes only. Catalog, producers,
  seeder, FIFO dispatcher, guard/claims/retries/publish and manual API are retained.
  Graph analysis before edits reported 11 additional impacted files with truncated
  edges and 89 unresolved call sites: this is bounded analysis, not complete coverage.
- **Analyzer/Ingestor:** unchanged Kafka payloads, handlers, producer work parameters
  and concurrency; no worker activation or transport change.
- **Query Service:** no scheduler topology owner, API, cache or query change.
- **Console:** no UI/DTO change; legacy catalog summary is retained pending its
  explicit removal gate. No graph UI is introduced.
- **Shared contracts/libraries:** no protobuf/generated output, py-common, topics or
  shared configuration change. Java additions are Platform-local internal APIs.
- **Persistence:** no schema/migration, JobRun table, SQL graph or persisted-row
  update. Seed config content is retained, so startup upsert input stays unchanged.
- **Configuration:** no environment/property, cron, provider, credentials, storage
  path or dataset-owner change; legacy JSON kept during this checkpoint.
- **Tests:** new parity/path/scope/validation cases plus existing Platform startup,
  seeding, inactive planner, catalog/manual/outbox regressions; execution pending.
- **Operations:** startup constructs the typed provider; rollback restores the old
  provider/resolver source. Retained seed JSON permits that rollback without a data
  migration. No readiness/lineage authority, claim policy, deployment topology or
  target-driven execution changes.

Documentation disposition for this checkpoint:

- Updated registry/roadmap, this plan, ReleaseNotes, architecture, execution flow,
  developer ownership, Platform README and docs index description. DAG-02/DAG-03 status and
  acceptance criteria are not promoted or weakened.
- Reviewed ADR-007: no update; its durable outbox, guard, claim/fencing and attempt
  rules are preserved. No new architecture decision beyond the approved DAG-03.a scope.
- Reviewed Kafka/data-lake/database docs: no update; no transport, manifests,
  READY-last/version lineage, storage, schema, SQL or seed-config shape change.
- Reviewed deployment docs: no update; no command/environment/resource changes.
- Reviewed OBX/BFL/OPS and TD-012/014: no runtime scope or scheduling change;
  corrected docs/README backfill wording to current BFL hold/reuse boundaries.
- Reviewed docs/INDEX: existing DAG/flow/developer/service links suffice; no
  new documentation file or ID. No execution-log file exists; ReleaseNotes and the
  canonical registry carry the bounded source evidence.
- Reviewed AGENTS.md, CLAUDE.md and .roo/rules: no update; they already require one
  topology owner, preservation of readiness/fencing, doc sync and approved checks.
  Scheduler implementation details remain in the linked canonical docs.

Static documentation-consistency review for the edited DAG-03.a scope: **CONSISTENT**.
The DAG registry status/dependency chain, required plan sections, revised ownership,
new checkpoint links/heading, contract declarations and bounded evidence wording
were inspected with reads/searches/path existence checks. The earlier ReleaseNotes
DAG-03/DAG-04 owner mismatch and backfill-index prerequisite wording are corrected; historical
entries remain historical. This is a bounded document audit, not a repository-wide
dependency/link audit or executable validation.

Post-edit graph refresh/change detection was performed. Incremental refresh indexed
the modified tracked source but did not list the new untracked declaration/test
files; those files were reviewed directly. Graph test-gap output is a follow-up
pointer, not executed-test or coverage evidence. The new files are intentionally
unstaged, so no complete graph-index coverage is claimed. Runtime activation,
remaining checkpoint gates, JSON removal and DAG-03 completion remain unresolved.

### DAG-03.a Testcontainers startup regression — 2026-10-18

Owner requested a PostgreSQL Testcontainers startup integration test.
[`PlatformStartupPostgresTest`](../../../apps/core/src/test/java/com/omni/platform/PlatformStartupPostgresTest.java)
passed its owner-approved focused local run on 2026-10-18. It boots the actual `PlatformApplication` with an
embedded HTTP server on a random loopback port, PostgreSQL 16 in an ephemeral Docker
container, real Flyway migrations and job/sector seeding. It closes the first context
and boots a second context against the same database. Assertions cover HTTP readiness,
applied/pending migration state, all persisted seed identities/config, independent
JSON-to-typed predecessor parity, stable UUIDs and nextRun, restored seed-owned fields,
and preservation of activity/claim fields after restart. Docker absence fails the test;
there is no disabled-without-Docker skip or dependency on the developer's database.

Test-only isolation removes the explicit scheduled-annotation processor before bean
initialization, disables the custom Kafka factory's listener auto-startup, and disables
MinIO validation and Telegram delivery. It asserts registered listeners are stopped
and execution/outbox tables remain empty. A test-component exclusion filter prevents
other test configurations from entering the programmatic application scan. Both
contexts, the HTTP client and the container have lifecycle cleanup; readiness requests
have timeouts and the test method has a 180-second timeout.

No production source/configuration, migrations, dependencies, Dockerfile, Compose or
Nx targets change in this follow-up. The test joins the existing Platform test/build
suite. The owner-approved focused command executed from workspace root was
`nx run platform:test --args="--tests com.omni.platform.PlatformStartupPostgresTest"`.
Executed through `tools/check_result.py` under the separate narrow verification ID
`P14-I3a-startup-20261018`: **PASS required=1 pass=1 fail=0 unknown=0 missing=0
sources=exit_code**. JUnit XML records **1 test, 0 failures, 0 errors, 0 skipped**;
the test body took 17.528 seconds. Artifacts are under ignored
`.agent/check-results/P14-I3a-startup-20261018/` and
`apps/core/build/test-results/test/TEST-com.omni.platform.PlatformStartupPostgresTest.xml`.
An initial attempt failed before compilation because the default `C:\.gradle` cache
was not writable and Nx Cloud could not connect. The successful rerun used the
existing user Gradle cache and `NX_NO_CLOUD=true`; no source repair was necessary.
Deprecated/unchecked compile warnings were nonfailing. Gradle generated a JaCoCo
report as a dependency of the approved target, but no full attributable coverage
threshold or complete DAG-03.a test/coverage/build gate is claimed. Startup
with isolated outbound adapters does not prove live Kafka/MinIO/provider behavior,
Docker image packaging, scheduler execution safety or attributable coverage.

Blast radius: Platform tests and their documentation only. PlatformApplication,
provider and seeder are exercised unchanged by this follow-up; graph impact analysis
on these entry points found two additional files (inactive planner/backlog) and 22
unresolved call sites. The new untracked test requires direct static inspection;
graph completeness is not claimed. Analyzer, Ingestor, Query Service, Console,
shared contracts/libraries, production persistence/configuration and operations have
no changes because all lifecycle overrides and PostgreSQL data are test-local.

Documentation disposition: this plan, registry, ReleaseNotes and Platform test
instructions updated; roadmap ordering and DAG-02/DAG-03 statuses unchanged. Architecture,
ADR-007, flow, Kafka/data-lake/database, deployment, development/index and agent
guidance keep their existing contracts and require no additional edit for this
test-only follow-up. Static consistency review is bounded to the new test reference,
valid existing Nx target, evidence wording and unchanged status/dependency boundary;
the focused startup evidence is passing, while the full DAG-03.a gate remains unresolved.
No DAG-02/DAG-03 status, owner attestation, CI, deployment or live-provider claim is promoted.

### Unused compatibility adapter cleanup — 2026-10-18

Owner requested cleanup of all five repository `@Deprecated` declarations found in
Platform source. The four topology JSON/list adapters were used only by tests and
each other, not active production entry points; they are removed rather than retained
as production compatibility scaffolding. `RequiredPathResolver` accepts the typed
declaration only. `JsonSeedDependencyFixture` in test source retains independent JSON
baseline and malformed-fixture checks, and all resolver/parity tests use typed input.
The obsolete 11-argument Telegram properties constructor is also removed; its three
test callers now explicitly pass the same `null` rateLimit that the adapter supplied.
The existing 12-argument caller and canonical Spring constructor binding are unchanged.

This is an intentional source-level removal of internal Java constructors/helpers,
authorized by the owner after repository caller inventory. No external Java API
consumer is known or claimed verified. Public HTTP, Kafka/protobuf, manifests,
dataset ownership/paths, database migrations, seed JSON, cron, environment properties,
FIFO/guard/claim/retry/publish and Telegram rate-limit behavior are unchanged.
Seed JSON is retained for the separate catalog/config consumer-removal gate.

Blast radius reconciliation: Platform topology and notification configuration plus
their test callers change directly. Inactive planner/backlog callers retain the
same topology API; notification dispatcher/consumer/service use unchanged record
accessors and canonical binding. Graph analysis reported seven additional impacted
files, truncated edges and 84 unresolved call sites; direct source searches reconcile
the removed constructor/helper callers rather than treating that graph as exhaustive.
Analyzer, Ingestor, Query Service, Console and shared contracts/libraries have no
change because no transport/HTTP/DTO/storage shape is modified. Persistence,
configuration and operational dispatch retain the same inputs and behavior.

Validation scope: the previously approved focused startup test passed again under
the separate ID `P14-I3a-cleanup-20261018`: **required=1 pass=1 fail=0 unknown=0
missing=0 sources=exit_code**. JUnit XML records **1 test, 0 failures/errors/skips**
and 22.81 seconds for the test body. Artifacts are under ignored
`.agent/check-results/P14-I3a-cleanup-20261018/`. That run compiles the migrated topology and
Telegram test callers but does not execute their unit tests. Full Platform unit/
coverage/build verification remains pending command approval; no DAG-02/DAG-03 promotion,
owner attestation, CI, deployment or provider verification is implied. The previous
startup PASS remains evidence for the source before this cleanup, not a substitute
for the new result.

Owner-requested affected unit run then passed on 2026-10-18 through
`P14-I3a-unit-20261018`: **required=1 pass=1 fail=0 unknown=0 missing=0
sources=exit_code**. JUnit XML confirms **109 tests in 13 classes, zero failures,
errors or skips**; Gradle completed in 16 seconds. The exact Nx target was
`platform:test`, filtered to topology and planning packages, JobDefinitionConfigTest,
JobDefinitionSeederTest, Telegram test classes, SignalChangedNotificationConsumerTest
and NotificationOutboxDispatcherTest. This executes the migrated unit callers and
parity/validation/scope branches rather than merely compiling them. No source repair
was necessary. Logs plus copied JUnit XML and a compact unit-results summary are
preserved under ignored `.agent/check-results/P14-I3a-unit-20261018/`.
The approved target generated JaCoCo output, but attributable line/branch thresholds
and the full Platform regression/coverage/build gate have not been verified. This
bounded unit PASS does not promote DAG-02/DAG-03, CI, deployment or provider evidence.

Documentation disposition: caller inventory, this plan, canonical registry, root
release notes, roadmap summary, execution flow, architecture and Platform README
are reconciled. Existing ADR/notification plan/Kafka/data-lake/database/deployment/
developer/index guidance needs no further change because the runtime contracts and
documentation file inventory remain stable. No new generic deprecation policy is
introduced by this cleanup. Static review checks zero remaining source annotations,
no references to removed production helpers, typed constructor use, and consistent
status/evidence wording; it is not executed unit/coverage evidence.

### DAG-03.a full Platform regression — 2026-10-18

The owner-requested sequential launcher verification includes an unfiltered
`nx run platform:test` under `WINDOWS-HIDDEN-CONSOLES-20261018`:
**293 tests across 50 suites, zero failures/errors/skips**, including
`PlatformStartupPostgresTest`. The four-check tooling/test/format manifest reports
**PASS required=4 pass=4 fail=0 unknown=0 missing=0 sources=exit_code**.
The suite also generates JaCoCo reports; it is not the separate
`platform:coverage` or `platform:build` gate, and aggregate success does not prove
complete checkpoint acceptance. DAG-02 remains `verification_pending`, DAG-03 `pending`.
Three cached-context shutdowns encounter PostgreSQL connection timeouts of 30
seconds after the database closes; this teardown issue is recorded, not fixed here.
This later full-suite result supersedes earlier pending-regression statements;
the focused startup/unit results above remain historical evidence.

### DAG-03 — Unified JobRun and DAG preparation without outbox behavior change

#### DAG-03.c bounded preparation — 2026-10-18

Owner approved the additive closure schema and bounded GLOBAL/VN staging scope.
Source is present; earlier four-check local gates passed. The later lock-safety
finding has a separate five-check local repair PASS on 2026-10-20 below. DAG-02 remains
`verification_pending`, DAG-03 remains `pending`; no DAG-03.d or DAG-04 completion is implied.

`JobRunPreparationService` resolves canonical definition-specific ancestor closure
through the DAG-02 resolver, explicitly binds all declared same-type strategies, and
persists the complete scoped path before preparing any execution. GLOBAL/VN is the
current configured producer universe, including each definition's existing filters;
it does not imply SYMBOL/SECTOR request capability. Each step retains its own
definition/source identity. The initial implementation bounds one atomic transaction
to 32 steps, 5000 work messages per step and 20000 per run. Larger requests fail and
roll back completely; no partial membership, implicit truncation or chunk-resume
claim is made. BACKFILL remains reserved. Business date is the preparation date in
Asia/Ho_Chi_Minh; intraday preparation requires a weekday and an exact single date.
Service-owned transactions have a 60-second timeout, below the default two-minute
claim lease; an existing outer transaction retains its caller-owned deadline.

V13 adds immutable `job_run_step_preparations` with root execution, child/message
counts and closure time. Versioned root/work unique indexes are scoped to the new
preparation path, leaving optional V12 links and legacy NULL-linked rows intact.
Triggers validate closed counts, prevent appending/removing/rebinding closed
execution/outbox membership, and require closure before committing versioned roots.
Message validation uses indexed execution-ID counts, avoiding repeated broad
outbox scans on fresh tables without statistics. The whole-run budget test must
exercise rollback across multiple individually valid fan-outs on a fresh schema.
Status, lease, dependency disposition and retry fields remain mutable. V1–V12 and
existing manual history are untouched. Retention/purge is not implemented.

New producer overloads retain existing message DTOs, topics, source-qualified work
identity and serializers. Bounded, sorted symbol/sector queries run before expansion;
stock offsets are loaded once per bounded symbol set. Child creation reuses the
tracked parent, and enqueue validates the supplied child set without per-child reads.
Signals retain every selected symbol in new frozen membership rather than dropping
not-yet-READY partitions during preparation. Existing dataset guard/lineage policy
remains the publish boundary; preparation is not readiness or worker completion.
Legacy producer methods retain their existing selection/readiness behavior.

The scheduler and manual adapters select the new service only behind
`app.scheduler.job-run.preparation-enabled=false` (default). Custom definitions and
historical/range intraday manual overrides retain their legacy route. Manual
validation, allow-list, authentication/controller permissions, audit and response
shape remain unchanged; DAG-03.d owns audit cutover/removal and REQUESTED-audit recovery.
Scheduled preparation advances only the target cadence; manual preparation changes
no cadence. Ancestor definitions remain executable and no cron is reduced here.
Retries load frozen closure without rebuilding from changed declarations/catalogs;
request metadata/target conflicts fail, concurrent same-key attempts serialize, and
outer rollback restores all preparation intent/cadence. Claims remain fenced.
The target's fencing token is refreshed under its row lock before preparation;
stale JPA state must never overwrite a newly acquired lease.
Definition rows are locked in UUID order before inserting FK-backed frozen steps,
avoiding KEY SHARE-to-UPDATE lock upgrades between independent runs with common
ancestors. Each independent request retains its own closed execution membership.

**Keep the route disabled outside isolated tests until DAG-04 completion admission is
proved.** Dependency-first insertion into the existing FIFO is not a SUCCESS barrier.
Candidate selection, DependencyRegistry, WAITING/BLOCKED, claim/fencing, retries and
Kafka publication code are unchanged. Enabling the flag is not authorized by this
checkpoint. Independent target-root/cron policy and larger-run chunking remain
explicit follow-up work before broader activation.

Cross-service blast radius: initial bounded graph query covered JobProducer,
JobService, scheduler/manual entry points and the persistence boundary (57 directly
changed nodes, 37 impacted, three additional files; truncated/stale graph, not
isolation proof). Platform owns the new service, bounded producer overloads, enqueue
validation, closure SQL and disabled route selection. Analyzer/Ingestor consume the
same payloads/topics and perform no new storage work while the flag is off. Query
Service and Console have no API/DTO/cache change. Shared contracts/generated output,
py-common, dataset paths/ownership, metadata writers, READY-last and exact lineage
are unchanged. Configuration adds one Platform-local false flag. Operations must
apply V13 before using preparation, allow additive DDL locks and retain schema on
application rollback; default rollback disables preparation and preserves legacy
FIFO/manual/scheduling. Existing closed run membership remains immutable after
rollback. No production migration/deployment/provider execution is performed.

The final impact query covered all 22 implemented production/configuration/SQL
files: 233 directly changed nodes, 20 impacted within two hops and four additional
files. Its 317 edges are truncated and 269 call sites unresolved; the index predates
the current HEAD and excludes new untracked files. These limits require the
source/test and canonical cross-service reconciliation above; they do not prove
isolation or executed coverage.

Required impact-to-test matrix (execution evidence is recorded separately below):

| Feature/source                                                 | Required tests                                                                                                                                                                    |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| JobRunPreparationService; JobRunRepository.findByRequest       | Real producer path, joins/multiple definitions, independent requests/dates, retry/concurrency, stale claims, metadata conflict, atomic/outer rollback, target-only/manual cadence |
| JobRunWorkContext; adapted producers                           | Bounded symbol/sector reads, batch offsets, every canonical producer, duplicate/oversized/zero-child membership, immutable scoped links, no premature READY filtering             |
| JobProducer; JobService; SchedulerOutboxService.enqueueRunStep | Existing wire payloads, root/child ownership, exact message membership, zero/direct-root messages, no direct Kafka publish                                                        |
| V13 closure/index/guards                                       | Count mismatch/unclosed commit rejection, append/delete/rebind protection, progress/retry updates, optional V12/legacy compatibility                                              |
| JobScheduler; ManualJobTriggerService                          | Disabled/unsupported legacy branch, enabled target delegation, unchanged validation/allow-list/audit/API behavior                                                                 |

Gate `P14-I3c` requires `nx run omni:format`, `nx run platform:test`,
`nx run platform:coverage`, and `nx run platform:build`; record each through
check_result using distinct `platform-test`, `platform-coverage`, `platform-build`
names so test/build logs cannot collide. Critical changed behavior requires at
least 80% line and branch attribution; SQL uses an explicit executed test matrix.
No numeric SQL coverage, owner attestation, CI or runtime activation is inferred.

Initial executed local evidence (2026-10-18, `P14-I3c`): the clean build compiled and packaged
the application and executed **341 tests across 55 suites, zero failures/errors/
skips**, including 20 `JobRunPreparationPostgresTest` cases. It took 4m32s,
including existing cached-context PostgreSQL shutdown timeout warnings. The
standalone test and coverage targets passed using the unchanged Gradle outputs.
Changed-file formatting also passed. **Gate conclusion: PASS P14-I3c required=4
pass=4 fail=0 unknown=0 missing=0 sources=exit_code**.

Attribution below uses whole new classes and the base producer, plus changed
method families and their generated lambdas in existing classes. It does not
claim numeric coverage for unchanged private helpers, SQL or configuration.
All 29 production/test source hashes match the executed clean build. Copied
JUnit/JaCoCo, hashes and the detailed source/test matrix are retained under ignored
`.agent/check-results/P14-I3c/`; no owner attestation is recorded.

| Changed source / feature                                                                                          | Executed tests                                                                                                                                                                                                                                                                          | Line / branch coverage                                       |
| ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| JobRunPreparationService: complete paths, retry, fencing, independent/same-key concurrency, rollback and budgets  | JobRunPreparationPostgresTest (20 cases)                                                                                                                                                                                                                                                | 99.35% / 91.67%                                              |
| JobRunWorkContext: bounded catalog/offset reads, child identity and limits                                        | JobRunWorkContextTest; JobRunPreparationPostgresTest                                                                                                                                                                                                                                    | 100% / 100%                                                  |
| JobRunRepository.resolveDefinitions and findByRequest                                                             | JobRunPreparationPostgresTest; JobRunRepositoryPostgresTest                                                                                                                                                                                                                             | 100% / 100%; findByRequest has no instrumented branch        |
| JobProducer: transactional run-step template and legacy compatibility                                             | JobProducerTest; JobRunPreparationPostgresTest                                                                                                                                                                                                                                          | 100% / 100%                                                  |
| JobService.enqueueRunDispatch and completeRunPreparation: intent and target-only/manual cadence                   | JobRunPreparationPostgresTest                                                                                                                                                                                                                                                           | 100% / 100%; enqueueRunDispatch has no instrumented branch   |
| SchedulerOutboxService.enqueueRunStep: exact root/child/message membership, rejection paths                       | SchedulerOutboxRunStepTest; JobRunPreparationPostgresTest                                                                                                                                                                                                                               | 100% / 92.50%                                                |
| JobScheduler.scan: enabled/disabled selection, missing producer and failure continuation                          | JobSchedulerTest                                                                                                                                                                                                                                                                        | 100% / 100%                                                  |
| ManualJobTriggerService.trigger: validation, audit, idempotency races, enabled/fallback route and failure cleanup | ManualJobTriggerServiceTest; existing controller/allow-list tests                                                                                                                                                                                                                       | 98.39% / 100%                                                |
| SyncSymbolsJobProducer.buildRunMessages                                                                           | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / no instrumented branch                                |
| SyncStockPriceJobProducer.buildRunMessages                                                                        | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 95.24% / 83.33%                                              |
| SyncIndicatorsJobProducer.buildRunMessages                                                                        | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 87.50%                                                |
| SyncSignalsJobProducer.buildRunMessages: frozen membership versus legacy READY filtering                          | JobRunPreparationPostgresTest; SyncSignalsJobProducerTest                                                                                                                                                                                                                               | 100% / 94.44%                                                |
| SyncMetadataJobProducer.buildRunMessages                                                                          | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 87.50%                                                |
| EvaluateSignalsJobProducer.buildRunMessages                                                                       | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 83.33%                                                |
| SyncIntradayEodJobProducer.buildRunMessages                                                                       | JobRunPreparationPostgresTest; SyncIntradayEodJobProducerTest                                                                                                                                                                                                                           | 100% / 100%                                                  |
| PrecomputeSymbolFeaturesJobProducer.buildRunMessages                                                              | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 87.50%                                                |
| PrecomputeSectorFeaturesJobProducer.buildRunMessages                                                              | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 83.33%                                                |
| SectorRotationBacktestJobProducer.buildRunMessages                                                                | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 83.33%                                                |
| SectorTransitionAnalyzeJobProducer.buildRunMessages                                                               | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 87.50%                                                |
| SectorTransitionOutcomeEvaluationJobProducer.buildRunMessages                                                     | JobRunPreparationPostgresTest; existing producer regression                                                                                                                                                                                                                             | 100% / 87.50%                                                |
| V13: immutable membership/counts, deferred complete-path closure, legacy links and allowed progress               | JobRunPreparationPostgresTest: sealedMembershipRejectsAppendDeleteAndIdentityMutationButAllowsProgress; databaseRejectsUnclosedPartialPathsAndIncorrectClosureCounts; databaseRejectsMovingLegacyRowsIntoClosedMembershipAndCommittingOnlyPartOfAPath; rollback/retry/concurrency cases | Executed SQL mapping; no numeric coverage claim              |
| application.yaml: disabled default and real application wiring                                                    | PlatformStartupPostgresTest (2 cases); JobSchedulerTest; ManualJobTriggerServiceTest                                                                                                                                                                                                    | Executed default/wiring assertions; no numeric YAML coverage |

The whole-run budget case expands individually valid fan-outs beyond 20000 and
verifies complete rollback on a freshly migrated database. The indexed closure
query fix was also inspected with EXPLAIN on the isolated test database; this is
not a production throughput benchmark or DAG-05 performance acceptance. Dataset
READY-last, exact lineage, authorization, FIFO retry and fenced publish remain
covered by their existing Platform regression; this checkpoint does not execute
Python workers or prove live provider/storage behavior.

Documentation disposition: this plan, registry, roadmap, root release notes,
architecture, execution flow, database, ownership and Platform README synchronize
the staged boundary. Existing ADRs need no new architecture authority; Kafka and
data-lake docs need no transport/storage/readiness change; deployment topology is
unchanged and migration order/rollback are recorded here and in database/service
docs. Documentation indexes add no ID/file. AGENTS.md, CLAUDE.md and .roo/rules retain
their current workflow/contract guidance; no agent policy is introduced. The root
release notes are the canonical historical evidence log, not a new execution log.

##### DAG-03.c review follow-up — 2026-10-19

The NULL-run compatibility branch must not allow a legacy writer to append work
under a prepared parent. DAG-03.d owns manual/cron cutover and DAG-04 owns completion
admission; neither defers this DAG-03.c membership invariant. V13 checks the referenced
parent's versioned run/step before its NULL-run return, locks that run and requires
matching child links for NULL-linked inserts/rebinding. Linked append/reparent
checks use the indexed parent closure without repeating parent lookup/locking for
each prepared child. This modifies the unreleased V13 migration;
only isolated test databases have applied it, not a production deployment.

`SymbolUpsertConsumer` checks preparation identity once per nonempty batch through
`JobService.isRunPreparedExecution`. Prepared SYNC_SYMBOLS owns fixed EXCHANGE
executions; incoming symbols remain result data and do not add SYMBOL executions.
Existing worker status handling and parent aggregation own completion. Legacy
parents retain SYMBOL child tracking; untracked batches still upsert data; empty
batches still avoid mass deactivation. Payloads/topics are unchanged.

Blast radius: Platform's consumer, JobService lookup and V13 guard are directly
changed, with producer/aggregation/status compatibility exercised in PostgreSQL.
The final query over the three implemented production files reports 40 changed /
31 impacted nodes and 15 additional files, truncated with 212 unresolved call sites
and a stale index. Its bounded result is not isolation proof.
Ingestor's existing symbol-upsert payload stays unchanged; Analyzer, Query Service,
Console, shared contracts/generated code, py-common, data-lake paths/writers,
READY-last and exact lineage have no contract/code changes. Configuration remains
false; operations retain the existing additive V13 rollout/rollback boundary.

Executed matrix for the review follow-up (renewed local gate passed):

| Source / invariant                                         | Regression evidence                                                                                                                                                                                                   |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| V13 parent guard before NULL-link exemption                | JobRunPreparationPostgresTest.rejectsNullLinkedInsertsAndLegacyRebindingUnderPreparedParents: direct NULL-linked insert and reparenting rejected; prepared child count retained                                       |
| SymbolUpsertConsumer and JobService.isRunPreparedExecution | JobRunPreparationPostgresTest.symbolUpsertPreservesPreparedExchangeMembershipAcrossRetries: real consumer/data writes and duplicate delivery preserve three closed EXCHANGE children and RUNNING completion semantics |
| Legacy/untracked compatibility                             | JobRunPreparationPostgresTest.symbolUpsertRetainsLegacyChildTrackingAndUntrackedDataWrites: legacy SYMBOL child succeeds; untracked write creates no history                                                          |
| Empty/failure branches                                     | SymbolUpsertConsumerTest: null/empty batches do not deactivate; failed legacy upsert marks child failed, aggregates and rejects batch                                                                                 |

Docs: update this plan, release notes, registry/roadmap evidence, execution flow,
database and ownership. Existing architecture/ADR/service documentation already
states default-disabled preparation and unchanged status authority; no new
architecture, API, deployment topology, transport or documentation ID is added.
Kafka/data-lake, indexes, AGENTS.md/CLAUDE.md/.roo/rules require no policy change.
The 2026-10-18 counts and coverage above are historical. The renewed clean build
executed **346 tests across 56 suites, zero failures/errors/skips**, including 23
PostgreSQL preparation cases and two new consumer unit cases. The standalone test
and coverage targets reused unchanged outputs. Changed-file formatting passed.
The recorded four-check gate is PASS; all 31 source/test hashes match execution.
`SymbolUpsertConsumer.applyUpsert` has **100% line / 95% branch**,
`handleSymbolUpsert` 100% line (no instrumented branch), and
`JobService.isRunPreparedExecution` **100% line / 100% branch**. All other critical
changed method families remain above 80% line/branch; SQL remains an executed
case matrix without a numeric coverage claim. The whole-run budget regression
passed in 43.969s with the existing 60-second transaction deadline retained.
An initial timeout exposed redundant parent lookups/locks; that failed run remains
recorded and was corrected without weakening the budget assertion. The final
clean build passed in 3m59s, including existing context-shutdown warnings.
JUnit/JaCoCo, source hashes and the updated source/test matrix remain under ignored
`.agent/check-results/P14-I3c/`. No owner attestation, CI or activation is claimed.

##### DAG-03.c lock-safety repair plan — 2026-10-19

**Repair design; implementation evidence follows below.** The earlier 346-test local PASS is
historical evidence and does not exercise this newly identified interleaving.
DAG-02 remains `verification_pending`, DAG-03 `pending`; preparation remains false.
This repair belongs to DAG-03.c, before DAG-03.d cutover or DAG-04 activation.

Goal/outcome: retain immutable, complete execution/outbox membership while ordinary
progress updates do not acquire a `job_runs` membership lock. No analytical dataset,
dataset metadata or algorithm feature output; no transport, public Java/Python API,
storage ownership, topology or configuration contract change is planned.

**Cycle identified during planning; subsequently reproduced in the checkpoint below:**

1. Symbol-upsert aggregation acquires the parent execution row, then its UPDATE
   enters V13 and requests the run row.
2. `JobService.applyStatus` flushes an EXCHANGE child UPDATE, whose V13 trigger
   acquires the run row; the service then requests the same parent for aggregation.
3. The two transactions can wait parent → run and run → parent. Outbox V13 also
   acquires a run lock for progress-only lease/retry updates and needs the same audit.

Do not claim that moving a lock earlier inside a BEFORE UPDATE trigger establishes
run-before-execution ordering: PostgreSQL already locks the target execution row.
Do not remove the parent aggregation lock, move work outside its transaction,
increase timeouts, or hide the cycle behind retries.

Implementation sequence:

1. Add a deterministic PostgreSQL regression that fails against the current guard.
   Use two independent real JPA/JDBC transactions on a prepared SYNC_SYMBOLS run.
   Transaction A holds the parent row. Transaction B calls real `applyStatus` and
   reaches its parent-lock wait after the child flush. Use latches plus bounded
   `pg_blocking_pids` observation to prove that point; no timing-only sleeps.
   Then A invokes real symbol-upsert/aggregation and commits; B must also commit.
   Bound SQL/future waits and release resources on failure. No automatic retry may
   turn deadlock SQLSTATE `40P01` or lock/statement timeout into a passing test.
2. In `guard_prepared_job_run_execution`, classify UPDATE using NULL-safe comparison
   of the complete protected identity tuple: `id`, `job_id`, `parent_log_id`,
   `job_run_id`, `job_run_step_index`, and metadata `workType`, `workKey`,
   `businessDate`, `runPreparationVersion`. If unchanged, return NEW **before any
   run-row lock or parent membership lookup**. This allows status, timestamps,
   counters, errors, offsets and non-identity progress metadata. Identity-changing
   or mixed progress/identity UPDATE must continue through the membership guard.
3. Apply the same distinction to `guard_prepared_job_run_outbox`, comparing `id`,
   `execution_id`, `message_index`, `topic`, `message_key`, `payload`. An unchanged
   intent tuple returns before run/owner lookups and locks; status, claim, attempt,
   dependency disposition and retry scheduling remain mutable. Payload/topic/key
   or execution rebinding must still be rejected after closure.
4. Preserve structural-write checks: INSERT/DELETE and identity changes retain
   run serialization, root/work uniqueness, exact counts, deferred all-step closure,
   immutable closure rows and the NULL-linked-parent bypass fix. Audit paths that
   need two run locks; acquire old/new run IDs deterministically where applicable.
   Closed membership changes may fail closed; no newly accepted structural write
   is introduced. Existing preparation lock order and 32/5000/20000 bounds remain.
5. Keep Java status and aggregation semantics unless a separately demonstrated
   issue needs a bounded adjustment. Inspect actual Hibernate flushes, inherited
   repository locks and outbox SQL; do not rewrite these services merely to mask
   the trigger's unnecessary progress lock. Renew coverage and the complete gate.

Migration decision before implementation: verify whether V13 has been applied
outside disposable Testcontainers databases. If still unreleased, update V13 in
this checkpoint. If applied to a retained environment, preserve its checksum and
use a forward migration replacing the two trigger functions, with upgrade tests.
Audit existing closed counts and NULL-linked children before that upgrade; fail
closed on inconsistent data rather than silently deleting or inventing membership.
Staging or a local Git state alone is not deployment evidence. Do not rewrite V12
or drop existing membership/history. Application rollback retains additive schema;
the flag stays false throughout diagnosis and repair.

Required impact/source/test matrix (planning requirements; executed evidence follows below):

| Criterion / impacted source                                                              | Required executed proof                                                                                                                                                                                                                                          |
| ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Execution progress fast path; V13, JobService.applyStatus/aggregateParentExecution       | Holding the run row in transaction A must not block transaction B from committing a progress-only execution UPDATE; test root and child, including NULL metadata identity fields and JPA flush                                                                   |
| Actual parent/run cycle; SymbolUpsertConsumer, JobExecutionHistoryRepository parent lock | The gated two-transaction scenario above completes without deadlock/retry; symbol rows persist, closed EXCHANGE membership stays fixed, final child/parent counts and terminal state are correct; terminal notification is emitted once where policy requires it |
| Outbox progress fast path; SchedulerOutboxService/Dispatcher/repository                  | While another transaction holds the run row, real claim/lease/retry/dependency-progress updates complete; stale token rejection, retry identity and fenced completion remain unchanged                                                                           |
| Membership safety; both V13 guards and preparation service                               | Late INSERT/DELETE, NULL-link append, parent/run/step rebinding, work/date/version changes and outbox payload/topic/key mutation still fail; mixed status-plus-identity UPDATE rolls back atomically                                                             |
| Closure/compatibility/performance bounds                                                 | Existing incomplete-path/count rejection, zero/direct-root cases, same-key/independent-run concurrency, optional V12/legacy NULL links and rollback tests remain green; retain the 20000-work rollback test and 60-second preparation deadline                   |

Test lock absence directly, rather than merely asserting eventual completion after
the run lock is released. Assert lock/statement timeout or deadlock as failure;
cleanup must never release a held lock early just to let the assertion pass.
Keep independent-run progress independent. Preserve READY-last, exact lineage,
authorization and FIFO/claim/fencing behavior; no worker or provider execution is
claimed by PostgreSQL tests.

Blast-radius reconciliation: initial bounded graph query over V13, JobService,
SymbolUpsertConsumer, SchedulerOutboxService and SchedulerOutboxDispatcher reports
137 direct nodes, 15 displayed impacted nodes out of 137, eight additional files,
and truncated traversal. Its broad/unrelated matches and cached index are not
evidence of isolation; reconcile explicitly as follows.

| Surface                                       | Impact or no-impact reason                                                                                                                                                      |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform                                      | Both trigger functions; preparation/closure, symbol-upsert, status flush, parent aggregation, outbox claim/retry and their real PostgreSQL tests are in scope                   |
| Ingestor                                      | Existing symbol-upsert/status producer is the other side of the flow; payload, acknowledgement and ingestion code stay unchanged; Platform tests use its existing message shape |
| Analyzer                                      | Existing status consumer contract stays unchanged; no worker/algorithm or writer changes                                                                                        |
| Query Service / Console                       | No API, DTO, read-model or cache change; improved lock safety must preserve existing status interpretation                                                                      |
| Shared contracts / generated code / py-common | No schema or reusable library change; do not regenerate or hand-edit contracts for this repair                                                                                  |
| Persistence                                   | Narrow lock scope while preserving all V13/V12 membership invariants; migration path depends on actual application history                                                      |
| Configuration / operations                    | Route remains false; no topology/provider/region/cloud setting change. Keep finite transactions, DDL rollout order and additive-schema rollback policy                          |
| Tests / data lake                             | Add deterministic Platform PostgreSQL concurrency and migration cases; dataset paths, ownership, Parquet/metadata writers, READY-last and exact versions remain unchanged       |

Acceptance: the old-code regression is reproducible; repaired execution and outbox
progress complete while the run lock is held elsewhere; the actual competing
service transactions both commit; every protected membership mutation still fails;
legacy behavior and existing budgets remain green. SQL is not JaCoCo-instrumented:
require an explicit executed source/criterion/test matrix. Any changed Java safety
component must meet at least 80% line and branch attribution, including success,
failure, retry, concurrency, transaction and compatibility branches.

Proposed verification after source repair, subject to owner approval under AGENTS:
`nx run omni:format`, focused
`nx run platform:test --tests=*JobRunPreparationPostgresTest`, then
`nx run platform:test`, `nx run platform:coverage` and `nx run platform:build`.
Any subsequent formatting must preserve executed source hashes or trigger renewed
checks for changed source. Record a separate complete required-check manifest through
direct workspace Python and `tools/check_result.py`; earlier P14-I3c/tooling PASS
cannot substitute. This planning edit runs none of those commands.

Documentation disposition: this plan, registry, roadmap, root release notes,
database and execution-flow docs record the unresolved finding and repair gate.
After implementation, renew those evidence surfaces and review ownership/service
docs. Architecture/ADR-007, Kafka/data-lake, deployment topology, docs indexes and
AGENTS/CLAUDE/.roo guidance need no current change: membership and existing service
authority are preserved, no canonical document ID or runtime policy is added.
Run post-edit graph change detection and static document-consistency review;
no completion/readiness promotion or owner attestation is implied.

##### DAG-03.c lock-safety source checkpoint — 2026-10-19

Repair source is present; renewed local verification passed on 2026-10-20. The exact pre-fix
V13 was replayed on an isolated PostgreSQL database for the new real-service race:
one test failed with `ERROR: deadlock detected` while status handling waited for
the parent. Its failing baseline record is retained separately, not converted to
PASS. The repaired V13 was restored byte-for-byte before running the green suite.

Both V13 UPDATE guards now return before run/parent membership lookups and locks
when their entire protected identity/intent tuple is unchanged. NULL-safe tuple
comparison permits status, counters, timestamps, non-identity metadata, offsets,
lease/retry and dependency progress. Mixed progress-plus-identity changes remain
on the guarded path. Structural updates involving two run IDs acquire those IDs
in UUID order. Closure/unique indexes, deferred completeness checks and the earlier
NULL-parent bypass protection remain in force. Production Java services and their
parent-row lock are unchanged; this is not a claim that arbitrary structural DML
can never deadlock.

This workspace's V13 is an unreleased additive migration; verification in this
session applies it only to isolated test databases. If a retained environment has
already applied a prior copy, use the forward-migration procedure above instead
of changing that environment's Flyway checksum. No production migration is run.

| Source / acceptance criterion                                                                                                                   | New regression test in JobRunPreparationPostgresTest                |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Execution root/child progress, NULL identity fields and fixed membership while run is locked elsewhere                                          | executionProgressCommitsWhileAnotherTransactionHoldsTheRunLock      |
| Real outbox wait/claim/retry/publish, approvedInputs progress, stale fencing and missing/terminal claim rejection while run is locked elsewhere | outboxProgressAndFencingWorkWhileAnotherTransactionHoldsTheRunLock  |
| Real symbol-upsert aggregation versus applyStatus, actual parent-lock wait, correct final membership/counts and terminal replay                 | statusAndSymbolUpsertCommitWhenTheParentIsLockedBeforeTheChildFlush |
| Mixed progress plus execution work/date/version or outbox payload/topic/key/index mutation fails atomically                                     | progressFastPathsDoNotAllowMixedIdentityOrIntentMutation            |
| Status validation still rejects missing workType and null/blank workKey, including null message metadata                                        | progressGuardDoesNotBypassStatusWorkIdentityValidation              |

Each lock test holds the competing lock until the progress transaction has either
committed or failed. Finite SQL/future timeouts are test cleanup bounds, not retry
or success conditions. Parent-lock interleaving uses real `pg_blocking_pids`
observation before the upsert proceeds. The saved red SQL, JUnit and source hashes
are under ignored `.agent/check-results/P14-I3c-lock-safety/`; the expected-red
gate is `P14-I3c-lock-safety-baseline`. The new green gate
`P14-I3c-lock-safety` requires format, focused PostgreSQL tests, full Platform test,
coverage and clean build. Older passing gates do not satisfy this repair.
Executed local gate on 2026-10-20: `PASS required=5 pass=5 fail=0 unknown=0 missing=0`.
All five owner-approved Nx commands above passed. Focused PostgreSQL execution ran
28 tests; the final clean build ran 351 tests across 56 suites with zero failures,
errors or skips in 4m12s. Separate full-test and coverage targets reused the unchanged
clean-build outputs. Existing cached-context shutdown warnings remain; they did not
fail the build. This closes the reported progress-lock cycle locally, without a
claim about arbitrary structural-write interleavings.

Attributable JaCoCo line/branch: `JobService.applyStatus` 100% / 90.62%,
`aggregateParentExecution` 94.29% / 85.71%, and outbox `claimEligible` 100% / 100%.
Every critical component in the renewed DAG-03.c matrix meets 80% line and branch;
unchanged private helpers are not inferred covered from public-method totals.
SQL is not JaCoCo-instrumented: the five new cases above and existing membership,
NULL-link, closure, compatibility, rollback, concurrency and budget cases provide
explicit executed attribution rather than a numeric SQL percentage.

The ignored gate folder contains `source-test-matrix.md`, `source-coverage-summary.json`,
JUnit/JaCoCo copies, exact old/fixed SQL and SHA-256 hashes for 31 production/test
files. Post-format source hashes match the executed inputs. The expected-red gate
remains separately FAIL with one actual deadlock; it is not part of the green PASS.
Final static documentation review is recorded in that folder's `documentation-audit.md`.
No CI, owner attestation, retained-environment migration or activation is claimed.
Default preparation remains false; DAG-02/DAG-03 status is unchanged.

##### DAG-03.c replay definition/run lock repair — 2026-10-20

The later review identified a separate Java lock inversion: visible-run replay
locked the run before `releaseReplayClaim` locked the target definition. A caller
that initially missed an uncommitted run could already hold the definition before
discovering the now-committed run. Their definition/run waits could deadlock.

`JobRunPreparationService.prepare` now locks the target definition before the run
in the visible-replay branch. Fresh preparation already locks all resolved
definitions in UUID order before run creation/locking; the collision/alreadyClosed
branch retains those locks. Replay needs only the target definition and acquires
no other definition after locking the run. It still uses persisted closure without
recomputing mutable topology/configuration/date and validates/releases the lease
inside the same transaction. No retry mask, timeout increase or V13 change.

Executed attribution: `scheduledAndManualReplayLockDefinitionBeforeRun` holds a
definition in transaction A, observes real transaction B blocking through
`pg_blocking_pids`, then invokes replay from A. This models the critical
definition-held state of the missed-run race, not the full original three-caller
visibility window. Old Java failed with PostgreSQL `deadlock detected` at the
definition claim-token lock. Fixed scheduled and manual variants both commit,
return the original execution, preserve run/execution/message counts and cadence,
and release only the fresh lease. Existing stale-token, target/request-conflict,
closure, frozen-replay, rollback and independent/shared-ancestor cases reran.

Local gate `P14-I3c-replay-lock`: five required checks PASS (changed-file format,
focused PostgreSQL, full test, coverage, clean build). Focused execution ran 29
tests; clean build ran 352 tests / 56 suites, zero failures/errors/skips in 4m49s.
Subsequent test/coverage targets reused those unchanged outputs. Whole preparation
service coverage is 99.35% line / 91.67% branch; every critical DAG-03.c matrix component
still meets 80% line/branch. Existing context-shutdown warnings remain disclosed.
The preceding 351-test SQL repair evidence is historical for that source snapshot.

Ignored `.agent/check-results/P14-I3c-replay-lock/` retains the old Java snapshot,
expected-red JUnit, focused/full JUnit and JaCoCo attribution, the 31-file executed
source hashes, `source-test-matrix.md`, `review.md` and `documentation-audit.md`.
The separate `P14-I3c-replay-lock-baseline` remains intentionally FAIL. A second
static review of the changed path and directly related repository, scheduler/manual,
claim-release and transaction boundaries found no additional actionable issue.
This is scoped review and executed regression evidence, not general deadlock
freedom or an independent reviewer-model run.

Blast radius: cached graph query including preparation/run repository reports 66
direct nodes, 15 displayed of 76 impacted, eight additional files, truncated broad
matches. Canonical reconciliation: Platform definition/run/claim concurrency and
its tests are impacted. Ingestor/Analyzer message shapes and worker/data writers,
Query Service/Console APIs/read models, shared contracts/generated code/py-common,
storage paths/ownership, READY-last and exact lineage are unchanged. Persistence
schema/V13, configuration/deployment and operational rollout remain unchanged.
Only flow, plan/registry/roadmap and release evidence need updates; database,
architecture/ADR/service/ownership/development/index and AGENTS/CLAUDE/.roo guidance
need no further edit because their authority, contracts and policies are preserved.
No new document/ID or acceptance weakening. Preparation stays false, DAG-02 remains
`verification_pending`, DAG-03 remains `pending`; no owner attestation, CI, migration,
deployment or DAG-03.d/DAG-04 activation is claimed.

##### DAG-03.d manual triggering deferred — local checkpoint, 2026-10-22

Owner decision: defer operator-triggered jobs themselves, together with standalone
request/rejection audit, under [TD-017](../../technical-debt/017-manual-request-rejection-audit.md).
The earlier manual-to-JobRun audit expansion proposal is superseded. No request-only
JobRun state/nullable path or fabricated execution is introduced. DAG-02 remains
`verification_pending`; DAG-03 remains `pending`. The bounded DAG-03.d withdrawal and cron
inventory checkpoint is locally verified using its own seven-check gate below.

Implemented source boundary:

- Removed ManualJobTriggerService/entity/repository and ManualTriggerProperties,
  its binding and example allow-list. The automatic scheduler, static topology,
  JobRun preparation, FIFO guard/claim/fencing/retry/publish remain unchanged.
- Kept catalog/detail/execution reads. Execution lookup now belongs to the read-only
  catalog service. Catalog DTO compatibility fields remain `triggerable=false`,
  `triggerBlockReason="Manual job triggering is deferred"`, and an empty accepted
  parameter list. Old trigger POST and request-status GET are authenticated HTTP
  410 tombstones with code `manual_trigger_deferred`; they touch no audit/execution
  storage. This is a deliberate operator API withdrawal, not a protobuf change.
- Removed Console trigger form/filter, request submission/status polling client
  and Dataset Explorer metadata-sync actions. Retained catalog/history/search,
  metadata browsing, partition selection and query preview. Read-only Data Health
  scans and unrelated notification APIs are not operator job triggers.
- V14 drops only `manual_job_triggers`, without CASCADE, history rewrite or JobRun
  schema changes. V8/V12/V13 remain intact. No audit-history migration. Before
  deploying V14 stop old readers/application instances and take any required
  backup: application rollback alone cannot recreate deleted audit history. No
  migration has been run against a retained environment in this checkpoint.
- Internal MANUAL JobRun mode/preparation remains tested for future reuse; there
  is no operator route that invokes it. BACKFILL remains reserved. Preparation
  stays false until DAG-04 completion admission; all existing cron entries remain.
  Cron reduction is not safe while dependency preparation is disabled and is not
  claimed completed by removal of manual triggering.

Impact reconciliation: cached graph over API/manual service/properties, Console
client and V8 reports 65 direct nodes, 56 impacted/two hops (20 displayed), nine
additional files, 107 unresolved calls and truncation; built behind HEAD. Reconcile
Platform controllers/catalog/config/claim boundaries, Console JobsPanel and
DatasetExplorer callers, persistence migration/startup/upgrade and tests explicitly.
Ingestor/Analyzer Kafka payloads/status/upsert and Parquet/metadata writers,
Query Service read contracts, shared protobuf/generated code/py-common, dataset
ownership/paths, READY-last and exact lineage are unchanged. Operations owns the
old-reader shutdown/backup/drop rollout and preserved false preparation flag.

Executed impact/test matrix: HTTP 410 for POST/poll and no
intent, authenticated 401 boundary, read-only catalog/execution success/missing/
sanitized errors, fresh startup without old beans/table, legacy upgrade with
intentional audit loss but retained JobRun/execution/outbox, existing preparation
membership/rollback/concurrency regressions, JobsPanel read/search/errors and no
manual controls, DatasetExplorer browsing without sync actions, and Console
typecheck/build. Tests use only isolated PostgreSQL; no providers. SQL has an
executed case matrix rather than numeric coverage. Changed critical Java requires
80% line/branch attributable coverage. No Console coverage target is declared;
record focused UI tests/source mapping rather than inventing a numeric pass.

Owner-approved gate passed on 2026-10-22: `nx run omni:format`, `nx run platform:test`,
`nx run platform:coverage`, `nx run platform:build`, `nx run omni-console:test`,
`nx run omni-console:typecheck`, `nx run omni-console:build`. Clean build executed
341 Platform tests across 55 suites with zero failures/errors/skips; subsequent
test/coverage targets reused the unchanged Gradle outputs. Console executed 27
tests across six files; its final repeat reused matching Nx cache. Controller
coverage is 100% line (no branches); catalog list/detail/summary/executionStatus
method families including lambdas are 100% line and 100% of applicable branches.
Startup exercised authenticated 410/no new run/history/outbox, unauthenticated 401
and retained catalog 200. Upgrade exercised V11 legacy audit/history/outbox through
V13 prepared-run storage to V14, dropping only audit while retaining frozen run,
history and outbox. Existing 29 preparation regressions passed, including replay,
membership, rollback, concurrency and progress-lock cases. Two controller, three
catalog, two startup and 12 repository tests passed in the same full suite.

The initial full run exposed a test isolation assumption (zero total runs after a
different test created a valid run). The corrected assertion checks unchanged run
count across retired-route calls; the renewed clean build above is passing.
Recorded gate, exact source hashes, JUnit/JaCoCo and executed source/test matrix
are in ignored `.agent/check-results/P14-I3d/`; earlier failure evidence is retained.
SQL/UI have explicit executed cases, not invented numeric coverage. No owner
attestation, CI/deployment, activation, whole-increment promotion or new commit.

Documentation disposition: canonical architecture/ADR, execution flow/database,
Platform/Console service guides, deployment, ownership/navigation, registry/plan,
TD-017/index/priority diagrams, release notes and the then-current metadata trigger
skill recorded the withdrawal. The skill was later removed, and
[TD-017](../../technical-debt/017-manual-request-rejection-audit.md) remains the
reference for the deferred workflow. No shared Kafka/data-lake contract or runtime coding
rule changes; AGENTS/CLAUDE/.roo retain their existing authority. QUERY remains
historical QUERY reference with a current availability note. No new roadmap ID.

###### DAG-03.d cron/entry inventory — static source review, 2026-10-22

`JobDefinitionConfig`, the 19 canonical sector seeds, `StaticDefinitionDependencies`
and `JobDefinitionSeeder` define 32 identities across 12 job types. This is a
source inventory, not a query of live or operator-customized definitions. The
bootstrap group has 23 identities (symbols, 19 price definitions and three signal
definitions); the other nine are initially deferred by one day, not disabled.
The seeder preserves applicable existing operator activation/cadence settings.

| Job type                            | Definitions | Canonical schedule                                | Disposition                         |
| ----------------------------------- | ----------: | ------------------------------------------------- | ----------------------------------- |
| SYNC_SYMBOLS                        |           1 | Monthly, day 1 at 03:00                           | Retain shared upstream              |
| SYNC_STOCK_PRICE                    |          19 | Weekdays 18:00–18:36, every two minutes by sector | Retain shared upstream              |
| SYNC_INDICATORS                     |           1 | Weekdays 18:45                                    | Retain signal upstream              |
| SYNC_SIGNALS                        |           3 | Weekdays 19:00, 19:05, 19:10                      | Retain all three definitions        |
| EVALUATE_SIGNALS                    |           1 | Weekdays 19:15                                    | Retain; terminal entry candidate    |
| PRECOMPUTE_SYMBOL_FEATURES          |           1 | Weekdays 19:30                                    | Retain sector-feature upstream      |
| PRECOMPUTE_SECTOR_FEATURES          |           1 | Weekdays 19:45                                    | Retain shared upstream              |
| SECTOR_ROTATION_BACKTEST            |           1 | Weekdays 19:50                                    | Retain; terminal entry candidate    |
| SECTOR_TRANSITION_ANALYZE           |           1 | Weekdays 20:00                                    | Retain; terminal entry candidate    |
| SECTOR_TRANSITION_EVALUATE_OUTCOMES |           1 | Weekdays 21:00                                    | Retain; terminal entry candidate    |
| SYNC_INTRADAY_EOD                   |           1 | Weekdays 15:15                                    | Retain confirmed-signal upstream    |
| SYNC_METADATA                       |           1 | Weekdays 20:00                                    | Retain independent discovery writer |

`EVALUATE_SIGNALS` expands all three signal definitions; the confirmed signal also
depends on intraday EOD. Transition analysis/outcome evaluation each retains one
canonical universe writer. Metadata remains a scheduled independent terminal after
withdrawal of its manual button. The five terminal candidates are evaluation,
rotation, transition analysis, transition outcome evaluation and metadata.

Keep all 32 canonical cron definitions and existing standalone schedules at this
checkpoint. Preparation is false; removing upstream schedules now could remove
the only execution path. DAG-04 must prove safe completion admission before the owner
selects terminal entries and confirms remaining standalone operational needs.
This inventory authorizes neither activation nor cron reduction; no cron, seed or
static dependency source was changed.

#### DAG-02/DAG-03 coverage and documentation reconciliation — 2026-10-23

Owner requested full DAG-02/DAG-03 review, then documentation repair and missing coverage.
The initial review gate `P14-I2-I3-review-20261023` passed seven commands: 341
Platform tests / 55 suites and 27 Console tests / six files, but did not close
semantic acceptance. It found unexecuted outbox parent validation, incomplete
claim/configuration branches and contradictory current manual/ERD guidance.
The earlier missing-skill finding was withdrawn: a local copy exists under
Git-ignored `.roo/skills`. This repair adds the portable shared
[entrypoint now named `manage-plans`](../../../.agents/skills/manage-plans/SKILL.md)
and updates guidance to reference it; the existing local copy is preserved.

Current repair keeps the DAG-02 resolver contract, V12/V13/V14, all 32 cron identities,
false preparation flag, FIFO/guard/fencing and TD-017 decision. One production
fix normalizes null `SYNC_SYMBOLS` config to an empty map before exchange fallback
and message construction. A new regression reproduced the previous
`HashMap(null)` failure; no Kafka schema, topic, storage path or producer ownership
changes. Remaining changes add tests and correct documentation/guidance links.

The new required gate is `P14-I2-I3-coverage-docs-20261023`: focused tests,
full Platform test, coverage, clean build, changed-file formatting, attributable
coverage thresholds and static document structure/link inspection. Clean build
executed **357 tests / 59 suites**, zero failures/errors/skips; the final test and
coverage targets reused that unchanged executed report. Focused tests executed
19 cases across five classes, including 16 added cases. All 32 audited critical
components meet 80% line/branch; branches absent from instrumentation are N/A.
Reports, source hashes, graph output and the compact conclusion are preserved in
ignored `.agent/check-results/P14-I2-I3-coverage-docs-20261023/`.
Compact conclusion: `PASS P14-I2-I3-coverage-docs-20261023 required=7 pass=7 fail=0 unknown=0 missing=0`.
Static document review is consistent for the repaired surfaces; 28 added local
links/anchors, three plan section sets and 61 registry IDs were inspected, with
selected dependency/status checks. This is not a repository-wide link audit.
Graph detection reports three structural test-gap hints for SyncSymbols; actual
executed JUnit/JaCoCo resolves them with 100% line/branch producer coverage.
No new Console source changed; the preceding 27-test/typecheck/lint/build pass is
compatibility evidence for unchanged Console, not a new UI execution in this gate.

Impact reconciliation starts with graph analysis of outbox service, JobService,
SyncSymbols producer and catalog: 72 direct nodes, 47 impacted, 19 additional files,
313 unresolved call sites and truncated edges. This is not cross-language proof.

| Surface                    | Repair impact or concrete no-impact reason                                                                                                                                                                                                  |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Platform                   | Null-config producer fix; tests for real serialized root/child candidate identity, malformed/missing/foreign IDs, legacy fallbacks, claim ownership/release, manual compatibility and sanitized catalog reads.                              |
| Analyzer / Ingestor        | Existing JSON message fields and topics retained; SYNC_SYMBOLS with null config now produces the same default exchange work as empty config. No worker code, provider policy or transport migration.                                        |
| Query Service / Console    | No source/API/discovery change; documentation describes the existing read-only UI and authenticated 410 tombstones. No rerun of unchanged Python/UI suites is claimed.                                                                      |
| Shared contracts/libraries | No protobuf/generated code, py-common, topic or path configuration change; tests use the real existing Platform serializer.                                                                                                                 |
| Persistence                | No migration/schema change. Existing real PostgreSQL preparation test now reloads serialized candidates and checks persisted execution/parent/run ownership. Full startup/upgrade/closure/rollback/concurrency regressions remain required. |
| Configuration / storage    | Null config is normalized locally without mutating job config. Flag remains false; no manifest, READY-last, lineage, dataset or object-path change.                                                                                         |
| Tests / operations         | Focused and full Platform gates with method-level JaCoCo counters; no activation, cron reduction, retained-database migration, provider call or deployment.                                                                                 |

DAG-02 coverage matrix: the renewed full gate executed the resolver/topology/identity/
immutable-contract, typed-declaration parity, inactive-scaffolding and unchanged
startup/FIFO rows above. Fresh resolver coverage is 100% / 95.83%, topology
99.23% / 94.83%, typed declaration 100% / 100%, identity 93.33% / 83.33%,
provider 100% line with no branches, and node key 100% / 100%. Nested handoff
records remain fully covered. No runtime planner caller was added.
The following DAG-03 matrix supplements the persistence/preparation/SQL matrices above:

| Criterion / critical source                                                                                    | New or extended executed-test mapping                                                                                                                                                                                                                                                                                                               | Fresh coverage                                                                                                              |
| -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| SchedulerOutboxService.enqueueRunStep -> serialization -> findCandidates/toCandidate/verifyPayloadParent       | SchedulerOutboxCandidateTest realSerializedPreparedRootAndChildRoundTripThroughCandidateLoading; rejectsUnexpectedMissingAndForeignParentIdentity; rejectsMalformedJsonExecutionIdentityAndMissingExecution; legacyPayloadFallbackUsesPersistedIdentityAndRejectsAbsentWorkIdentity; legacyEnqueueRejectsMissingOrForeignChildrenBeforeSavingIntent | Class 99.37% line / 91.30% branch; toCandidate 100% / 100%, verifyPayloadParent 100% / 87.50%, enqueueRunStep 100% / 92.50% |
| Real PostgreSQL frozen execution/run/parent ownership after candidate reload                                   | JobRunPreparationPostgresTest.preparesDependenciesBeforeTargetWithFrozenExecutionAndMessageMembership, extended to call real candidate loader                                                                                                                                                                                                       | PASS: all 29 preparation cases and two startup cases; executed SQL matrix, no numeric SQL claim                             |
| JobService.verifyClaimOwnership/releaseClaim/completeRunPreparation and retained internal manual compatibility | JobServiceClaimTest foreignDefinitionTokenAndOwnerFailBeforePreparationOrLeaseRelease; scheduledPreparationAdvancesCadenceAndReleasesOnlyMatchingClaim; internalManualPreparationPreservesCadenceAndApprovedLogicalInputs; lostLeaseReleaseFailsInsteadOfReportingPreparationSuccess                                                                | All named helpers 100% line/branch; whole service 95.12% / 88.76%                                                           |
| JobService legacy status counters, child work identity and terminal-state compatibility                        | JobServiceStatusCompatibilityTest legacyStatusCountersAcceptNumericTextNullAndInsertedFallbackWithExplicitCountPrecedence; invalidCounterTypesAreRejectedBeforeLoadingOrMutatingExecutions; missingOrForeignStatusWorkIdentityCannotUpdatePreparedWork; directFailureAndSuccessTransitionsDoNotReopenTerminalWork                                   | Whole service 95.12% line / 88.76% branch; all four new compatibility cases executed                                        |
| SyncSymbolsJobProducer null/missing/malformed/default/empty/explicit config and unchanged input                | SyncSymbolsJobProducerTest nullMissingAndMalformedExchangeConfigurationRetainsDefaultWork; emptyExchangeListCreatesNoWorkAndExplicitEntriesAreNormalizedWithoutMutation                                                                                                                                                                             | 100% line / 100% branch including null-config normalization and extractExchanges                                            |
| JobOperationsCatalogService legacy/null dependency shapes, deduplication and bounded sanitized output          | JobOperationsCatalogServiceTest.catalogHandlesLegacyDependencyShapesWithoutExposingConfiguration plus existing read/410/auth tests                                                                                                                                                                                                                  | 100% line / 100% branch                                                                                                     |

Documentation disposition: current flow removes manual acceptance/allow-list and
assigns scoped admission to DAG-04; database ERD reflects post-V14 schema; architecture,
ownership, Platform guide, ADR 007, roadmap/registry/release notes and agent skill
links are reconciled. Historical checkpoint counts/matrices remain historical.
AGENTS and skill/rule references link the tracked `.agents/skills` entrypoint;
the deferred-manual rule points to TD-017. OBX labels the older story mapping
historical, OPS reflects the registry's DAG-04/QUERY-07 prerequisite and DAG-05/DAG-06
graph handoff, and the field/DTO reference and TD-014 identify DAG-04 as final safety
owner. No new architecture authority or dependency decision is added.

Reviewed no-update areas: Kafka/data-lake contracts (same wire/path/READY/lineage),
deployment (existing V14 stop-old-readers/backup/rollback guidance still applies),
Console guide (already read-only), docs README/INDEX (same canonical files/IDs),
CLAUDE (defers to AGENTS), BFL and TD-012/TD-017 (ownership,
deferrals and boundaries unchanged). `roadmap/execution-log.md` is absent; root
ReleaseNotes remains the historical execution log. Static consistency review checks
the updated scope/status/contract/evidence claims, mandatory sections and added
local links/anchors; final graph detection records changed source/tests/docs without
treating graph reachability as executed coverage. No open finding remains in this
bounded documentation repair; this does not declare whole-increment completion.

DAG-02 stays `verification_pending`, DAG-03 stays `pending`; DAG-04–DAG-06 are not promoted.
This repair does not attest the owner, waive acceptance criteria or activate runtime.

#### DAG-03.b persistence foundation — 2026-10-18

The owner explicitly requested this bounded checkpoint on the existing branch.
DAG-02 remains `verification_pending` and DAG-03 remains `pending`; this does not promote
the outstanding DAG-03.a gate or authorize DAG-03.c/d activation. Source and tests are
present. The local format/test/coverage/clean-build gate passed, with 310 tests
rerun by clean build as recorded below. No DAG-03.c/d activation is implied.

`V12__create_job_runs_and_frozen_steps.sql` adds `job_runs`, `job_run_steps` and
`job_run_step_predecessors`. These are immutable instances of caller-resolved
static paths, not configurable topology tables. `FrozenJobRunPath` validates
target-last ancestor closure, node identities, one business date, unique scoped
steps, earlier predecessor membership, and bounds of 1024 steps / 8192 edges.
A deterministic SHA-256 fingerprint includes ordered identities, effective scopes,
dates and predecessor indices. Future callers must resolve approved bindings and
producer scope capabilities through DAG-02 before passing a path to storage; storage
validation is not execution admission or a producer capability policy.

`JobRunRepository.prepare` is a new inactive Platform-local storage boundary.
No scheduler, controller, producer, dispatcher or manual service calls it. It
resolves persisted definition UUIDs in one bounded query and writes header, steps
and predecessors atomically. `PREPARING` is transaction-local: a deferred constraint
rejects commits before sealing `PREPARED`. Sealing checks contiguous membership,
target identity/scope/date, edge bounds and ancestor closure. Database triggers
prevent changes/deletion/append to sealed membership and changes to request/path
identity. Lifecycle state/failure reason remain separate mutable fields; this
checkpoint does not drive lifecycle transitions from execution events.

Requests retain mode, actor, idempotency key, reason, optional business group and
bounded JSON-object parameters. `(mode, actor, idempotency_key)` is unique. Equal
request/path retries reuse the original run; changed metadata or fingerprint fails
with `JOB_RUN_IDEMPOTENCY_CONFLICT`. Unique insert conflict handling supports
concurrent retries under the existing default READ COMMITTED transactions; writes
join an existing caller transaction and roll back with it. BACKFILL is reserved
and rejected by this storage API. SYMBOL scope can be persisted as groundwork;
no symbol producer or shared-upstream execution is activated. DAG-03.c must choose
canonical work identities and reuse/admission rules before preparing executions.

Execution history gains nullable `job_run_id` / `job_run_step_index`, mapped in
`JobExecutionHistory`. Both are null for all legacy writers/rows. Composite foreign
keys require a linked execution to match its run step's definition, and a linked
child's parent to belong to the same run. `executionId`, `parentLogId`, `triggeredAt`
and worker work identity are unchanged. No legacy row backfill, manual-table drop,
outbox edit, cron change, transport change or Kafka correlation field is introduced.
Snapshot reads reconstruct from stored identity/scope/predecessor rows and verify
the fingerprint without consulting current seed/static declarations.

Impact and required test matrix:

| Source / criterion                              | Required evidence                                                                                                                                                                                       |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FrozenJobRunPath                                | FrozenJobRunPathTest: canonical joins, immutability, invalid nodes/dates/duplicates/order/closure, edge bounds                                                                                          |
| JobRunSnapshot request/membership               | FrozenJobRunPathTest: bounded fields, idempotency syntax, immutable UUID membership                                                                                                                     |
| JobRunRepository                                | JobRunRepositoryPostgresTest: round-trip/restart, JSON-equivalent retry/conflict, concurrent duplicate requests, transaction rollback/retry, missing definitions, reserved mode, effective scopes/dates |
| V12 integrity and immutability                  | JobRunRepositoryPostgresTest: sealing, immutable membership/header, incomplete transaction rejection, definition/parent/run foreign keys, legacy V11 rows and pending outbox preserved                  |
| JobExecutionHistory additive fields and startup | PlatformStartupPostgresTest: real JPA transaction manager, JDBC snapshot persistence and execution-link save/reload; existing Platform scheduler/manual/outbox/PostgreSQL tests cover legacy behavior   |

Cross-service reconciliation: graph impact started at execution history, manual
trigger, JobService, resolver and V11; it reports 46 impacted nodes / 6 additional
files with bounded/truncated edges, so it is not isolation proof. Platform changes
only its new persistence boundary and optional history mapping; existing producer,
status, manual, scheduler, guard, FIFO, claim and publish callers remain unchanged.
Analyzer and Ingestor receive no new message or writer contract. Query Service and
Console have no API/read-model or cache changes. Shared contracts, generated code,
py-common, dataset paths/ownership, Parquet/metadata writers and exact lineage are
unchanged. Production configuration is unchanged; Flyway must apply V12 before
the updated entity mapping runs. Tests add an isolated PostgreSQL container with
explicit transaction/connection lifetime and no cached Spring context. Operations
must allow the migration's additive table/index/foreign-key DDL lock window.

The final impact query on the five implemented production files reports 28 nodes
within two hops and one additional file, including `createPendingLog`,
`createChildExecution`, `prepareForExecution` and `prepareManualClaimedExecution`.
It is truncated and the graph does not index the new untracked files. These
existing execution-preparation paths are unchanged and covered by the full
Platform regression; direct source/test attribution below covers the new boundary.

Rollback is application-first with additive schema retained; do not edit applied
V1–V11 or drop history to roll back code. Ordinary DML cannot delete JobRun history
or referenced definitions; retention/purge is deliberately not implemented here.
No production migration/deploy is run. The manual table and endpoints remain active.

Documentation reviewed: registry/roadmap, this plan, release notes, database,
architecture, execution flow, development ownership and Platform README receive
source/evidence updates. Existing ADR, Kafka/data-lake contracts, deployment
topology, docs indexes and repository guidance need no change: no new architecture
authority, external contract, runtime configuration or documentation ID is added.
Deployment migration ordering is documented here and in database/service docs.
The source/test matrix does not claim execution. Required attribution is at least
80% line and 80% branch for critical new components; tests, coverage, build and
format checks are recorded through `tools/check_result.py` when authorized.

Executed local evidence (`P14-I3b`): `nx run platform:test` passed **310 tests across
52 suites, zero failures/errors/skips**. New checkpoint cases comprise 4 pure tests,
12 PostgreSQL storage/migration tests and one additional real-application JPA
mapping/transaction test. `PlatformStartupPostgresTest` now executes 2 tests.
The final clean build took about 3m6s, including existing cached-context teardown
PostgreSQL timeout warnings. The DAG-03.b storage tests and programmatic startup
contexts close their resources before their ephemeral database stops.

| Source / executed behavior                                                                                                                                         | Tests                                                     | Line / branch coverage from this suite                                                                                      |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| FrozenJobRunPath: deterministic complete scoped path and rejection branches                                                                                        | FrozenJobRunPathTest; JobRunRepositoryPostgresTest        | 96.97% / 96.88%                                                                                                             |
| JobRunSnapshot and Request: immutable membership and bounded request fields                                                                                        | FrozenJobRunPathTest; JobRunRepositoryPostgresTest        | 100% / 100%                                                                                                                 |
| JobRunRepository: persistence, restart, idempotency/conflict, concurrency, rollback and mapping                                                                    | JobRunRepositoryPostgresTest; PlatformStartupPostgresTest | 98.73% / 89.29%                                                                                                             |
| JobExecutionHistory optional mapping / legacy behavior                                                                                                             | PlatformStartupPostgresTest and existing Platform suite   | 100% instrumented lines; no instrumented branches; real JPA link save/reload is explicitly executed                         |
| V12: valid sealing; incomplete/disconnected/wrong-scope/cross-date/oversized/backward-edge rejection; immutable rows; run/definition/parent integrity; V11 upgrade | JobRunRepositoryPostgresTest (12 cases)                   | SQL is not JaCoCo-instrumented; executed feature/test mapping is the available coverage evidence, with no numeric SQL claim |

`nx run omni:format` passed after source changes. Required manifest entries remain
`format/changed-files`, `test/platform`, `test/coverage`, `build/platform`.
The dedicated `nx run platform:coverage` and `nx run platform:build` commands
passed. Clean build compiled and packaged the application and reran all 310 tests;
the final standalone test/coverage targets reused unchanged Gradle outputs.
**Gate conclusion: PASS P14-I3b required=4 pass=4 fail=0 unknown=0 missing=0**.
This is the bounded local checkpoint gate, not full DAG-03 completion or owner
attestation. The build log is preserved separately to avoid the recorder's shared
`platform.log` name for test/build. Copied JUnit/JaCoCo, source hashes and a compact
coverage summary are retained under ignored `.agent/check-results/P14-I3b/`.
No CI, deployment, production migration, provider or runtime activation
evidence is claimed. This source remains uncommitted until separately requested.

Start with **DAG-03.a static definition-edge extraction** above before adding JobRun persistence or enabling target-driven dispatch. All DAG-03 acceptance gates also apply to the static declaration cutover.

One **`job_runs`** row is the durable logical request; `job_runs.id` is the authoritative UUID `jobRunId`. Modes: `SCHEDULED`, `MANUAL`, reserved `BACKFILL`. Record target job definition, a typed request scope (GLOBAL/EXCHANGE/SECTOR/SYMBOL-capable with explicit support gating), businessDate and optional businessGroup, request metadata/idempotency, path topology version/fingerprint if needed, lifecycle and failure reason. **Persist complete resolved ancestor + target path/membership** in an explicit stable bounded representation (e.g. run-step rows), linking `job_execution_histories` root/child executions to their run. Persist enough to reconstruct completed/unfinished predecessors after restart even if static declarations change. Do not infer from `triggeredAt` or legacy `runKey`. Use an approved additive schema/migration, but **no persisted second topology authority or arbitrary execution DAG**: run steps are an immutable instance of the static graph at run creation.

- **Definition reduction means reduce independently scheduled entry targets, not delete dependency definitions required by producers.** Keep executable definitions/configuration for all path steps. Mark only user/scheduler-selected **target roots** as independently triggerable; their ancestors may become dependency-only with no independent cron. Audit existing cron definitions before disabling any, prevent duplicate target/ancestor work, and preserve explicit standalone/manual scheduling where still required.
- Scheduled target requests enter the JobRun boundary; internal MANUAL mode remains non-exposed for future reuse. Manual triggering is now owner-deferred under TD-017; future reactivation must define request audit/idempotency before exposing it. **Drop `manual_job_triggers` and its V8-era runtime entity/repository usage after manual controllers/services have atomically cut over and integration tests pass; no historical-data migration is required or claimed by owner decision.** An already-applied Flyway V8 is never deleted/rewritten; add a forward migration that safely drops the obsolete table only when deployed app no longer reads it. Existing endpoint semantics/permissions remain compatible or receive explicit reviewed deprecation, not accidental 500s. Archive/drop audit data is an explicit intentional consequence.
- Materialize all approved required dependency + target executions and outbox messages **in DAG topological order** (dependencies before dependents), preserving per-parent one-time fan-out membership closure and zero-child behavior. The **full planned path** must remain visible in `JobRun` even if outbox preparation is chunked/retired; do not claim closure merely from a partial batch. Use transactional idempotency keys such as (run, step, work identity, business date) and bounded transactions; no N+1 fan-out expansion or unbounded single transaction. Retry/restart must never duplicate a logical step. Existing dataset readiness and exact-version rules apply before work can be considered successful.
- **DAG-03 leaves `SchedulerOutboxDispatcher.findCandidates()`, FIFO selection, `DependencyRegistry`, WAITING/BLOCKED, atomic claim/fencing, retries and Kafka publish intact.** Dependency-first enqueue/FIFO is a _preference_, **not an execution completion guarantee**: an upstream may be PUBLISHED but not finished when downstream candidates are examined. If the existing guard cannot prove required execution completion for a new run path, **do not activate the new target-driven route in DAG-03**; keep it behind a disabled-by-default feature flag or enforce a bounded guard-compatible safe admission rule. No silent correctness regression allowed before DAG-04.
- Independent rollback/verification: no schema removal before cutover; old scheduled/manual runtime works during staging, then new target-run creation may be separately enabled after compatibility checks. PostgreSQL tests for referential integrity, commit/rollback, retry/crash, duplicate runs, multiple definitions and multiple dates; manual API and legacy outbox regression PASS.

### DAG-04 — JobRun snapshot, DispatchPlanner and outbox integration

Outbox planning now reads the persisted **JobRun path and run-step membership as authoritative planned work**, plus execution statuses (including published-but-unfinished) and separate outbox eligibility/lease aggregates. **No need to re-discover inter-step correlation from timestamp heuristics**. The static DAG validates path structure, but the immutable persisted JobRun instance fixes expected membership, join branches, and target. Snapshot queries are bounded and short-lived; topology is in-memory, runtime state is PostgreSQL-first. Do not add a long-lived authoritative binding cache; PostgreSQL snapshots remain the baseline. Any future cache optimization requires a new evidence-backed owner decision within the owning plan, not a pre-created debt epic.

- For each jobRunId and persisted resolved step scope, keep earliest unfinished dependency step eligible for remaining sends. Only advance past predecessor completion with **persisted closed membership and all required executions SUCCESS**; FAILED/BLOCKED/unknown/incomplete cannot open a barrier. At joins require every required predecessor. Do not conflate outbox PUBLISHED with worker completion; legacy execution RUNNING is preparation-time and is not evidence of worker start.
- DispatchPlanner returns typed step/run scope, quotas/order and diagnostic reason. Outbox queries only selected scopes; evaluate the existing `DependencyRegistry` for every candidate, then **revalidate cohort barrier at admission/claim**, preserve lease/fencing/retries/approved inputs and publish-ack semantics. Ensure fairness across independent roots/cohorts, no starvation on WAITING/BLOCKED/lost claims; add bounded observable fallback that **cannot bypass cohort barrier while enabled**. Explicit rollback to historical FIFO semantics requires a conscious operator decision.
- Verification: A→B→C 100 items, dispatch budget 75 ⇒ 75 A, then 25 A while earlier items RUNNING, wait for SUCCESS and closed membership, then B; cross-date/group/run isolation; joins, empty/failed/incomplete parents, concurrent enqueues, retries, stale snapshot, restart, old rows and full TD-014 transferred dispatcher safety.
- DAG-04 must be deployable independently after DAG-03 without a metrics/dashboard prerequisite.

### DAG-05 — Measurable diagnostics and benchmarks

Deliver runnable **read-only SQL diagnostics** for active JobRun cohorts, path completeness, parent/child status, waiting/failing joins, published-but-unfinished steps, eligible/leased/retry-delayed outbox, unknown identity and overcount detection. Each query documents parameters, bounds, expected cardinality, sample-safe use and interpretation. Benchmark snapshot and claim SQL using controlled `EXPLAIN (ANALYZE, BUFFERS)`, rows scanned/returned, index scans/buffer reads, transaction duration, Hikari active/idle/pending/wait, round trips, per-tick snapshot/planner latency p50/p95/p99 and planned→selected→claimed→published→executed breakdown. **No made-up PASS thresholds**; baseline and regression comparison with dataset size, environment and sampling window. `pg_stat_statements` is optional, not presumed installed. Define a low-cardinality metrics/read-projection dictionary for OPS (not a UI).

For DAG-07, the read-only diagnostic pack also inventories historical parent-FK/payload-child
aliases by delivery/lease state, malformed or missing identity, conflicting run links
and projected FK/message-index collisions. Record bounds, counts and interpretation;
DAG-05 does not migrate, repair or delete these rows.

DAG-03/DAG-04 require **targeted safety/query correctness diagnostics** before activation; moving the consolidated SQL _deliverable_ to DAG-05 does **not** defer necessary DAG-03/DAG-04 security, concurrency, fail-closed, lock/cost or regression checks.

### Operator read-model handoff — part of DAG-05 (former DAG-06)

Expose or specify bounded JobRun/path/step progress, queue backlog, completion/wait/blocked reason, throughput, snapshot freshness and uncertain/UNKNOWN flags for OPS. Distinguish execution preparation/status from actual worker processing (OPS-01 timing evidence). No high-cardinality metric labels, full graph engine, dataset manifest reimplementation or dashboard UI duplication. Keep all required API addition/migration and backward-compatible fields scoped and independently testable; otherwise documentation/SQL contracts alone suffice and no new endpoint should be introduced.

### DAG-07 — Legacy outbox data cleanup and compatibility retirement

Owner requested this increment on 2026-10-25. Registration status was `pending`; current status belongs to the increment registry,
depending on DAG-04 and DAG-05. DAG-05 supplies the bounded data inventory; DAG-06's operator
read model is not a prerequisite. Reconcile shared Platform writer ownership before
starting implementation. This registration authorizes planning, not retained-data
deletion, migration execution or JobRun preparation activation.

Retire only the historical outbox shape whose stored execution FK names the parent
while its payload identifies the actual child. Current enqueue writes child FKs.
Keep the active NULL-JobRun scheduling lane, execution hierarchy, scheduled entries,
DependencyRegistry, fenced attempts/leases/retry/ack and exact-version approval.

1. Inventory candidate rows by PENDING/PUBLISHED/BLOCKED, active/expired lease,
   parent/child identity, payload validity, missing child, conflicting JobRun links
   and projected `(execution_id, message_index)` uniqueness collisions. Version the
   bounded read-only diagnostics and reconcile row counts before/after migration.
2. Add the next unused forward Flyway migration; never rewrite V6/V12/V13/V14 or
   disable membership guards. Normalize only validated legacy references to the
   actual child, requiring matching parent/definition and NULL JobRun links.
   Preserve message/execution IDs, payload/key/topic, status, attempts, availability,
   lease/token/owner, timestamps, metadata and historical execution relationships.
   Reject malformed/unresolved/ambiguous rows and collisions transactionally with
   actionable diagnostics; do not guess identity or silently delete/quarantine work.
3. Pause/drain affected Platform writers and claims under a documented rollout;
   take/validate a backup and confirm no incompatible old writer remains. Applying
   the migration to a retained environment requires explicit owner authorization.
   Physical purging of history requires a separately approved retention/deletion
   policy; normalization is not permission to delete unfinished or published work.
4. After normalization and a zero-remaining-alias check, remove parent-FK/child-
   payload fallback reads, alias-specific metadata resolution and obsolete tests.
   Validate payload execution identity against the stored FK and fail closed on
   mismatch; retain legitimate parentExecutionId and no-alias legacy scheduling.
   Keep the DAG-04 busy-work-row nonblocking protection required by the surviving lane.
5. Verify real PostgreSQL upgrade from pre-cleanup fixtures and fresh install,
   repeat Flyway migrate/validate without reapplying or duplicating intent, failure
   rollback, collision/malformed/missing-
   child/linked-run rejection, leased/PENDING/PUBLISHED/BLOCKED preservation,
   retry/restart, concurrent `JobService.applyStatus()` and regular legacy/JobRun
   dispatch. Map every impacted source/safety path to executed tests and >=80%
   line/branch coverage; SQL needs an explicit behavior matrix, not a percentage.
   Proposed Nx checks: `nx run platform:test`, `nx run platform:coverage`,
   `nx run platform:build`, owned-file format and documentation consistency.

Blast radius: Platform candidate parsing, admission, enqueue validation and tests
are impacted; PostgreSQL gets a forward data normalization/validation migration.
Analyzer/Ingestor retain the same command/status identity and no code/worker change
is planned; Query Service/Console retain APIs and history views; contracts/proto,
generated code and py-common are unchanged. Kafka payloads, manifests, READY-last,
dataset paths/ownership and lineage are unchanged. Configuration/preparation/cron
are unchanged. Operations own backup, writer quiescence, rollout and recovery;
failed migration rolls back atomically, and post-cutover recovery uses the verified
backup/artifact plan without resetting attempts, replaying delivered messages or
reintroducing competing writers. Graph impact must be refreshed and reconciled
against canonical service/data/flow/deployment ownership before implementation.

Documentation disposition for this planning change: registry, DAG, roadmap
index/diagram, documentation index and release notes updated. Existing architecture,
ADR, flow, database, deployment, service/development guides, field/DTO reference and
AGENTS/CLAUDE/.roo/skills describe unchanged current behavior and need no edit now.
DAG-07 implementation must synchronize their affected migration, strict-identity and
rollout sections together. No new runtime, schema, test or cleanup PASS is claimed.

### Symbol-rooted JobRun extensibility — owner design guard 2026-10-15

**Decision:** a JobRun represents one **target + explicitly scoped logical request**, _not_ inherently a sector-sized batch or a `businessGroup`. The identity is still the immutable UUID `jobRunId=job_runs.id`; `businessGroup`, `businessDate`, and the optional target scope are **attributes/filters**, not a composite replacement for run identity. Distinguish graph target (usually a _sink_ job in a DAG) from a _symbol_ target scope. A run may select one symbol, an exchange, a sector/group, or a global dataset without changing the static job-type DAG.

DAG-03 must define a small **typed, versioned `RunScope`** or equivalent durable normalized fields: `scopeType` (`SYMBOL`, `SECTOR`, `EXCHANGE`, `GLOBAL` / other approved values), `scopeKey` (canonical source-qualified value), `businessDate`, optional `businessGroup`; exact fields/type/nullability, validation and indexing are frozen in DAG-03. **Do not assume `businessGroup` is mandatory for a symbol-level run.** Example: `target=SYNC_INDICATORS, scopeType=SYMBOL, scopeKey=HOSE:HPG, businessDate=2026-10-15`. The same `SYNC_INDICATORS` static target definition is reused for one symbol or a bounded group; it is not cloned into one JobDefinition per symbol.

The DAG defines **job-type/definition dependencies**, while each edge's **scope mapping** is explicit: `SYMBOL → SYMBOL` for per-symbol upstream work; `SYMBOL → EXCHANGE` or `SYMBOL → GLOBAL` only when the upstream input is genuinely shared. A static edge alone is **not** evidence that a parent run can be narrowed to one symbol or that all global/exchange jobs should rerun. Validate target/producers can accept the scope; where a current producer always enumerates every symbol, narrow it via a separately approved additive dispatch context, or return `UNSUPPORTED_SCOPE` without silently expanding to whole-market fan-out. DAG-02 documents/matches scope capabilities, and DAG-03 implements only supported mappings; a generic scope policy engine is out of scope.

**Run-step identity:** persist per-step resolved effective scope (`scopeType/scopeKey/businessDate`) and required predecessor membership, not just the JobRun's root scope or a static path of definition IDs. This permits two symbol runs to share **already-valid upstream dataset versions** without needing the same `jobRunId`, while their downstream completion barriers remain isolated. Define explicit reuse rules against actual dataset READY + exact lineage and persisted in-flight work; shared global/exchange upstream must be deduplicated by canonical logical work identity and must not be accidentally rerun per symbol. Do not make two symbol JobRuns each own competing execution of one non-idempotent global upstream. If shared active upstream work is referenced by more than one run, model durable referenced evidence (or safely wait for its exact ready dataset) and do **not** claim it is an owned child execution of every run.

**Snapshot/planner impact in DAG-04:** group/allocate by `jobRunId` and resolved step scopes. No wholesale conversion to symbol-specific static DAG nodes. Fairness/quotas operate across incomplete runs; a run with no eligible message because upstream work is running returns WAIT. Index/query plans must be checked for scoped queries (run status, run ID, step state, scope type/key/date) at DAG-03/DAG-04 and measured in DAG-05; high-cardinality symbol/run identifiers must not appear as unbounded metric labels in DAG-05.

**Compatibility tests / future acceptance:** one SYMBOL run for HPG must not cause all symbols to fan out; HPG and FPT runs for the same date must not block each other on symbol-local steps; shared EXCHANGE/GLOBAL upstream must not duplicate work and must not be mistaken for completed from mere outbox PUBLISHED; sector/global historical runs still work; target-only/unsupported-scope/retry/restart/multiple dates maintain stable run identity and safe completion. DAG-03 may initially support only existing group-level scopes, **but must persist a scope contract that can evolve to SYMBOL without table redesign or remapping every execution**. Add concrete symbol scope implementation only when required by a later approved story; mark unsupported modes explicitly.

### Cross-cutting migration and deprecation

At **every story boundary**, build/test must PASS and the pre-existing enabled scheduled/manual/FIFO behavior must remain correct. Schema change is expand → cut over all readers/writers → safe forward-only drop, never mutate old applied Flyway migrations. Deprecate still-used Java interfaces via `@Deprecated` **when a safe compatibility adapter is retained**; document replacement, callers and removal gate. For SQL/tables, endpoints, or hard removals without an annotation, document deliberate breaking-contract removal and the exact migration/rollback plan. Preserve existing `triggeredAt`, `executionId`, `parentLogId` and `runKey` semantics until their usages are reviewed; `jobRunId` replaces only _cross-step_ correlation. No source is deprecated merely because cleanup might be useful.

## Relationship to Other Plans

- **OBX / TD-014:** existing DependencyRegistry, guarded claim and publish are unchanged by DAG-02/DAG-03; their final post-planner safety verification transfers to **DAG-04**.
- **BFL:** marked **REVIEW REQUIRED** before scheduling. Its persisted job-key/SQL-edge graph migration (former Increment A) conflicts with the source-controlled static definition-edge owner in DAG-03.a and is no longer an approved dependency. Reuse DAG-02 topology and DAG-03 JobRun preparation; reconsider only bounded date-range selection, preview, validation/repair and writer support after the DAG cutover. Do not create a second graph or orchestration authority.
- **OPS:** basic Job Operations, Data Health and shell remain independent. JobRun/graph-specific read views consume DAG-05 evidence and DAG-06 bounded handoff; worker stage truthfulness remains OPS-01.
- **Runtime cache/recovery:** not scheduled or tracked as a speculative technical-debt epic. PostgreSQL remains authoritative; only revisit from measured query/pool evidence or a concrete reliability requirement.
- **TD-016:** a deferred redesign of dataset READY as an evidence-backed **scope + required date/date-range + immutable dataVersion/lineage** verdict, reconstructed from Parquet/manifests into PostgreSQL after parity validation. Each JobRun step may eventually ask whether its exact upstream input range is satisfied; a verified READY dataset may satisfy an explicitly approved dependency-data requirement **without fabricating a successful JobRun execution**. Do not bypass current DependencyGuard or DAG-04 closed-execution barrier for actual in-flight runs. No active DAG prerequisite or cutover is authorized.

## Deferred Scope

The following remain deferred and are not acceptance criteria for DAG:

- persisted job graph, graph administration API/UI, or migration away from static ownership;
- provider-specific rate policy, provider rotation, or an expanded provider-policy framework;
- weighted/aging/priority-class fairness, adaptive quotas, resource-aware placement, or automatic concurrency changes;
- runtime-generated DAG edges, conditional branches, ANY/quorum dependencies, remaining-dependency counters, or a workflow engine;
- backfill expansion, new historical producer transport contracts, or repair actions; reading and validating business-date/run/group identity from existing executions is required by this revision;
- TODO future: activate full symbol-scoped run preparation only after capability/producer mapping evidence; dedicated scheduler DLQ/replay policy also remains deferred. The DAG-03 typed persisted RunScope is mandatory compatibility groundwork, not authorization to implement all symbol modes. Neither snapshot equality nor quarantine opens a failed cohort barrier;
- generic static dependency snapshot extraction from job-definition-specific resolution, tracked in [TD-012](../../technical-debt/012-static-dag-dispatch-planner.md#deferred-generic-static-dependency-snapshot); current delivery reuses the existing definition-derived graph rather than introducing another abstraction;
- Kafka, protobuf, manifest, dataset-path, dataset-writer, or worker-runtime changes.

## Dataset Outputs

No analytical dataset output.

## Metadata Outputs

No dataset metadata output.

The epic does not read or write dataset manifests as topology state. `DependencyGuard` continues to read existing readiness and exact-version evidence, and existing producers retain READY-last publication semantics.

## Algorithm Feature Outputs

No direct algorithm feature output.

## Algorithms Unlocked

No trading or research algorithm is introduced. The shared topology makes deterministic dependency/backfill tracing possible, and bounded planning makes scheduler selection explainable and independently testable.

## Contract Impact

### Field/DTO inventory — canonical 2026-10-15

| Owner                           | Contract change                                                                                                                                           | Required compatibility                                                                                                                                                                                      |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DAG-02                          | Static target→ancestors topological path, definition/node identity mapping, diagnostics                                                                   | Additive internal API; no runtime activation                                                                                                                                                                |
| DAG-03                          | **New `job_runs` and durable run-step membership**; `jobRunId` link to root/child execution; scheduled/manual/backfill mode; target/scope/request context | New forward Flyway migration; DAG-03.d owner-deferred manual API with HTTP 410 before dropping old audit table; old rows/FIFO/guard remain safe; no modification of applied V8                              |
| DAG-03                          | Optional root-only autonomous cron scheduling                                                                                                             | Dependency definitions/producer configs retained; no silent loss of independent required schedules; explicit opt-in                                                                                         |
| DAG-04                          | Execution/outbox read projection, typed JobRun cohort/step/quota selection, scoped queries and enabled/fallback config                                    | Read-only bounded snapshot, claim-time revalidation, guarded/fenced publishing and rollback                                                                                                                 |
| DAG-05                          | Versioned diagnostic SQL, benchmark evidence, metric dictionary and bounded JobRun operator read projection                                               | No metric storage/schema/public API required solely for measurement                                                                                                                                         |
| DAG-06 (superseded into DAG-05) | Merged into DAG-05; historical ID and evidence only                                                                                                       | No separate API, dependency or implementation scope                                                                                                                                                         |
| DAG-07                          | Historical outbox FK normalization and removal of parent-FK/payload-child compatibility                                                                   | Next forward migration, preflight/collision checks, preserved intent/delivery state, validated backup/rollback and strict FK/payload identity; no active NULL-JobRun lane removal or worker contract change |
| Deferred                        | Optional runtime caching and full historical backfill (BFL)                                                                                               | Separate evidence and owner approval; no speculative cache epic                                                                                                                                             |

Kafka/protobuf, dataset manifests, storage object paths and Python worker transport stay unchanged **unless an DAG-03 dependency-preparation implementation proves an additive producer/consumer contract is unavoidable**; if so stop, document blast radius and obtain a separately approved compatibility slice. Never conflate JobRun/step completion with outbox PUBLISHED or dataset READY. `triggeredAt` remains audit timestamp; legacy `runKey` remains compatible until cutover; `jobRunId` is run correlation, not child identity.

## Cross-Service Blast Radius

| Surface                    | Impact or no-impact reason                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Platform                   | Primary owner: topology population mapping, execution/parent/cohort projection, producer metadata inventory, JobService aggregation safety, planner, scoped queries, dispatcher, configuration and tests. Graph impact analysis on JobService, snapshot service and dispatcher found 16 additional impacted files; bounded results were truncated and included 84 unresolved call sites, not proof of no further impact. |
| Analyzer                   | No runtime change: planner selection is Platform-local and worker payloads remain unchanged. Transport remains unchanged in the approved scope; any unavoidable DAG-03 change requires the separately approved compatibility slice described in Contract Impact.                                                                                                                                                         |
| Ingestor                   | No runtime change for the same reason; provider behavior and ingestion concurrency remain deferred.                                                                                                                                                                                                                                                                                                                      |
| Query Service              | No runtime change. It does not own scheduler topology or dispatch planning.                                                                                                                                                                                                                                                                                                                                              |
| Omni Console               | No DAG-02 runtime scope. DAG-03.d withdraws operator triggers/polling and metadata-sync actions while retaining catalog/history/browsing; its UI tests are recorded above. OPS graph-specific JobRun views consume consolidated DAG-05 evidence and handoff.                                                                                                                                                             |
| Shared contracts/libraries | No protobuf, Kafka, or shared Python change. Hand-written Java abstractions remain in Platform because current ownership is scheduler-local.                                                                                                                                                                                                                                                                             |
| Persistence                | DAG-03 persists frozen JobRun instances (V12), closed execution/message counts and progress guards (V13), then removes deferred manual audit (V14). These rows are instance evidence, not a mutable topology. DAG-04 consumes them for scoped snapshots/admission. No new outbox processing-success status is approved.                                                                                                  |
| Configuration              | No DAG-02 configuration change. DAG-03 owns safe target-route gating; DAG-04 owns bounded planner/admission settings. No provider credentials, regions, topics, or storage paths change.                                                                                                                                                                                                                                 |
| Tests                      | Platform unit and PostgreSQL integration tests are directly impacted; producer/worker contract tests are no-impact while payloads remain unchanged.                                                                                                                                                                                                                                                                      |
| Operations                 | Add bounded planner diagnostics, fallback visibility, and query-cost evidence; no deployment topology, capacity, or provider-policy change.                                                                                                                                                                                                                                                                              |

## Repository Guidance Updates

Implementation must review and update, where applicable:

- [`AGENTS.md`](../../../AGENTS.md), [`CLAUDE.md`](../../../CLAUDE.md), and [`.roo/rules`](../../../AGENTS.md) only if architecture/workflow guidance changes;
- [`docs/README.md`](../../README.md), [`docs/INDEX.md`](../../INDEX.md), and the canonical roadmap;
- [`docs/architecture/001-system-overview.md`](../../architecture/001-system-overview.md);
- [`docs/architecture/flows/001-job-execution.md`](../../architecture/flows/001-job-execution.md);
- [`docs/contracts/003-database.md`](../../contracts/003-database.md) if snapshot indexes or query ownership change;
- [`docs/development/001-where-to-change.md`](../../development/001-where-to-change.md);
- OBX, BFL, and OPS plus TD-012.

This planning update clarifies roadmap hierarchy and approved architecture but changes no runtime coding rule. Existing repository guidance already requires Platform-local dependency policy, graph impact analysis, claim/fencing preservation, and explicit cross-service reconciliation; therefore no immediate `AGENTS.md`, `CLAUDE.md`, or `.roo/rules` edit is required.

### Documentation disposition for the 2026-10-13 revision

Architecture, execution flow, developer ownership guidance, field/DTO inventory, registry, roadmap selection, TD-012 and release notes have revision records. Documentation indexes retain their existing DAG links; no new document is introduced. OBX/BFL/OPS and TD-014 retain their original ownership and dependency relationships; no independent schedule, backfill rollout or UI contract is changed. Data-lake/Kafka contracts and deployment/service runtime instructions have no implementation change from this documentation-only revision. Database documentation must be revisited when identity/closure or projection/index design is frozen. No agent-rule change is proposed: existing guard ownership and verification gates remain applicable. These dispositions do not claim that every linked document or path has passed a complete static audit; remaining audit scope must close before documentation synchronization is marked complete.

## Verification

### Historical evidence and new story-level gates

DAG-01 source implementation is present in the Platform scheduler topology package:

- `TopologyNodeKey` provides validated stable logical keys derived from `JobType`;
- `JobDefinitionIdentity` maps the existing `(source, jobType, cronExpr)` database identity without a migration;
- `StaticTopologyDeclaration` preserves raw nodes, edges, and mappings for validation;
- `StaticJobTopology` provides immutable roots, direct/transitive traversal in both directions, deterministic topological order, bounds, mapping lookup, validation, and Mermaid diagnostics;
- `StaticJobTopologyProvider` is the single active declaration boundary and derives job-to-job edges from existing seed `dependsOnJobs` metadata without reading manifest readiness;
- `StaticJobTopologyTest` covers the canonical seed graph, multiple definitions sharing one type, traversal/export, invalid keys, unknown/duplicate/self edges, cycles, unmapped/ambiguous definitions, bounds, unknown lookups, traversal depth, and malformed dependency metadata.
- `JobDefinitionSeederTest` covers seed-owned title/fallback/config synchronization while preserving source identity and runtime-owned scheduling fields.

DAG-01 blast-radius reconciliation:

- Platform: changed by additive topology classes/tests plus startup seed synchronization of title, fallback sources, and config for the existing `(source, jobType, cronExpr)` identity; scheduler dispatch, producers, claims, dependency guard, public controllers, runtime-owned scheduling fields, and stale-row policy are unchanged.
- Analyzer and Ingestor: no runtime impact because Kafka payloads, worker handlers, and job execution contracts are unchanged.
- Query Service and Console: no impact because no API or graph presentation endpoint is introduced.
- Shared contracts/libraries: no impact because Proto3, py-common, topic configuration, and generated code are unchanged.
- Persistence and configuration: no impact because the graph is process-local, derives from existing seeds, and adds no migration, table, index, property, or environment variable.
- Dataset/storage contracts: no impact because manifests, readiness, lineage, logical paths, producers, and consumers are unchanged.
- Historical backlog-only DAG-02 scaffolding persistence/query impact: additive read-only PostgreSQL aggregation reused existing outbox/execution/job-definition columns and indexes. Current static-handoff DAG-02 adds no query or persistence behavior; JobRun persistence belongs to DAG-03 and runtime snapshot/admission to DAG-04.
- Operations: startup constructs topology, snapshot service, and pure planner beans; no scheduler or dispatcher calls them, so runtime dispatch behavior remains unchanged.

Code-review-graph impact analysis was performed before implementation and reconciled against Platform, Analyzer, Ingestor, Query Service, Console, shared contracts/libraries, persistence, configuration, tests, and operations. The owner approved and reviewed the complete local verification gate on 2026-10-11:

- `nx run platform:test` — PASS;
- `nx run platform:coverage` — PASS, with attributable JaCoCo evidence for every changed critical class;
- `nx run platform:build` — PASS;
- compact gate: `PASS P14-I1 required=3 pass=3 fail=0 unknown=0 missing=0 sources=exit_code`;
- owner attestation: `OWNER_VERIFIED P14-I1 verified_by=tanlocit9`, bound to summary SHA-256 `77c59cef1535dfda4cf3c84d581e6ca3a715ede604b2228e32b20ef6309a2ad4`.

The checks emitted shutdown-hook Hikari warnings after tests but completed successfully. No CI, deployment, provider, production, migration, load, or live-runtime verification is claimed or required by the bounded DAG-01 process-local topology scope.

DAG-01 impact/source/test coverage matrix:

| Feature / criterion                                                  | Source                      | Executed tests                                                                | Attributable coverage       |
| -------------------------------------------------------------------- | --------------------------- | ----------------------------------------------------------------------------- | --------------------------- |
| Stable logical node key                                              | `TopologyNodeKey`           | `StaticJobTopologyTest`                                                       | 100.0% line / 100.0% branch |
| Stable definition identity                                           | `JobDefinitionIdentity`     | `StaticJobTopologyTest`                                                       | 93.3% line / 83.3% branch   |
| Immutable raw declaration                                            | `StaticTopologyDeclaration` | `StaticJobTopologyTest`                                                       | 100.0% line / no branches   |
| Validation, roots, traversal, order, bounds, mapping, Mermaid export | `StaticJobTopology`         | `StaticJobTopologyTest`                                                       | 99.2% line / 94.8% branch   |
| Seed-derived nodes/edges and malformed metadata diagnostics          | `StaticJobTopologyProvider` | `StaticJobTopologyTest`                                                       | 100.0% line / 100.0% branch |
| Startup seed synchronization with runtime-field preservation         | `JobDefinitionSeeder`       | `JobDefinitionSeederTest`                                                     | 93.5% line / 100.0% branch  |
| Canonical seed/dependency declaration                                | `JobDefinitionConfig`       | `JobDefinitionConfigTest`, `JobDefinitionSeederTest`, `StaticJobTopologyTest` | 99.4% line / 91.3% branch   |

Historical evidence: the earlier DAG-02 source passed its owner-approved local verification gate on 2026-10-12. This evidence does not cover the subsequent per-path/freshness correction:

- `nx run platform:test` — PASS after focused repair of Spring constructor selection and repository-proxy exception expectation;
- `nx run platform:coverage` — PASS, with every DAG-02 critical component above the 80% line/branch threshold;
- `nx run platform:build` — PASS;
- compact gate: `PASS P14-I2 required=3 pass=3 fail=0 unknown=0 missing=0 sources=exit_code`;
- owner attestation: `OWNER_VERIFIED P14-I2 verified_by=tanlocit9`, bound to summary SHA-256 `afacc8b02a7216de87631fbab178207dbe860bb869c3e560858a0478a2902255`.

The suite emitted known shutdown-hook Hikari warnings, and compilation reported the native-JPA unchecked warning tracked by TD-015; neither failed the gate. No CI, commit, merge, deployment, production, load, or dispatcher-runtime activation is claimed.

Historical source correction — 2026-10-12, superseded as the target design by the 2026-10-13 cohort revision: planner traversed nodes without dispatchable work, stopped occupied paths and deduplicated scopes. Explicit evaluation time and positive maximum snapshot age were added; tests were not run. This source does not enforce execution-cohort completion barriers. Earlier coverage below remains historical, not verification of the revised target.

Historical reconciliation for the 2026-10-12 source correction: only planner/result APIs and focused tests changed, without runtime activation or transport/schema changes. This does not describe the 2026-10-13 revised implementation blast radius; use the Cross-Service Blast Radius and revised DAG-02 requirements above. The referenced execution-log.md is absent; existing canonical evidence records are used. SQL output limits do not prove bounded scan cost; query-load evidence remains unclaimed.

Historical DAG-02 impact/source/test coverage matrix:

| Feature / criterion                                         | Source                                              | Executed tests                                        | Attributable coverage       |
| ----------------------------------------------------------- | --------------------------------------------------- | ----------------------------------------------------- | --------------------------- |
| Explicit persisted-definition scope                         | `DispatchScope`                                     | `DispatchPlannerTest`, `PlanningContractsTest`        | 100.0% line / 100.0% branch |
| Mutually exclusive backlog count contract                   | `BacklogCounts`                                     | `PlanningContractsTest`, `BacklogSnapshotServiceTest` | 100.0% line / 85.7% branch  |
| Timestamped bounded complete/incomplete snapshot            | `BacklogSnapshot`                                   | `BacklogSnapshotServiceTest`, `PlanningContractsTest` | 95.0% line / 83.3% branch   |
| Typed bounded planner result                                | `DispatchPlan`                                      | `DispatchPlannerTest`, `PlanningContractsTest`        | 100.0% line / 100.0% branch |
| Topology mapping, truncation, stale/duplicate scope failure | `BacklogSnapshotService`                            | `BacklogSnapshotServiceTest`                          | 100.0% line / 87.5% branch  |
| Roots, joins, backoff isolation, quotas and cursor fairness | `DispatchPlanner`                                   | `DispatchPlannerTest`                                 | 98.1% line / 87.5% branch   |
| Raw persisted aggregate identity/count contract             | `SchedulerBacklogGroup`                             | `PlanningContractsTest`, PostgreSQL repository test   | 100.0% line / 87.5% branch  |
| Read-only PostgreSQL backlog classification/projection      | `SchedulerOutboxRepositoryImpl.findBacklogGroups()` | `JobDefinitionClaimRepositoryPostgresTest`            | 100.0% line / 100.0% branch |

Implementation verification must use the confirmed Platform targets and receive approval before execution. Required evidence includes:

- code-review-graph impact analysis before shared API/configuration/persistence changes and change detection after edits;
- explicit reconciliation of Platform, Analyzer, Ingestor, Query Service, Console, shared contracts/libraries, persistence, configuration, tests, and operations;
- an impact-to-test matrix for every changed/directly impacted production path and acceptance criterion;
- independently attributable coverage of at least 80% line and 80% branch for topology validation/traversal, snapshot classification, planner selection, scoped candidate query, and integration/fallback components;
- DAG-01 tests for deterministic identity/mapping, multiple definitions per type, roots, joins, ancestors/descendants, duplicate/self/unknown/dangling edges, cycles, graph bounds, and stable export;
- DAG-02 tests for definition-specific ancestor closure, deterministic order, roots/joins, mapping/validation, explicit bindings and scoped capabilities, fail-closed bounds, immutable handoff and unchanged startup/outbox regression;
- DAG-03 tests for durable JobRun/scoped membership, dependency-first preparation, transaction/restart/idempotency, manual cutover and unchanged FIFO/guard behavior; no unsafe target route activation;
- DAG-04 snapshot/planner and PostgreSQL dispatcher tests for classification, closed membership and completion barriers, quotas/fairness, selected-scope querying, guard invocation for every candidate, READY/WAITING/BLOCKED, concurrent claim loss, lease expiry, token/instance fencing, attempt accounting, retry identity, publication acknowledgement, terminal non-reclaimability, underfill/refill, fallback, and legacy rows;
- bounded query-plan/load evidence before asserting a performance benefit;
- static documentation-consistency audit after documentation synchronization;
- approved targeted Platform test/coverage/build checks before any story is marked completed; CI/runtime evidence is required only when applicable to that story's declared acceptance and delivery path. No CI, deployment or runtime activation gate is added to the pure inactive DAG-02 handoff.

Aggregate project coverage, source presence, graph reachability, broad suite success, or Git/CI identifiers cannot substitute for story-attributable behavior evidence.

## Acceptance Criteria

### Canonical 2026-10-15 criteria

### DAG-01 — completed (historical evidence retained)

- [x] Static topology, mapping, deterministic traversal and cycle/duplicate/dangling validation have already passed the recorded DAG-01 gates; do not rewrite the attestation for subsequent changes.

### DAG-02 — static topology handoff

- [x] Reuse the DAG-01 validated graph to resolve target ancestors, stable job definition mapping and dependency-first topological order; multiple roots/joins, cycles, missing/duplicate definitions, deterministic output and bounded traversal covered by tests.
- [x] Produce an approved internal graph-to-dispatch handoff **without** adding JobRun schema/runtime outbox integration/metrics UI; version the contract and validate DAG-03 compatibility.
- [x] Inactive earlier snapshot/planner scaffolding is reconciled or documented as candidate for deprecation/removal with caller inventory; legacy scheduler/dispatcher builds and tests pass unchanged.

### DAG-03 — unified JobRun, DAG path and durable preparation

- [x] DAG-03.a extracts job-to-job edges from `configJson.dependsOnJobs` to the single typed, source-controlled static definition-level declaration; all current edges/definitions/strategies match, provider/resolver and callers are migrated compatibly, startup/outbox/guard regression passes and no SQL dependency graph is introduced.
- [x] `job_runs.id` is `jobRunId`, with durable target/mode/typed scope/date/path and immutable **scoped** run-step membership. Every step can be mapped to required predecessors, execution/outbox evidence and run identity after restart. No timestamp-based cross-step correlation.
- [x] All executable ancestor job definitions remain available. Cron/entry-target inventory is reviewed; under the approved DAG-03.d staging boundary all 32 schedules remain until DAG-04 proves safe admission and the owner selects terminal/standalone targets. DAG path resolves and enqueues dependencies before target without producing unsupported extra descendants.
- [x] Manual trigger cutover preserves committed-run idempotency/permissions; operator triggering and rejected-request audit are owner-deferred under TD-017 for this phase; preserve read APIs and return explicit authenticated HTTP 410 on old trigger/audit routes; obsolete `manual_job_triggers` table is dropped via **new forward-only migration after code cutover** (no data migration); prior Flyway migration files are untouched. No broken startup state during rollout.
- [x] Existing outbox FIFO/guard/claim/retry/fencing/publish behavior remains compatible; **enqueue order is not completion safety**. Any newly introduced target-run route is gated off unless existing guard or a proven safe admission check prevents downstream execution before upstream SUCCESS/closed membership.
- [x] Transaction, partial preparation, crash/replay, concurrent run, duplicate creation, zero-child, missing/failed work, and safe rollback tests pass with scheduled behavior preserved and manual API withdrawal explicitly verified under TD-017.

### DAG-04 — JobRun-aware planning and guarded outbox integration

- [x] Bounded PostgreSQL read snapshot includes closed run-step and child membership, terminal and published-but-unfinished evidence, separate outbox lease/eligibility/retry states, freshness, completeness and UNKNOWN reasons.
- [x] Planner selects earliest incomplete predecessor path, advances only on required predecessor SUCCESS + closed membership, respects joins and isolates businessGroup/businessDate/jobRunId; no implicit graph traversal beyond target.
- [x] The 100-item budget-75 trace verifies 75→25 upstream dispatch while children run, barrier WAIT, eventual downstream advance and unused quota going to other scopes.
- [x] Before every admission/claim, revalidate the selected JobRun cohort barrier, use DependencyRegistry READY/WAITING/BLOCKED and preserve atomic fenced publish/retry/ack. Bounded no-starvation fallback and legacy row compatibility tested, transferred [TD-014](../../technical-debt/014-dependency-aware-dispatch-verification-residue.md) evidence completed.
- [x] Targeted SQL query cost, concurrency, scope isolation (including planned SYMBOL and shared EXCHANGE/GLOBAL mapping), bounds and restart evidence are sufficient to activate DAG-04 safely; the full performance/metrics pack is owned by DAG-05.

### DAG-05 — measured evidence

- [x] Bounded read-only legacy-alias inventory for DAG-07 reports delivery/lease states, invalid/missing identities, conflicting run links and projected FK/message-index collisions; no cleanup is executed by DAG-05.
- [x] Versioned diagnostic SQL and safe bounded `EXPLAIN (ANALYZE, BUFFERS)` steps cover run steps, membership/completion, backlog, blocked/unknown causes, index usage and overcount prevention.
- [x] Dataset/window/environment-aware p50/p95/p99 planner/snapshot/claim durations, rows and buffers, DB calls, Hikari pool pressure, execution/publish throughput, comparisons and uncertain states are measured rather than guessed.
- [x] Definitions and limitations for OPS metrics are recorded; no premature UI or new stats persistence.

### DAG-05 — operator read-model acceptance (former DAG-06)

- [x] Graph-specific JobRun/path status, completeness, backlog, uncertain states and measured progress can be consumed through a bounded read contract/fixtures or approved API if necessary; no duplicate dashboard implementation.
- [x] OPS owns actual operator UI; worker RUNNING is reported only with actual worker timing evidence, never inferred from preparation-time child RUNNING.

### DAG-07 — legacy data cleanup

- [x] Bounded inventory reconciles every legacy alias, unresolved/collision case and delivery/lease state; source/caller ownership and rollout preconditions are recorded.
- [x] Forward migration normalizes validated aliases without losing intent/history, rewriting applied migrations, mutating JobRun membership or bypassing constraints. Invalid/ambiguous rows and active incompatible writers stop cutover.
- [x] Remaining alias count is zero before alias compatibility code is removed; actual-child FK identity is enforced, while ordinary NULL-JobRun and JobRun dispatch, status aggregation, attempts and retry/ack remain compatible.
- [x] Real PostgreSQL migration/rollback/data-preservation/concurrency tests, impact-to-test matrix, attributable >=80% line/branch coverage, complete recorded checks and synchronized rollout/recovery docs pass. Retained migration/purge evidence is separate from local verification.

### Every story

- [ ] Explicit blast radius/caller inventory, compatible source/schema/transport evolution, independent build/test/coverage and rollback, documented deprecation/removal gates, no half-implemented breaking dependencies on a future story.
- [ ] No persisted second graph authority, generic workflow engine, cache/recovery implementation, arbitrary provider scheduler or unrelated BFL backfill rollout is introduced.

## Risks and Stop Conditions — current

Stop and request owner input if:

- one stable static node cannot map unambiguously to current definitions without a persisted identity migration;
- topology and dataset dependency declarations materially disagree and selecting an authority changes product semantics;
- the approved group/date/run barrier expands into a whole-node or cross-cohort barrier, or authoritative cohort membership/correlation cannot be established from existing execution evidence;
- provider/resource quotas or advanced fairness become necessary for acceptable behavior;
- a snapshot query requires unbounded scans or a material schema/index migration without measured evidence;
- integration cannot preserve current claim/fencing, attempt, retry, BLOCKED, or legacy compatibility semantics;
- BFL persisted topology is promoted, requiring an explicit one-authority cutover decision.

## Rollback — canonical 2026-10-15

- **DAG-02:** inactive graph handoff may be rolled back without runtime/schema changes.
- **DAG-03:** disable target-driven JobRun preparation; preserve legacy scheduling and FIFO outbox until safe migration/cutover. **The dropped manual table cannot be restored without backup**, and no manual history migration is planned: document this irreversible data-loss consequence before executing its forward migration, and retain read APIs plus explicit authenticated HTTP 410 on deferred manual routes.
- **DAG-04:** disable JobRun-aware outbox selection and retain explicitly reviewed historic FIFO behavior, DependencyGuard, claim fencing and persisted records; never silently bypass an enabled cohort barrier.
- **DAG-05 (including former DAG-06):** diagnostics and bounded read-model consumers can be withdrawn without affecting claims or execution history.
- **DAG-07:** failed normalization rolls back atomically; after a successful strict-reader cutover, recover using the verified backup/artifact runbook with writers quiesced. Do not reverse FKs blindly, reset delivery state, rewrite applied migrations or purge history as rollback.
- Never roll back by deleting JobRun/outbox/execution data, modifying applied migrations, replaying unpublished work without idempotency, or inventing successful upstream completion.
