# Conversation backlog compared with main

Read [baseline](baseline.md) first. These are questions for source review, not findings of missing functionality. Numbers 033–042 from discussion are search aliases only. Do not allocate them automatically.

## Reconcile existing work first

| Discussion | Evidence at the snapshot | Local decision or acceptance example |
| --- | --- | --- |
| Exchange transfers and historical prices | 030 I11/I12, listing diagnostics in aa3c148 | Trace VSDC → Platform → EOD command. Test a synthetic transfer before, on and after the boundary, a closed session and unknown history. Confirm provider filtering and read paths follow the dated listing. |
| Indicator corrections and cache | 032, 36bfe3c, 85d6773, TD-019 | Correct an old accepted EOD row in fixtures. Compare incremental and clean replay through MACD warm-up, signals, outcomes and cached queries. Record stale descendants. |
| Market Structure | 031, d6de902, 737723f, 9eb117b | Separate research, versioned publication, ACB-only runtime and future scanner. Trace original-price evidence, V31/V32, flags, outbox isolation, correction replay and alert episodes. Check point-in-time inputs against future leakage. |
| Backfill and Requests | 028 on hold, 030, 027, [PR 49](https://github.com/tanlocit9/omni/pull/49) | Compare merged paths with PR-only changes. Preserve multi-day drag selection. Check backend graph edges, timing, stage counts, calendar and return percentage units. Avoid a second planner. |
| Scaling writes | P12 deferred, P15-I2 narrower | Map each topic to physical write keys, locks, offsets and proof ownership. Measure independent-key concurrency versus same-key serialization. Separate batching, replica scaling and optional embedded/external Rust writer from existing Python design. |
| Operations | P5-I4, P11, P13, TD-018/020 | Verify Compose sync → READY → query, persistence across recreate, recovery, poison records, scan budget before object reads and Parquet health. Check existing Grafana panels before adding dashboards, tracing or SLOs. |
| Migrations | Registry present despite [PR 47](https://github.com/tanlocit9/omni/pull/47) | Compare content, not PR state. Record resolved pgJDBC, compatible Boot set, Kafka replay/rollback and RustFS S3 version semantics. No cutover. |

## Candidate outcomes from discussions

| Alias | Question to answer | Smallest useful output and reuse check |
| --- | --- | --- |
| 033 Correctness | Does restart preserve one logical result? | Inject failures after Parquet read/write and before completion, duplicate or reorder delivery, fail the DB commit. Assert work/attempt lineage, committed proof before READY and safe offsets. Reuse 030 and TD-019 fixtures. |
| 034 Capacity | How long will a backlog take to drain? | Extend P13/P12 measurements with arrival and completion rates, lag, in-flight, p95 time-to-READY, peak RSS, provider latency and bytes rewritten. Validate predictions against a held-out run, flag non-draining queues. |
| 035 Corporate actions | Can cash distributions be reproduced? | Separate announcement, ex-date, payment, splits and revisions. Check net yield, liquidity and recovery windows without double-counting adjusted returns. Reuse listing identity. |
| 036 Strategy evaluation | Can two strategies share one replay engine? | Compare ETF DCA, lump sum and dividend timing with dated cash flows, fees, XIRR and drawdown. Reuse 031 cutoff rules and benchmark against VNINDEX. |
| 037 Sector research | Which sectors move together or lead? | Reuse Sector Wave/Transition and dated membership. Compare breadth, relative strength and lagged returns out of sample. |
| 038 Regimes | Are cycles stable outside the sample? | Test adaptive regimes against a fixed four-year hypothesis and a naive benchmark. Keep forward labels out of features. |
| 039 CW Radar | Is warrant pricing explainable? | Inventory terms, conversion ratios, expiry and underlying prices. Report IV, Greeks, break-even and scenario sensitivity with assumptions. |
| 040 Broker evaluation | Are recommendations executable? | Import timestamped entry, target and stop ranges. Define ambiguous fills, excursion and benchmark results using 036. |
| 041 Derivatives | Does expiry affect spot? | Align contracts, sessions, basis, rolls and matched control dates before event studies. |
| 042 Portfolio integration | What belongs outside Omni? | Specify versioned market analytics exports. Keep private holdings, transactions, liabilities and FIRE scenarios in Personal Hub. |

## Keep for discovery

- Revisit P8/P9 confirmed trend, intraday confirmation and Telegram digest after provider quality checks. Separate realtime collector eligibility from post-close data.
- Explore fundamentals, news waves, commodities, macro, other markets and ML only with dated source availability, coverage and evaluation criteria.
- Check execution-history export, restore rehearsal and proof reconciliation before any archival deletion. File presence alone cannot establish READY.
- Compare Polars on measured workloads. Keep Polycheck, ContractKit, Rust writer and agent tooling separate from product delivery. Inventory existing model routing, parallel review and UI checks before proposing tooling.
