# Realtime Tick Foundation Flow

## Status

TICK-02 strict contract and TICK-03 finite archive/rebuild/bars/reconciliation are locally verified and `verification_pending`. TICK-01/TICK-04 are reactivated but `blocked` pending genuine VCI realtime evidence, TICK-03 delivery, and owner approval of material contracts. There is no active realtime ingestion flow yet.

## Implemented Foundation

```mermaid
flowchart LR
  Candidate["Already-normalized candidate facts"]
  Constructor["MarketTick.create"]
  StrictJSON["Canonical strict JSON"]
  Parser["Boundary parser"]
  Reject["Typed rejection"]
  Replay["Deduplicate + deterministic finite replay"]
  Batch["Bounded deterministic Parquet batches"]
  Publish["Injected immutable publisher"]
  Rebuild["Finite compaction + UTC bars + reconciliation"]

  Candidate --> Constructor --> StrictJSON --> Parser
  Parser -->|invalid| Reject
  Parser -->|valid| Replay --> Batch --> Publish
  Batch --> Rebuild
```

This is a shared finite-processing foundation, not a provider or Kafka runtime. The canonical contract requires exact camelCase fields, UTC timestamps, exact decimals, positive price/volume, and an `eventId` derived from immutable normalized trade facts. Same-identity retries retain the earliest `receivedAt` observation, so retry input order cannot alter replay or Parquet bytes. Replay order drives bounded content-addressed batches. Publication accepts injected ports, uses version-before-READY, and does not configure a service writer. Compaction, bars, and INTRA comparison require exact partition identity.

## Boundary Rejections

| Code                | Meaning                                                           |
| ------------------- | ----------------------------------------------------------------- |
| `INVALID_JSON`      | Bytes/text are not valid JSON.                                    |
| `INVALID_SHAPE`     | Top-level JSON is not an object.                                  |
| `MISSING_FIELD`     | A required canonical field is absent.                             |
| `UNKNOWN_FIELD`     | An alias, legacy, provider-specific, or unknown field is present. |
| `INVALID_VALUE`     | A value violates canonical type/range/normalization.              |
| `INVALID_TIMESTAMP` | Timestamp is malformed, naive, or not UTC.                        |
| `IDENTITY_MISMATCH` | Supplied event identity does not match canonical facts.           |

A provider adapter, if explicitly reactivated from technical debt, owns provider-frame interpretation and must either construct one canonical tick or reject the frame before transport. Shared code does not infer provider ordering, uniqueness, resume, correction, or late-event guarantees.

## Logical Archive Route

```text
realtime/ticks/source={source}/exchange={exchange}/trading_date={trading_date}/symbol={symbol}/archive_version={archive_version}/part={part}.parquet
```

The path is derived from shared configuration and is never a Kafka business field. A shared callable can publish a prepared batch through `ImmutableDatasetPublisher`, but no application/runtime writer exists. Persisted Parquet is validated, the immutable manifest precedes `READY.json`, and pre-READY failure preserves the prior pointer.

## Planned Live Flow After Gates

```mermaid
flowchart LR
  Operator[Private operator] --> API[Platform control API]
  API --> State[Desired state and audit]
  State --> Outbox[Transactional outbox]
  Outbox --> Control[Collector control topic]
  Control --> Collector[Always-on Ingestor collector]
  Evidence[Approved VCI evidence] --> Collector
  Collector --> Canonical[Strict MarketTick mapping]
  Canonical --> Archive[Bounded READY-last archive]
  Collector --> Heartbeat[Heartbeat and observed state]
  Heartbeat --> Platform[Platform visibility]
```

Platform controls desired state and visibility, not provider connection lifetime. The independently deployed Ingestor collector applies generation-fenced idempotent commands, owns VCI authentication/subscriptions/reconnect/drain, and reports observed state. Disable stops new subscriptions and drains accepted ticks before acknowledging the applied generation. This flow remains unimplemented until TICK-01 and TICK-03 complete and the evidence-derived TICK-04 contract receives owner approval.

INTRA-01 is a completed-session contract reference only and remains `verification_pending`. INTRA-04 is paused at `pending` with source/evidence retained; INTRA-02 and INTRA-03 remain `superseded`. TICK does not reactivate them or mark INTRA complete.

## No-Legacy Rule

TICK introduces no alias fields, fallback topic/path, dual-read DTO, permissive parser, Proto3 migration, or historical rewrite. Existing INTRA and unrelated signal/indicator/Parquet compatibility is untouched.

## Source Links

| Area                                       | Path                                                                                                          |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------- |
| Shared contract/replay                     | [`libs/py-common/py_common/market_ticks.py`](../../../libs/py-common/py_common/market_ticks.py)               |
| Shared archive/rebuild/bars/reconciliation | [`libs/py-common/py_common/market_tick_archive.py`](../../../libs/py-common/py_common/market_tick_archive.py) |
| Shared path builder                        | [`libs/py-common/py_common/config/paths.py`](../../../libs/py-common/py_common/config/paths.py)               |
| Shared path config                         | [`configs/shared/s3-paths.yaml`](../../../configs/shared/s3-paths.yaml)                                       |
| Phase roadmap                              | [`docs/plans/TICK-realtime/README.md`](../../plans/TICK-realtime/README.md)                                   |
| Supporting plan                            | [`docs/plans/TICK-realtime/README.md`](../../plans/TICK-realtime/README.md)                                   |
