# TICK · Realtime Per-Tick Market Data Implementation Plan

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

## Current scheduling override — 2026-10-07

This plan is retained design/historical evidence, deferred under [TD-011](../../technical-debt/011-deferred-observability-capacity-and-realtime.md). It is not an automatic next phase. The canonical registry preserves implementation/evidence states but requires owner reactivation. Delivery/dependency wording below is historical proposal context, not authorization to start. Correctness/offset/provider risks remain separately eligible focused fixes; do not require a full logging rollout before data-loss remediation.

Historical evidence status (retained; scheduling deferred): TICK-02 strict contract and TICK-03 provider-independent archive/rebuild are locally verified and `verification_pending`. On 2026-09-13 the owner reactivated TICK-01/TICK-04 for a VCI-first live collector plan. TICK-01 remains `blocked` pending genuine realtime provider evidence; TICK-04 remains `blocked` pending completed TICK-01/TICK-03 and owner approval of evidence-derived contracts. Canonical schedule lives in [`docs/plans/TICK-realtime/README.md`](README.md).

## Goal

Create a deterministic per-tick foundation without assuming undocumented provider behavior or implementing a live transport before provider evidence exists.

## Outcome

Shared Python now provides the strict canonical `MarketTick` and finite provider-neutral archive processing: normalized deterministic Parquet, bounded content-addressed micro-batches, injected immutable publication, deterministic compaction/rebuild, duplicate-safe UTC one-minute bars, and exact-partition completed-session reconciliation against INTRA-01 normalized trades. No WebSocket/API adapter, Kafka producer/consumer, configured service writer, signal runtime, or provider capability is implemented or claimed.

If provider/live work is explicitly reactivated, provider discovery is its first gate. It must establish connection/authentication, subscription limits, exchange coverage, identity, sequence/order, timestamps, reconnect/resume, corrections, duplicates, late events, rate limits, and conditional fields. This deferred scope does not block TICK-02/TICK-03 evidence reconciliation.

## Dataset Outputs

The shared logical archive route is:

```text
realtime/ticks/source={source}/exchange={exchange}/trading_date={trading_date}/symbol={symbol}/archive_version={archive_version}/part={part}.parquet
```

The shared callable prepares immutable micro-batch parts, never per-tick writes. It accepts the existing `ImmutableDatasetPublisher` rather than application settings, validates persisted canonical Parquet, publishes a content-addressed version manifest, and replaces `READY.json` last. Failure before that final replacement preserves the previous pointer. No service invokes or owns this publication runtime yet.

## Metadata Outputs

When explicitly invoked with injected ports, publication emits an immutable per-partition version manifest and `READY.json`. It never writes canonical `_metadata/metadata.json`; `SYNC_METADATA` remains its only writer.

## Algorithm Feature Outputs

- `DIRECT`: canonical finite ticks and one-minute UTC event-time open/high/low/close, volume, trade value, and tick count.
- `DERIVED`: count, volume, value, open, and close reconciliation differences with aggregate `READY`/`WARNING`/`REJECTED` status.
- `CONDITIONAL`: aggressor side, depth, conditions, corrections, and other provider-dependent features remain absent.

## Algorithms Unlocked

The foundation makes deterministic replay/deduplication independently testable. Live bars, short-horizon momentum, intensity, sector features, anomaly detection, and realtime confirmation remain pending provider/runtime work and are not claimed as available.

## Canonical MarketTick JSON

Exact field set:

```json
{
  "schemaVersion": 1,
  "eventId": "mt_<sha256>",
  "source": "provider-a",
  "exchange": "HOSE",
  "symbol": "HPG",
  "marketTimestamp": "2026-09-11T02:15:01.123456Z",
  "receivedAt": "2026-09-11T02:15:01.148456Z",
  "price": "28.5",
  "volume": "100",
  "tradeId": "optional-provider-trade-id",
  "sequence": 10
}
```

Rules:

