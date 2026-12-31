# Indicator verification, 2026-12-31

The [owning records](increments.md) govern selection. The local checks below
cover the [design](design.md#verification) on synthetic inputs at `d0c7e4c`
with the working-tree tests. No retained data or service was used.

## IND-01 replay

[Analyzer tests](../../../apps/analyzer/tests/test_indicators.py) check pinned
EOD lineage, exact dates, repeat writes and date-local corrections through
`IndicatorJobHandler`. The new unit-slope fixture checks 15 history lengths.
MA20 and MA50 use fixed windows. Recursive RSI14 seeds on observation 14 in
the pinned library, averaging the non-null gains. MACD starts at 26 and its
signal and histogram at 34. The Ichimoku implementation requires 52 rows for
any output, including Tenkan and Kijun. Span B first appears at 78. Chikou
remains unavailable at each cutoff.

`test_pinned_parquet_replay_cohorts` uses 120 synthetic weekdays from
2026-01-01 with a seven-row price perturbation. The first case calculates the
last day for 16 separate files. The second replays 16 distinct dates in one
file, repeatedly merging prior output. Elapsed time covers in-memory Parquet
decode through encode. Read counts include previous output.

| Cohort         | Rows read / written | Bytes read / written | Elapsed p50 / p95 ms | Compute p50 / p95 ms |
| -------------- | ------------------- | -------------------- | -------------------- | -------------------- |
| Separate files | 1,920 / 16          | 120,750 / 193,024    | 30.96 / 37.52        | 16.84 / 21.22        |
| Same file      | 2,040 / 136         | 299,604 / 192,087    | 30.82 / 40.63        | 12.66 / 19.26        |

Queue, peak process memory, registration and time to READY still require a
matched isolated stack. Downstream correction propagation remains under
[TD-019](../../technical-debt/019-historical-recalculation-and-outcome-invalidation.md).

## IND-03 cache

The [manager suite](../../../apps/query-service/tests/test_manager.py) exercises
actor isolation, concurrent requests, version changes and unavailable bytes.
The new test uses the real resolver and DuckDB with a mocked readiness document,
object stat and bound Parquet read. One cold query took 107.17 ms. Five warm
requests took 45.91–47.14 ms including polling, each with a fresh metadata
read and object stat and zero additional Parquet reads. Missing READY failed
before loading. A different partition missed, and both mutable requests loaded
again. Representative traffic and live storage behavior remain unmeasured.

## IND-02 offline comparison

The same-file candidate reads 120 rows (7,545 bytes) once and writes 16 rows
(12,723 bytes) once. The test compares decoded dates, input fingerprints,
nulls and all numerical values at 1e-12 tolerance, excluding calculation
timestamps. Full-history reuse requires masking pre-52 Ichimoku outputs and
all cutoff Chikou values. The fixture SHA identifies local bytes only.
Keep the production writer unchanged pending IND-01 and per-date registration,
retry, failure preservation and READY proof for grouped writes.

## Executed checks and impact

`IND-20261231` passed five local checks with Nx cache disabled. Run the
Analyzer and Query tests with `--args="-s"` to display measurements.

| Nx target                             | Result                                         | Component line / branch coverage                                           |
| ------------------------------------- | ---------------------------------------------- | -------------------------------------------------------------------------- |
| `analyzer:test`                       | 585 passed                                     | Indicator calculation 97.10% / 90.62%, handler 100% / 100%                 |
| `query-service:test`                  | 152 passed                                     | Manager 98.14% / 86.11%, storage 91.03% / 81.03%, security 88.37% / 83.33% |
| `py-common:test`                      | 566 passed, 5 broker integration tests skipped | Storage atomic work 100% / 100%                                            |
| `analyzer:lint`, `query-service:lint` | Both passed                                    | Ruff and format checks                                                     |

Query coverage used `PYTEST_ADDOPTS` with `--cov=app --cov-branch` and XML
output. Percentages cover each file across its suite. Test fixtures exercise
Analyzer, Query Service and existing shared helpers. The
[Indicator flow](../../architecture/flows/003-indicator-signal.md) still uses
Platform admission and PostgreSQL readiness. Synthetic EOD bypasses Ingestor.
No Console or service API, Kafka message, shared library, persistent schema,
data lake layout, configuration, deployment or operational procedure changed.
