# Omni Cross-Service Contracts

## Current compatibility boundary - November 19

Canonical protobuf schemas remain under `proto`; generated Java/Python output is
build output and is never hand-edited. Producers, consumers and fixtures evolve
together through the declared contracts targets.

`NormalizedListingBatch` defines the current Ingestor-to-Platform listing
handoff. `ReviewedListingBatch` remains available for replay of version 1. The
JSON transport is documented in the
[Kafka contract](../../docs/contracts/001-kafka-contracts.md#topic-import-listings).

The bounded goals API is owned by Platform, not by these protobuf definitions.
Its new dataPolicy replaces HTTP rerun/force and travels through the existing
metadata envelope as backfillPolicy.dataPolicy plus verifyEodParquet. No protobuf
field number/topic/schema change was introduced by that policy revision.
Previously emitted worker commands retain their existing adapters and semantics.

PostgreSQL-only readiness, frozen work/attempt/version identity and unified terminal
completion remain the current contracts; a generated schema or registration alone
is not READY. See [Kafka ownership](../../docs/contracts/001-kafka-contracts.md),
[policy compatibility](../../docs/references/013-backfill-attempt-and-data-policy.md)
and [completion](../../docs/references/018-i10-worker-completion.md).
The focused policy suite does not replace contracts generation/toolchain checks
or establish full DAG-10 acceptance.

This Nx project owns Omni's versioned Protocol Buffer schemas for Kafka and other service-to-service boundaries.

## Source and generated output

- Canonical schemas: `proto/**/*.proto`
- Generated Java build output: `gen/java`
- Generated Python build output: `gen/python`

Generated files are disposable, ignored build artifacts and must not be committed or edited manually. `nx run contracts:generate` recreates both language trees from the canonical schemas. `nx run contracts:test` depends on generation automatically, and consumer build/package targets must depend on `contracts:generate` when they begin compiling these types.

The repository pins the Buf CLI in `package-lock.json`. Generation runs locally
through the repository-owned wrapper and Buf's `protoc_builtin` Java/Python
generators, using a compatible `protoc` installed on `PATH`. Local development
and CI must supply that compiler; npm installation alone does not install it.
Use the same compiler version when comparing generated output. No remote
generation service or `grpc-tools` npm dependency is required.

## Commands

Run all commands from the repository root:

```text
nx run contracts:format
nx run contracts:lint
nx run contracts:test
nx run contracts:breaking
nx run contracts:generate
nx run contracts:generate-check
```

`generate-check` performs two clean generations and fails if their output hashes differ. It compares generated trees directly without relying on a repository snapshot of derived output.

`breaking` requires `CONTRACTS_BASE_SHA` to contain a full, nonzero commit SHA.
CI supplies the PR base SHA or the previous push SHA; manual dispatch requires an
explicit baseline. For local use, resolve the intended previous revision first
and set that environment variable before running the target. The check looks for
`libs/contracts` and then the historical `contracts` directory at that exact SHA.
A missing commit or module fails the check; schema compilation is never reported
as compatibility validation. The target is uncached because the baseline changes
independently of the working tree. See the [CI policy](../../docs/development/004-ci-quality-gate.md).

This increment defines contracts only. Existing JSON Kafka producers and consumers are migrated through adapters and compatibility tests in later increments.

## MSI-29 Scanner and Chart read fixture

[`fixtures/market-structure-scanner-v1.json`](fixtures/market-structure-scanner-v1.json)
is the shared synthetic HTTP fixture for the Console and Query Service reader
validators. The file contains one Scanner response and its corresponding Chart
responses. A Chart requires an exact match for instrument, listing, accepted
business date, cutoff instant, analysis version and upstream EOD version.
Cutoffs use seconds and at most three fractional digits with a `Z` or explicit
offset. Each data version is a `sha256:` identifier followed by 64 lowercase
hexadecimal digits. The fixture tests JSON read semantics without changing
protobuf schemas, starting a service or granting `READY`.

## DAG-10 paired private HTTP fixture

`fixtures/output-readiness-page-v1.json` is shared by Platform
`OutputReadinessProviderTest` and py-common `test_output_readiness`. It freezes the
private readiness page shape, exact coverage, snapshot/canonical identity and NULL
historical provenance. Pages allow at most 200 items and 4 MiB UTF-8 bytes;
`nextOffset` equals request offset plus returned item count. Byte-bounded pages may
be shorter than the requested limit. Keep revision fixed across pages and fail
closed on invalid/non-progress cursors. This fixture is an internal HTTP JSON
contract, separate from Kafka/protobuf; it does not change registration bounds.
`contracts:test` also requires generated OutputRegistrationEvent.java,
WorkerCompletionEvent.java, WorkerCompletionStatus.java and
output_registration_pb2.py. Never hand-edit generated artifacts.

## Historical implementation checkpoints

The dated notes below preserve their original source and verification boundaries.
The current operation/contracts section above supersedes older manifest-default,
shadow authority, retired API-policy and increment-status descriptions. Historical
passes do not certify the present checkout, runtime or deployment.

WorkerCompletionEvent/WorkerCompletionStatus and worker-completion-v1.json define
[unified DAG-10 completion](../../docs/references/018-i10-worker-completion.md): terminal
status plus optional output evidence on the existing registration topic. Deploy paired adapters.

DAG-10 review correction (2026-11-04): signal row coordinates include model_version
when non-null; omission identifies only a legacy/null-version row. Existing
row_keys Struct fields carry the distinction without new protobuf fields. The
shared output-registration-signal-models-v1.json fixture covers legacy/V1/V2
coexistence in both JSON adapters. Deploy paired Java/Python adapters; see
[compatibility and verification](../../docs/references/007-p14-i10-work-identity.md#review-corrections-and-writer-todos--2026-11-04).

Owner identity revision (2026-11-03): enrolled work READY and direct upstream
approvals use canonical atomicWorkId (type/key/day/parameters), with attempt and
output version kept separate. Partition pointers remain physical/catalog projections;
they cannot substitute for work identity. Consolidated V19 and the private work lookup
are documented in the [current identity handoff](../../docs/references/007-p14-i10-work-identity.md). DAG-10 remains in_progress;
old source/checkpoint statements below are historical for this revised scope.

DAG-10 READY integration (2026-11-02): **in_progress; local checks recorded, release gate unresolved**. [Current source, baseline decision and release gates](../../docs/references/006-p14-i10-ready-integration.md). Enrollment/worker registration, PostgreSQL READY/provider/readers, fenced baseline backfill and shadow/reconciliation now have opt-in source. Exact-date admission defers missing inputs; failed attempts remain terminal. Runtime remains manifest-authoritative by default; no flags/deployment or retained migrations were activated. Durable worker recovery, tracing and WRK remain deferred.

DAG-10 checkpoint (2026-11-01): `in_progress`; [shadow registration source and remaining gates](../../docs/references/004-p14-i10-registration-checkpoint.md). Source is unverified, consumer disabled by default, worker handlers not connected. Manifest READY remains authoritative; no watchdog/cutover/tracing activation. Earlier pending statements describe the pre-implementation baseline.

Current local acceptance (2026-11-01): **DAG-08/DAG-09 completed**. Canonical proto is
unchanged; pinned generation/artifact checks are recorded in the
[closure evidence](../../database/diagnostics/p14/v2/i8-i9-closure-20261101.md).
DAG-10 remains planned/pending, and current runtime transport remains JSON.

Historical DAG source delivery (2026-10-30): **DAG-08/DAG-09 verification_pending**.
DAG-09.a/b/c adds opt-in JobType graph preparation, independent atomic JobRuns with
shared in-flight attempts and exact dependency barriers, plus reversible scheduled
preset consolidation in the existing definitions catalog. V17/V18 are forward-only;
existing V1 paths and DAG-08 wire/worker semantics remain. New read-only authenticated
work diagnostics are additive; writer and broader output/version exclusion remain
deferred. Prior indicator approval/byte-binding evidence remains historical.
No verification ran for this continuation; defaults remain unactivated. See
[full contract, impact and review handoff](../../docs/plans/DAG-dispatch-and-listings/design.md#dag-09-full-source-delivery-and-review-handoff--2026-10-30).