- JSON is strict: exact camelCase names, no aliases, no unknown fields, no coercion, and schema version 1 only.
- `source` is normalized lowercase; exchange and symbol are normalized uppercase before model construction.
- event and receive timestamps are timezone-aware UTC instants serialized at microsecond precision.
- price and volume are positive exact decimals serialized canonically as strings.
- `tradeId` and `sequence` are optional because provider guarantees are unknown; absence is explicit, not synthesized.
- `eventId` is SHA-256 over canonical source, exchange, symbol, event time, price, volume, trade ID, and sequence. Receive time is excluded so redelivery does not create a new identity.
- a supplied identity that does not match canonical facts is rejected.

Boundary rejection categories are `INVALID_JSON`, `INVALID_SHAPE`, `MISSING_FIELD`, `UNKNOWN_FIELD`, `INVALID_VALUE`, `INVALID_TIMESTAMP`, and `IDENTITY_MISMATCH`. Provider adapters must map provider frames to the canonical constructor before serialization; raw provider payloads never pass as permissive canonical ticks.

Finite replay deduplicates by event identity, retains the earliest `receivedAt` observation when retries of the same event differ only by arrival time, and sorts by event timestamp, available sequence, then event identity. This makes replay and archive bytes independent of retry input order. It is a deterministic rebuild rule, not a claim of provider delivery order and not a substitute for a future correction/resume policy.

## Provider Capability Gate

The 2026-09-13 reactivation is historical; TICK-01 retains its blocked evidence state and is now deferred pending a fresh owner decision. The INTRA vnstock completed-session/history endpoint is not evidence of live capability. Owner-reviewed documented or observed realtime evidence must answer:

| Capability                         | Required evidence                                                                  |
| ---------------------------------- | ---------------------------------------------------------------------------------- |
| Connection/auth                    | protocol, endpoints/environments, credential lifecycle, handshake/failure behavior |
| Subscriptions                      | limits, batching, exchange/symbol coverage, session scope                          |
| Identity                           | trade-ID presence, uniqueness scope, reuse/reset behavior                          |
| Sequence/order                     | presence, scope, monotonicity, gaps, ordering guarantees                           |
| Timestamps                         | source clock, precision, timezone, correction behavior                             |
| Reconnect/resume                   | cursor/token, replay window, snapshot/resubscribe, gap detection                   |
| Corrections/duplicates/late events | message representation and provider guarantees                                     |
| Rate limits                        | connection/message/subscription limits and required backoff                        |
| Conditional fields                 | exact mandatory/optional semantics for IDs, sequence, side, conditions, depth      |

Current source-inspection evidence (2026-09-13) is intentionally insufficient to pass the gate:

| Evidence class             | Finding                                                                                                                                                                                                                                                                                                                  |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Installed-package behavior | Ingestor's installed `vnstock` 4.0.2 VCI intraday implementation uses an HTTPS POST to `market-watch/LEData/getAll`, with `symbol`, `limit`, and `truncTime`; its mapping includes `truncTime`, `matchPrice`, `matchVol`, `matchType`, and `id`. This is package implementation evidence, not an official VCI guarantee. |
| Repository observation     | INTRA calls `Quote(..., source="VCI").intraday(...)` and follows finite `last_time`/`truncTime` pages for a completed session. It does not observe or prove a live subscription.                                                                                                                                         |
| Not established            | Authorized realtime availability; WebSocket/SSE/streaming/polling contract; authentication lifecycle; exchange coverage; trade-ID uniqueness; sequence/order/gaps; event-clock semantics; reconnect/resume; corrections/cancellations; duplicates/late events; limits/backoff; and mandatory/conditional live fields.    |

No provider network call was made, no credentials were accessed, and no market-session behavior was observed during this evidence pass. Future evidence must identify source/version/date and conditions; redact credentials, tokens, cookies, account/customer identifiers, and unrelated payload data; include only minimum representative success/failure frames; and separate official guarantees from observations. The full capability-by-capability matrix and exact next action are maintained in the canonical phase file.

