# Intraday EOD Flow

Historical local acceptance (2026-11-01): **DAG-08 and DAG-09 completed**.
See [source-bound checks, coverage and rollout rehearsal](../../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
This November 1 checkpoint predates the [DAG-10 session-scope completion](../../references/019-i10-review-20261111.md#november-24-owner-verified-completion).

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).

## Scope

INTRA-01 synchronizes normalized trades only for source VCI across HOSE, HNX, and UPCOM,
every active symbol on each configured exchange, and the latest completed weekday
selected after configured close. Bars, features, sector aggregation, Console, and
realtime processing are excluded.

## Flow

```mermaid
sequenceDiagram
  participant P as Platform
  participant K as Kafka
  participant I as Ingestor
  participant V as vnstock Quote/VCI
  participant S as MinIO

  P->>P: Select active symbols for each configured Vietnam exchange after close
  P->>K: topic-sync-intraday-eod per symbol/date
  K->>I: IntradayEodJobMessage
  loop last_time/truncTime cursor
    I->>V: Quote.intraday for exact session
    V-->>I: trade page
  end
  I->>I: Normalize UTC, validate ICT local date, deduplicate/reconcile
  I->>S: Write immutable symbol-partition Parquet
  I->>S: Read back and validate
  I->>S: Write/read immutable symbol-partition version manifest
  I->>S: Replace symbol-partition READY.json last
  I->>K: terminal topic-sync-job-status
```

The Kafka message contains logical domain identity only. Ingestor resolves storage
through shared builders backed by `configs/shared/s3-paths.yaml`. Following EOD
ownership, `(provider, exchange, trading_date, symbol)` identifies one partition at
`intraday/trades/provider={provider}/exchange={exchange}/trading_date={date}/symbol={symbol}/trades.parquet`.
Each symbol owns an independent READY pointer. Each provider timestamp is converted to
`Asia/Ho_Chi_Minh` and its local date must equal the requested `tradingDate`; the
persisted timestamp remains UTC. No holiday or session-segment validation is performed.
An empty/unavailable symbol, cursor ambiguity, a VCI response at or above
30,000 rows, conflicting provider ID, local-date
mismatch, reconciliation rejection, or storage validation failure produces an error
status and does not replace that symbol's existing READY pointer.

## Correction Window

For seven calendar days after the trading date, a complete corrected provider snapshot
may produce a new immutable version. Identical bytes retain the same SHA-256 identity.
The immutable manifest is keyed by its own digest, so two executions with
identical bytes preserve distinct provenance. Resolve the accepted manifest
through `READY.json.manifestPath`.
No prior immutable object is mutated or deleted, and READY changes only after candidate
validation succeeds. Objects from the former shared provider/exchange/date READY layout
must be republished into symbol-level partitions; consumers do not fall back to the old
layout.

The artifact pointer records publication. Analyzer's active PostgreSQL-only
intraday resolver reports `MISSING_POSTGRES_INTRADAY_PROOF` until a supported
registration contract is available. See [INTRA](../../plans/INTRA-intraday/design.md#december-6-merge-verification).
