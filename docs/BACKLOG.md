# Omni backlog

Identify the owner, inspect existing plans and source, bound the outcome and data
impact, and get an explicit scheduling decision before promoting an idea. The
suggested keys are provisional.

| Idea                                             | Reuse and smallest useful evidence                                                                                                                                                |
| ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Data Correctness Test Suite (DQI)                | Extend DAG, IND and MSI fixtures with duplicates, reordered events and interruption around Parquet, proof commits, READY and offsets. Extract shared fixtures after repeated use. |
| Pipeline Benchmark (BEN)                         | Extend OPS-01 stage timing. Compare arrival, lag, throughput, time-to-READY, RSS, provider latency and bytes rewritten against a held-out drain.                                  |
| Dividend Intelligence (DIV)                      | Reuse dated listings. Distinguish announcement, ex-date, payment and revisions. Check net yield, liquidity and double-counting against adjusted returns.                          |
| Historical Strategy Evaluation and ETF/DCA (BKT) | Reuse MSI cutoff rules. Compare ETF DCA, lump sum and dividend timing with dated cash flows, fees, XIRR, drawdown and VNINDEX.                                                    |
| Sector Synchronization (SEC)                     | Reuse Sector Wave/Transition and dated membership. Compare out-of-sample breadth, relative strength and lagged returns.                                                           |
| Market Regime (REG)                              | Compare adaptive regimes with a fixed-cycle hypothesis and a naive baseline. Keep forward labels out of input features.                                                           |
| Covered Warrant Intelligence (CW)                | Inventory terms, conversion ratios and expiry. Verify IV, Greeks and scenario sensitivity using observed underlying prices and documented assumptions.                            |
| Broker Recommendation (BRK)                      | Acquire timestamped entries, targets and stops. Evaluate ambiguous fills and excursions through the strategy replay scope.                                                        |
| Derivatives Intelligence (DRV)                   | Align sessions, basis, rolls and expiry before testing matched controls for spot effects.                                                                                         |
| Portfolio Intelligence (PFM)                     | Specify versioned market-analytics exports for Personal Hub. Keep private holdings, transactions and FIRE modeling within Personal Hub.                                           |
| Rust Parquet Writer (RWR)                        | Reuse WRK and IND measurements. Compare same-key serialization, memory and bytes rewritten before selecting an embedded or external writer.                                       |

Other discovery includes fundamentals, news, commodities, macro, other markets,
ML and Polars. Require dated inputs, coverage and a reproducible baseline before
planning. Treat execution-history export and restore rehearsal as prerequisites
for any retained archival decision. The [source reconciliation](archive/reviews/roadmap-review-2026-12-30/source-review.md)
records overlap, current evidence and open gates.