TICK-01 remains `blocked`, and TICK-04 remains `blocked` and unimplemented. Unknowns are not filled with assumptions in shared code or inferred from the INTRA endpoint.

## Provider-Independent Archive and Rebuild

Canonical archive rows preserve exact decimal values as canonical strings, UTC microsecond timestamps, optional trade/sequence values, and exact source/exchange/symbol/trading-date identity. Input ordering, exact duplicates, and same-identity retries with different arrival times cannot alter Parquet bytes; the earliest observed arrival is retained deterministically. Batches are bounded by tick count and identified from their bytes. Compaction accepts finite non-empty parts only, rejects mixed identities or conflicting duplicate `eventId` rows, collapses exact duplicates, and sorts by event time, sequence availability/value, then identity.

One-minute bars floor `marketTimestamp` in UTC and use deterministic event ordering for open/close. Completed-session reconciliation requires exact source/exchange/symbol/trading date and reuses existing intraday relative thresholds for counts, volume, value, open, and close. This is a finite comparison callable, not a provider correction or live completeness policy.

## Historical Provider and Runtime Proposal

The approved planning sequence is:

1. Obtain and approve TICK-01 VCI realtime evidence, including protocol, authentication, subscriptions, identity/order, timestamps, reconnect/resume, corrections, late events, limits, and redacted frames/failures.
2. Complete TICK-02/TICK-03 delivery evidence, including CI/PR and configured archive publication.
3. Approve the evidence-derived TICK-04 contract; unknown provider guarantees remain stop conditions.
4. Add Platform-owned desired-state persistence and a private operator enable/disable/status API with authentication, idempotency, optimistic concurrency, and audit.
5. Publish generation-fenced collector control commands atomically through the existing Platform outbox/Kafka pattern; never browser-to-Kafka.
6. Add an independently deployed, always-on Ingestor collector that owns the VCI connection, subscriptions, canonical mapping, bounded buffering, reconnect/resume, graceful drain, and TICK-03 archive publication.
7. Report heartbeat and observed state to Platform, distinguishing desired from observed state and sanitizing errors/secrets.
8. Add evidence-derived broker, control concurrency, restart/recovery, reconnect/gap/correction, configured storage, provider-session, deployment, and production checks.

INTRA-01 is only the locally verified completed-session batch reference. It remains `verification_pending`; INTRA-04 is paused at `pending` with source/evidence retained; INTRA-02 and INTRA-03 stay `superseded`. No INTRA completion or reactivation is implied.

## No-Legacy Policy

“Remove legacy” applies only to compatibility introduced by TICK. TICK introduces no alias fields, fallback topic/path, dual-read DTO, permissive parser, or historical rewrite. It does not remove existing INTRA or unrelated signal, indicator, or Parquet compatibility.

The superseded PROTO-03 Proto3 dual-read migration is not reactivated. No tick proto is added because current repository evidence does not establish a canonical tick-proto route independent of PROTO-03. Strict JSON remains valid. Generated files under `libs/contracts/gen` are never edited.

## Contract Impact

| Contract area                        | Decision                                                                                                                                                                       |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Kafka or service-to-service protobuf | Unchanged in this increment. No topic or runtime payload exists. If later added, both sides and docs change atomically and messages carry logical identity, not storage paths. |
| Object-storage JSON manifests        | Unchanged in this increment. Future archive publication must preserve immutable-version-before-READY semantics and prior READY on failure.                                     |
| Storage path/dataset ownership       | Changed by reserving one canonical logical archive-part path in shared config/builder. Runtime ownership remains pending.                                                      |
| Public Java/Python API               | New public shared Python domain/parser/replay API; no Java API change.                                                                                                         |
| Configuration/environment contract   | Shared logical path configuration changes. No environment variable, secret, credential, provider, topic, or deployment configuration is added.                                 |

## Repository Guidance Updates

Reviewed `AGENTS.md`, `CLAUDE.md`, and `.roo/rules`. No guidance change is required because existing guidance already mandates shared Python placement, shared logical path builders, no physical paths in Kafka, no generated-contract edits, impact analysis, and READY-last publication. Canonical roadmap, Kafka/data/flow documentation, and docs indexes are synchronized.

## Verification

TICK-02 focused tests cover strict validation/rejection, canonical identity, decimal normalization, deterministic earliest-arrival selection for same-identity retries, replay ordering, duplicate collapse, alias rejection, and shared YAML path composition.

TICK-03 adds focused tests for deterministic bytes/order, bounded batches, reordered parts, duplicate collapse, empty/mixed rejection, repeated publication identity, pre-READY failure safety, UTC one-minute bars, and reconciliation ready/warning/rejected/date mismatch.

Owner-authorized local verification passed again on 2026-09-13:

```text
nx run py-common:lint
nx run py-common:test  # 127 passed, 8 existing deprecation warnings
nx run py-common:build
```

The expanded suite includes deterministic earliest-arrival selection and identical Parquet bytes for reordered same-identity retries. Earlier attributable formatting and canonical-Parquet issues remain resolved. CI, PR/commit, configured archive-publication, and production evidence remain unresolved for TICK-02/TICK-03. TICK-01 source inspection does not satisfy provider capability validation, and no TICK-04 Kafka/runtime evidence exists; both increments remain blocked. Code-review-graph impact and post-edit change detection are static analysis, not substitutes for active delivery gates.

## Acceptance Criteria

- TICK-02 and TICK-03 are `verification_pending`; TICK-01 and TICK-04 retain `blocked` evidence states and are now deferred and ineligible for implementation until their recorded gates are satisfied.
- TICK-03 local checks pass but it remains incomplete until CI/PR evidence exists.
- One strict canonical JSON model rejects aliases, extras, coercion, invalid UTC timestamps, and identity tampering.
- Identity and replay behavior are deterministic and duplicate-safe without inventing provider guarantees.
- One canonical logical archive path is configured and built by shared Python code.
- No provider adapter, WebSocket, topic, producer/consumer, proto, generated edit, configured archive runtime, provider capability, or historical rewrite is currently claimed; these become implementation scope only after TICK-01 evidence and owner approval.
- INTRA statuses and unrelated compatibility remain unchanged.
- Roadmap, supporting plan, canonical data/flow docs, and documentation indexes agree.
- Required Nx checks and CI/PR evidence are recorded before TICK-02/TICK-03 completion; deferred provider/runtime evidence is required only after explicit reactivation of TICK-01/TICK-04.

## Field/DTO Inventory and Bounded Delivery — 2026-10-07

Design inventory, not a claim that fields are missing from source or already implemented. [Cross-plan register](../../references/002-planned-field-dto-impact.md) defines ADD/REUSE/SEMANTIC/DERIVED/UNRESOLVED and LOW/MEDIUM/HIGH impact. Exact names/types/nullability/defaults/transport must be reconciled with source before code or migration. Existing statuses, dependencies and owner gates remain unchanged.

| Surface                        | Field/DTO change                                                                                                                     | Impact and behavior                                                                                                                                  |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| MarketTick JSON                | Existing canonical fields in this plan, including tradeId/eventId/receivedAt and provider-defined event identity/time/numeric values | HIGH cross-service/logical identity; use the exact canonical contract below, not an invented provider field. Missing guarantees stay evidence-gated. |
| Archive/rebuild/reconciliation | Logical partition, exact version, bounded archive/replay and validation evidence                                                     | HIGH persisted ordering/dedup behavior; preserve strict schema and immutable publication.                                                            |
| Live control/provider adapter  | Provider-derived DTOs, authentication/subscription/reconnect fields                                                                  | UNRESOLVED, HIGH; no shape or runtime authorization without provider evidence.                                                                       |

Small tasks after owner reactivation: provider evidence → strict contract/identity reconciliation → finite archive/replay → one bounded live-adapter/control slice → deployment/runtime verification. Live transport is separate from provider-independent source/evidence work.
