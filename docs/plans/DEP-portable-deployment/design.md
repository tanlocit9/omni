# DEP · Portable Docker Deployment Implementation Plan

See the [plan summary](README.md) for the current boundary and the [generated registry](../registry.md) for scheduled status. Dated checkpoints below preserve their original evidence.

[Registered increments](increments.md)

## Track B single-host Docker

### Goal

Package and verify a portable single-host stack without changing Omni business
contracts or requiring production infrastructure to run the local fixture.

### Outcome

The Compose model packages the five applications and their infrastructure. The
fixture verifies the supported business path in disposable containers; it does
not activate schedules or qualify operation of the retained stack.

### Dataset Outputs

No analytical dataset output. The verification fixture exercises existing EOD
and Indicators datasets in disposable MinIO only.

### Metadata Outputs

No dataset metadata output. The fixture verifies existing PostgreSQL READY
records for exact work, attempt, version and lineage under ADR-008.

### Algorithm Feature Outputs

No direct algorithm feature output.

### Algorithms Unlocked

None. This work verifies existing indicator computation and query portability.

DEP-04 packages Platform, Analyzer, Ingestor, Query Service, Console and monitoring
in the existing local project `omni`. The [root Compose entrypoint](../../../docker-compose.yaml)
includes the existing [infrastructure](../../../docker-compose.infra.yaml) and the
[application services](../../../docker-compose.services.yaml). [TD-004](../../technical-debt/004-post-mvp-roadmap-work.md#track-b--full-docker-stack)
owns the single-host acceptance criteria.

For an existing installation, keep the private `OUTPUT_READINESS_API_TOKEN` in
your local configuration and use the already-running PostgreSQL, Kafka and MinIO
containers. Add the services in order so each group can pass health checks.
These commands skip infrastructure dependencies during adoption.

```powershell
docker compose -p omni build platform analyzer ingestor query-service console
docker compose -p omni up -d --no-deps --wait platform
docker compose -p omni up -d --no-deps --wait analyzer ingestor query-service
docker compose -p omni up -d --no-deps --wait console grafana prometheus kafka-exporter container-metrics
```

Open `http://127.0.0.1:5173`. Console serves Platform and Query Service on the same
origin and injects the trusted local operator identity. `OMNI_CONSOLE_PORT`
overrides the loopback port. The containerized Query Service uses the existing
SQLite data directory at `apps/query-service/data`. `OMNI_QUERY_DATA_DIR` can point
to a different directory containing `query-service.sqlite3`. Stop a host
Query Service before switching the SQLite directory to the container.

Platform defaults to Flyway and job definition seeding disabled for adoption.
`OMNI_FLYWAY_ENABLED` and `OMNI_SEED_JOBS` are explicit options for a fresh or
separately approved setup. Startup against an existing database requires the
current schema. Inspect it before adding the services.

Set `BACKFILL_CALENDAR_REFRESH_CRON="0 * * * * *"` in the root `.env` to have
Platform check the Backfill Calendar snapshot once per minute. This uses the
existing Platform and PostgreSQL services. See the
[Calendar refresh setup](../../../database/diagnostics/backfill-calendar/README.md#local-setup).

```powershell
docker compose -p omni ps --all
docker compose -p omni logs --tail 100
docker compose -p omni stop
```

Use `stop` to retain the existing Kafka broker container. Its configured log
directory lives in the container writable layer. The PostgreSQL and MinIO
named volumes retain their original lifecycle. Existing host development
commands can still use the infrastructure-only Compose file.

### Local monitoring

Compose starts Grafana, Prometheus, Kafka Exporter and the Telegraf
`container-metrics` collector by default. Open Grafana at
`http://127.0.0.1:3000` and select **Omni Local**. The initial user is `admin`.
Set `OMNI_GRAFANA_PASSWORD` before creating the Grafana volume to
choose the initial password. The local fallback is `admin`.
`OMNI_GRAFANA_PORT` overrides the loopback port.

Prometheus, Kafka Exporter and the container collector use the Docker network.
Prometheus keeps up to seven days of samples with a 1 GB retention target.
The dashboard shows total Kafka consumer lag by group and a breakdown by group
and topic. Group lag requires committed offsets. Docker CPU and memory panels
sum usage across each service's replicas and show totals for the whole stack.
CPU at 100% represents one logical core. The dashboard shows PostgreSQL
container block reads and writes in bytes per second, Platform JVM metrics,
and server-side p95 for the GET request list. The request p95 includes errors.
Use Console Operations → Diagnostics to inspect dispatch latency for the
current request page.

The owner approved the local collector's Docker socket access. Telegraf exports
CPU, memory, and block I/O for Compose project `omni` and publishes no host port.
Docker socket access carries engine privileges. Prometheus scrapes the in-memory
Requests API histogram. See [Platform Requests API latency](../../../apps/core/README.md#local-requests-api-latency).

The monitoring services can stop and start independently of the apps.

```powershell
docker compose -p omni stop grafana prometheus kafka-exporter container-metrics
docker compose -p omni up -d --no-deps --wait grafana prometheus kafka-exporter container-metrics
```

The 2026-12-02 local monitoring smoke verified both scrape targets, Platform
JVM metrics and Kafka lag of two records for an isolated fixture group. Both
Console API routes still responded after all three monitoring services were
scaled to zero. Check evidence is recorded under `P5-I4-monitoring`.

The live `P5-I4-container-monitoring` check passed on 2026-12-02. All five
new panel queries returned data from the existing stack, including resource
metrics for 13 running containers and lag for 13 consumer groups. The running
Grafana instance provisioned all five panels.

### Contract Impact

Track B does not change the Kafka/protobuf, service API, path-builder or dataset
ownership contracts. Platform owns PostgreSQL-backed readiness; legacy JSON
manifests are not a runtime readiness fallback. The
deployment configuration adds a private readiness token, service DNS aliases,
existing infrastructure and SQLite storage, two monitoring volumes, and
same-origin Console proxy routes. No persisted object-storage JSON contract
changes. No public Java or Python API changes. Compose supplies the private
Kafka endpoint to the existing Platform clients; the offline extension is a
Query Service build dependency, not a new runtime environment requirement.

### Repository Guidance Updates

The root README and documentation index link to the portable entrypoint.
The service and ownership guides retain their developer workflows and
business boundaries. The deployment configuration lives in the root Compose files, the Dockerfiles
and `configs/monitoring`.
No repository-wide agent rule changes are required: isolation, ownership,
publication rules and verification authority are unchanged.

### Verification

DEP-04 checks the effective Compose configuration and builds all application
images and MinIO. The disposable Compose smoke verifies service health, Console
and same-origin Platform/Query routes, and retained data across container
recreation for PostgreSQL, Kafka, MinIO and Query SQLite. A basic sync must
exercise the application writing and reading a bounded dataset with the
applicable PostgreSQL readiness proof. Record check outcomes through
`tools/check_result.py` under increment `DEP-04`.

The existing `platform:test-integration` target accepts
`OMNI_INTEGRATION_MINIO_IMAGE` for a locally built image. Its provider fixture
exercises the application pipeline with isolated infrastructure. The Compose
smoke and the integration scenario provide separate evidence.

On 2026-12-01, effective Compose validation and all six image builds passed.
The isolated `omni-track-b-smoke` project started from disposable volumes.
All five applications became healthy. Console, Platform job definitions and
the Query dataset catalog returned HTTP 200 through the loopback Console port.
After `down` and `up --wait`, the routes passed again and fixture state remained
in PostgreSQL, Kafka, MinIO and Query SQLite. The Compose smoke used an empty
job catalog and did not execute a data sync.

The separate `platform:test-integration` run passed 14 tests with the same
MinIO image built for Track B, including the fixture-backed sync and DAG-10 READY
scenario. The DEP-04 recorded checks are PASS 4/4. The fixture test uses the host
Java/Python test harness with disposable infrastructure. DEP-04 remains
`verification_pending` for a bounded sync-to-READY and data query through the
portable Compose entrypoint.

On 2026-12-02, the retained adoption check `P5-I4-existing-stack` passed.
PostgreSQL, Kafka, MinIO and pgAdmin kept their container identities and start
times. PostgreSQL still reported Flyway V27, 68 definitions, zero active schedules
and zero PENDING or RUNNING executions. Query Service opened the existing SQLite
database and Console listed five datasets from the current catalog. The direct
catalog read took 44.4 seconds. Grafana was healthy and both Prometheus targets
were up. This adoption check exercised the read paths.

On 2026-12-04, the isolated Compose fixture reached Console-proxied Symbols
admission against an initially empty catalog with all fixture schedules disabled.
The first admitted request remained pending: Platform's custom Kafka clients
used `localhost:9092` because the Compose service configured only Spring Kafka.
[The service model](../../../docker-compose.services.yaml) now also sets the custom
client bootstrap variable to the internal broker. No changes were applied to the
retained project.

The containerized run then verified live EOD and Indicators Kafka records,
including the frozen EOD approval, exact PostgreSQL READY lineage and the
corresponding versioned Parquet objects. Its first data query exposed a second
packaging defect: the Query Service image attempted to fetch DuckDB `httpfs`
at runtime. The [Python Dockerfile](../../../configs/docker/python.Dockerfile)
now installs and loads the signed extension for the locked DuckDB version and
build architecture when building Query Service. The rebuilt fixture image passed
that build step. Worker images do not install the extension. No runtime egress
was added and no retained service was rebuilt or recreated.

The [preflight](../../../tools/compose_e2e_preflight.py) rendered the corrected
fixture model, inspected the stopped containers' network, ports, mounts, image
identities and ownership, and removed the disposable resources. Retained
container, volume and network identity snapshots also matched before and after
the failed runtime attempt. This is resource-isolation evidence, not a retained
data checksum or a passing business run. The active gate still requires a
passing containerized sync/query, READY-last failure/recovery, retained-stack
safety evidence, attributable coverage and owner review. The earlier 4/4 is
historical evidence only.

After the image rebuild, the containerized scenario passed. The stricter rerun,
`omni-p5-i4-e2e-e38e346d649d`, verified the schema hash and returned one pinned
Indicators row for 2026-11-20 through both direct Query Service and Console.
The injected provider timeout left the accepted PostgreSQL proofs, object
versions, SHA-256 values and MA20 of 170.5 unchanged. A new-key retry advanced
the attempts and versions for the same work IDs; both routes returned updated
lineage and MA20 of 211.45. All nine fixture containers, the private network
and owned volumes were removed. Retained Docker metadata matched; retained
data was not read or compared. The runtime, recovery, isolation preflight and
retained-stack safety checks are recorded in both local gates. Both gates still
fail attributable coverage; no owner attestation was recorded. DEP-04 remains
`verification_pending`.

On 2026-12-05, focused local checks closed the previously measured coverage gaps.
Platform passed 321 tests, including PostgreSQL graph checks, with
`GraphWorkRequestService` at 97.86% line / 86.61% branch coverage and
`OutputWorkReadiness` at 97.80% / 95.24%. Query passed 69 tests, including HTTP
catalog error handling, query results and pagination, with `api.py` at
87.84% / 86.36%. All five checked Platform classes and four Query files met the
80% line and branch threshold in this follow-up.

The same follow-up rebuilt the five fixture application images, verified their
source fingerprint, and passed admission, broker dispatch, exact READY and
Parquet proof, direct and Console queries, and failure recovery in project
`omni-p5-i4-e2e-877d820d61a8`. Cleanup removed the nine fixture containers and
the owned network and volumes. Retained Docker metadata matched across the run.
The scoped recorder `P5-I4-roadmap-followup` reports PASS 7/7 on the local
worktree. The increment remains `verification_pending` for full gate
reconciliation and owner review.

#### 2026-12-31 disposable configuration check

At local base `d0c7e4c`, `nx run omni:tools-test --skip-nx-cache` exercises
[the Compose fixture test](../../../tools/tests/test_compose_e2e_preflight.py)
with synthetic settings and private copies of all three Compose files.
Docker Compose v5.1.4 rendered the nine-service fixture through
`isolated_model` and `add_fixture`. The test checks the five application image
names and PostgreSQL readiness bindings from Analyzer, Ingestor and Query
Service to Platform. The preflight validator rejects a public network, an
external PostgreSQL volume, published Console ports, a missing Query SQLite
mount, a localhost broker and enabled schedule seeding. Check for skipped
tests on machines without the Docker CLI or Compose plugin.

The local recorder `P5-I4-20261231-static` covers the tooling and document
checks only. No service, shared library, Kafka contract, database schema,
storage path or deployment configuration changed. Rendering creates no
containers and exercises no retained data. The December 5 runtime and
coverage results are historical. The earlier recorder manifest was
unavailable in this checkout.

#### 2026-12-31 disposable runtime verification

`P5-I4-20261231-e2e` passed the isolated run below for 2026-11-20 in
`omni-p5-i4-e2e-9cc228a4f316`. All five application images matched the
worktree snapshot at base `d0c7e4c` with fixture source SHA-256
`5e7c12773b78de444892514e37668fe58908efa4262379a5e1f4c1fc168f1171`.

- The [preflight](../../../tools/compose_e2e_preflight.py) validated the
  stopped containers, private network and mounts. The
  [runtime checks](../../../tools/compose_e2e_runtime.py) verified zero
  enabled schedules and rejected admission without an actor before any
  request was persisted.
- Synthetic HPG Symbols and Indicators requests exercised Platform admission,
  Kafka dispatch, Ingestor and Analyzer, PostgreSQL READY proofs and versioned
  MinIO Parquet. Direct Query Service and Console returned one pinned row
  with the expected EOD lineage and MA20 of 170.5.
- An injected provider timeout registered no output. Replaying the failed
  request reused its admission. Both query routes retained the original row
  and the accepted proofs and bytes were unchanged. A new key preserved work
  identities, advanced attempts and versions and returned MA20 of 211.45.
- Cleanup removed all nine fixture containers, the network and owned volumes.
  Retained Docker metadata matched before and after. No retained business
  data was inspected. The result covers this fixture snapshot only. Current
  attributable component coverage and owner review remain open.

#### Rebuilding the disposable fixture

Use a unique fixture image prefix with a 12-digit hexadecimal suffix. For example:

```text
python tools/compose_e2e_preflight.py --build-fixture --run-fixture --fixture-date 2026-11-20 --image-prefix omni-p5-i4-e2e-build-123456789abc
```

The builder snapshots the selected Git-visible build inputs and labels all five
application images with the snapshot's SHA-256 fingerprint. Preflight compares
the label against current input bytes, including local edits, before creating any
fixture containers. Rebuild after a source change. Use `--verify-created` in
place of `--run-fixture` to inspect and remove stopped fixture containers. These
modes are mutually exclusive. Dates must be weekdays because the fixture
generates business-day data.

### Acceptance Criteria

- Render and inspect a unique disposable project before any container starts.
  Inspect private network, owned volumes and bind mounts, image IDs, environment,
  and absence of host ports and retained endpoints.
- Use supported backfill admission with disabled fixture schedules. Observe real
  outbox and Kafka dispatch, exact PostgreSQL READY identity and frozen lineage,
  versioned MinIO Parquet and expected Query Service and Console HTTP rows.
- Inject a fixture-provider failure before publication; prove that the previous
  accepted output remains readable, then use a new request key to recover.
- Verify resource cleanup and matching retained Docker metadata. Record the
  required builds, integration checks and attributable coverage in the local
  gate. Owner review is separate and must not be inferred from a test pass.

### Track B verification impact matrix (December 4 checkpoint)

| Component and criterion                       | Source and executed evidence                                                                                                                          | Line / branch                                                                 |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Platform admission and Kafka dispatch         | Backfill controller, scheduler dispatcher and outbox service; focused Platform Nx tests and live broker records                                       | 100/96.51%, 96.63/89.29%, 94.56/91.10% respectively                           |
| Platform graph admission and READY projection | Graph work request service and output work readiness; live fixture exercised these paths, but the focused JaCoCo run did not                          | 0/0% in focused report; below gate                                            |
| Ingestor fixture symbols and EOD              | Consumer and symbols/stock-price handlers; 143 tests and live disposable writes                                                                       | 96.43/100%, 97.01/95.61%, 97.83/92.31% respectively                           |
| Analyzer exact approved input                 | Indicator handler; 273 tests and live row proof                                                                                                       | 100/100%                                                                      |
| Query storage, execution and HTTP             | Storage, executor, manager, API; 59 tests and query fixture                                                                                           | 95/86.67%, 87.10/83.33%, 98.53/90%, 79.73/68.18% respectively; API below gate |
| Console same-origin routes                    | Existing Nginx proxy; disposable HTTP admission, catalog and pinned query through Console; 155 JavaScript tests do not instrument Nginx               | No proxy line/branch report                                                   |
| Shared contracts and libraries                | No schema or topic change; 553 py-common tests (Docker integration excluded); approval, publication, readiness, Parquet and work-row files            | Each at least 93.06% line and 80.77% branch                                   |
| Persistence, configuration and operations     | Existing migrations, canonical paths and DAG-10 proofs; corrected internal broker binding, build-time extension, fixture-only environment and cleanup | Build/runtime assertions; no numeric claim for Docker or SQL                  |

The graph did not index the Compose/Docker packaging or new harness paths in the
impact query. The cross-service reconciliation follows the existing
[execution flow](../../architecture/flows/001-job-execution.md), [Kafka](../../contracts/001-kafka-contracts.md),
[data-lake](../../contracts/002-data-lake.md), [database](../../contracts/003-database.md),
[ownership](../../development/001-where-to-change.md) and
[readiness authority](../../adr/008-postgres-output-readiness.md). Those contracts,
service ownership, migration/registration rules, and deployment status remain
unchanged; no provider or continuous-runtime qualification was attempted.

## Historical deployment proposal

The following design belongs to the superseded DEP-01–DEP-03. Use TD-004 for
the current deployment scope, and [ADR-008](../../adr/008-postgres-output-readiness.md)
for PostgreSQL readiness and versioned Parquet recovery.

## Goal

Make Omni compute disposable and portable.

A host should contain only application runtime plus short-lived/local operational state. Analytical datasets and PostgreSQL backups must live in centralized S3-compatible object storage so a new machine can be provisioned by pulling containers and restoring the latest database backup.

Production does **not** migrate MinIO data volumes between machines.

## Outcome

After this phase:

- Platform, Analyzer, Ingestor and Internal Tools are published as immutable Docker images;
- a new Linux machine can run Omni using Docker + Compose + environment configuration only;
- Parquet datasets and `_metadata` manifests live in centralized AWS S3 or Cloudflare R2;
- local MinIO is development-only and is not required in the cloud deployment profile;
- PostgreSQL remains local to the compute host but is backed up automatically to S3/R2;
- a fresh host can restore PostgreSQL from the latest verified object-storage backup;
- Kafka is treated as replay/retry transport state and does not need long-term machine migration;
- developers can run the same containers locally while reading the same centralized datasets with scoped credentials;
- only HTTP/HTTPS application entry points are exposed publicly by default.

## Target Architecture

```text
                         Central Object Storage
                         AWS S3 / Cloudflare R2
                    +-----------------------------+
                    | Parquet datasets            |
                    | _metadata manifests         |
                    | PostgreSQL backups          |
                    +--------------+--------------+
                                   ^
                                   | HTTPS / S3 API
                                   |
+----------------------------------------------------------------+
| Replaceable Compute Host                                        |
|                                                                |
| reverse proxy / internal-tools                                 |
| platform                                                       |
| analyzer                                                       |
| ingestor                                                       |
| kafka                                                          |
| postgres                                                       |
|                                                                |
| local persistent state: postgres + bounded Kafka only          |
+----------------------------------------------------------------+
```

Machine replacement becomes:

```text
pull images
   -> configure object-storage credentials
   -> start postgres
   -> restore latest DB backup
   -> start Kafka + Omni services
   -> validate dataset manifests
```

No Parquet copy/mirror step is required.

## Current State

Omni already contains:

```text
apps/core/Dockerfile
apps/analyzer/Dockerfile
apps/ingestor/Dockerfile
docker-compose.infra.yaml
docker-compose.services.yaml
docker-compose.yaml
```

Current Compose remains development-oriented because:

- application images are built on the host;
- source is bind-mounted into containers;
- Analyzer uses Uvicorn reload mode;
- pgAdmin is always available;
- MinIO runs locally by default;
- Kafka uses `/tmp` storage;
- development credentials are embedded as defaults;
- infra ports are exposed to the host.

## Deployment Principle

Treat compute as replaceable.

Persist only what cannot be reconstructed cheaply:

```text
AUTHORITATIVE
  S3/R2 Parquet datasets
  S3/R2 dataset manifests
  S3/R2 PostgreSQL backups

LOCAL / REPLACEABLE
  Docker images
  application containers
  Kafka offsets/logs after jobs are drained
  PostgreSQL volume after a verified remote backup exists
```

Do not introduce filesystem migration as a normal deployment procedure.

## Central Object Storage

### Preferred V1: Cloudflare R2

R2 is the preferred shared-development target when minimizing cost because it is S3-compatible and has no Internet egress fee.

Use one bucket initially, for example:

```text
omni-data
```

Logical layout:

```text
omni-data/
├── datasets/
│   ├── symbols/
│   ├── eod/
│   ├── indicators/
│   ├── signals/
│   ├── features/
│   ├── research/
│   └── intraday/
├── _metadata/
│   ├── catalog.json
│   └── datasets/
└── backups/
    └── postgres/
```

If changing the existing `stock-data` bucket prefix would create unnecessary migration work, retain the current dataset paths and add only the backup prefix.

### AWS S3 alternative

Use AWS S3 when:

- the compute environment is primarily AWS;
- IAM roles are preferred over static S3 credentials;
- AWS lifecycle/storage-class integration is useful;
- future Athena/Glue/AWS analytics integration becomes relevant.

Storage abstraction must remain S3-compatible so choosing R2 or S3 is configuration, not application code.

## Environment Configuration

Use one common S3-compatible contract:

```text
OBJECT_STORAGE_PROVIDER=R2|S3
S3_ENDPOINT_URL=...
S3_REGION=...
S3_BUCKET_NAME=...
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
```

For AWS EC2, prefer instance-role credentials and omit static keys when the SDK supports the default credential chain.

For R2, use scoped API tokens/credentials.

Do not bake credentials into Docker images.

## Shared Developer Data Model

Developers should be able to pull the same Docker images and inspect the same canonical data without copying datasets locally.

Recommended access model:

```text
canonical datasets
  -> shared read access

production writers
  -> write access to canonical prefixes

developer experiments
  -> write only to dedicated scratch prefix
```

Example:

```text
datasets/...                 canonical shared data
_metadata/...                canonical shared metadata
scratch/{developer}/...      developer-specific outputs
backups/postgres/...         restricted operational backup
```

Do not give every developer write access to canonical datasets just for convenience.

Omni Console uses the private Query Service so browser users receive neither
long-lived object-storage secrets nor physical object paths.

## PostgreSQL Backup Strategy

PostgreSQL is the only important machine-local persistent store in the normal cloud profile.

Add a scheduled job/container that creates a logical backup and uploads it directly to S3/R2.

Suggested flow:

```text
PostgreSQL
    |
    v
pg_dump
    |
    v
gzip/zstd
    |
    +-- checksum
    |
    v
S3/R2 backups/postgres/
```

Suggested object paths:

```text
backups/postgres/prod/2026/08/11/20260811T170000Z.sql.gz
backups/postgres/prod/latest.json
```

`latest.json` should contain:

```json
{
  "version": 1,
  "status": "READY",
  "objectKey": "backups/postgres/prod/2026/08/11/20260811T170000Z.sql.gz",
  "createdAt": "2026-08-11T10:00:00Z",
  "sizeBytes": 1234567,
  "sha256": "...",
  "database": "omni"
}
```

Publish `latest.json` only after upload and checksum verification succeed.

This follows the same READY-manifest principle used by analytical datasets.

## Backup Schedule

Initial V1:

```text
nightly logical backup
+ optional backup before schema-sensitive deployment
```

Suggested retention while staying cost-conscious:

```text
7 daily
4 weekly
3 monthly
```

Tune after measuring actual compressed DB size.

Do not back up Kafka as part of the normal durable backup strategy.

## PostgreSQL Restore

Provide an explicit restore utility as part of the deployment bundle.

Preferred UX:

```bash
docker compose \
  --env-file .env.prod \
  -f docker-compose.prod.yaml \
  --profile restore \
  run --rm db-restore latest
```

Restore flow:

```text
read backups/postgres/<env>/latest.json
   -> download backup
   -> verify SHA-256
   -> require/verify empty target DB or explicit --force
   -> restore
   -> run application migrations
   -> start platform
```

Do not automatically restore on every normal container startup.

A new host should require an explicit bootstrap restore action so accidental rollback cannot happen because of a restart.

## Migration to Another Machine

Normal host migration becomes:

```text
1. stop/disable new scheduled jobs
2. allow active Kafka work to drain
3. create and verify a final PostgreSQL backup to S3/R2
4. stop old compute host
5. install Docker/Compose on new host
6. copy only deployment configuration/secrets
7. docker compose pull
8. start PostgreSQL
9. restore latest/final PostgreSQL backup
10. start Kafka + Platform + workers
11. validate _metadata READY manifests and job state
12. enable scheduling
```

There is no MinIO migration and no Parquet data transfer between hosts.

## Kafka Semantics

Kafka remains local because commands/status messages are operational transport, not analytical truth.

Use bounded retention and a persistent local volume only to survive normal container restarts.

Before deliberate machine migration:

```text
pause producers/scheduler
wait until active work is terminal
take final DB backup
replace host
```

If later realtime tick ingestion requires stronger stream durability during host loss, revisit Kafka separately. Do not solve that future requirement by treating Kafka volume backups as the current migration mechanism.

## Production Compose Profiles

Recommended profiles:

### `cloud`

```text
platform
analyzer
ingestor
kafka
postgres
internal-tools/reverse-proxy
```

No MinIO and no pgAdmin.

### `local`

Adds:

```text
minio
optional pgAdmin
```

for offline/local development.

### `backup`

Provides a one-shot/scheduled PostgreSQL backup container.

### `restore`

Provides the explicit PostgreSQL restore utility.

## Production Images

Publish immutable images to GHCR:

```text
ghcr.io/tanlocit9/omni-platform:<git-sha>
ghcr.io/tanlocit9/omni-analyzer:<git-sha>
ghcr.io/tanlocit9/omni-ingestor:<git-sha>
ghcr.io/tanlocit9/omni-internal-tools:<git-sha>
```

Build for:

```text
linux/amd64
linux/arm64
```

Production Compose must use `image:` rather than `build:`.

## Dockerfile Production Cleanup

### Platform

- keep multi-stage Java build;
- keep non-root runtime;
- remove dev profile default from the image;
- cap JVM memory;
- add health/readiness check.

### Analyzer

- remove `--reload`;
- install runtime dependencies only where practical;
- package `py_common` into the image;
- run as non-root;
- control analytical job concurrency.

### Ingestor

- package `py_common` into the image;
- remove development/test-only dependencies where practical;
- run as non-root.

## Network Exposure

Public host ports:

```text
80
443
```

Private Docker network only:

```text
platform:8080
postgres:5432
kafka:29092
```

There is no MinIO port in the normal cloud profile because S3/R2 is external.

Do not publicly expose PostgreSQL or Kafka to share data with developers.

Shared data access happens through S3/R2 credentials/presigned access and Internal Tools.

## Host Capacity After Externalizing Object Storage

Externalizing Parquet storage lowers disk requirements substantially but does not remove the RAM cost of Kafka, pandas/PyArrow, Spring and PostgreSQL.

### EOD compute

Recommended baseline:

```text
2 vCPU
4 GB RAM
20-30 GB local disk
```

Local disk only needs:

```text
Docker images/layers
PostgreSQL
bounded Kafka logs
container logs
upgrade headroom
```

### Comfortable EOD / early intraday

```text
4 vCPU
8 GB RAM
30-50 GB local disk
```

### Realtime

```text
4+ vCPU
8-16 GB RAM
30-50 GB local disk
external S3/R2 mandatory for archive
```

Do not size the compute disk based on long-term Parquet growth anymore.

## Cloud Storage Cost Direction

For shared development, R2 is currently the more attractive default because its Standard storage free tier includes 10 GB-month/month, 1 million Class A requests/month, 10 million Class B requests/month, and free Internet egress.

AWS S3 is also viable, but traditional new-customer S3 Free Tier has historically been smaller (5 GB Standard plus request allowances for the eligible introductory period). Treat AWS free-tier eligibility as account-specific and verify billing before relying on it.

The application design must not depend on either provider's free tier.

## Dataset Outputs

No new market dataset is created by this deployment phase.

New operational objects:

```text
backups/postgres/<environment>/...
backups/postgres/<environment>/latest.json
```

Existing canonical analytical outputs remain in centralized object storage:

```text
Parquet datasets
_metadata/catalog.json
_metadata/datasets/...
```

## Metadata Outputs

PostgreSQL backup metadata uses an object-storage READY manifest with:

```text
status
objectKey
createdAt
sizeBytes
sha256
database
backupVersion
```

This allows bootstrap/restore code to discover and verify the latest usable backup without listing or downloading all backup objects.

## Algorithm Feature Outputs

No direct algorithm feature output.

The phase improves reproducibility because every developer/compute host can consume the same canonical data lake and feature manifests.

## Algorithms Unlocked

No new algorithm is unlocked directly.

Operationally this enables:

- consistent backtests across machines;
- reproducible feature debugging;
- shared Internal Tools datasets;
- easier horizontal experimentation with the same canonical data inputs.

## Implementation Steps

### Step 1 — Object-storage production profile

- [ ] Make local MinIO optional via Compose profile.
- [ ] Add cloud S3-compatible configuration for R2/AWS S3.
- [ ] Verify Platform/Analyzer/Ingestor use shared endpoint/bucket semantics.
- [ ] Ensure dataset manifests and Parquet are written to the same centralized bucket.

### Step 2 — Production images

- [ ] Remove dev bind mounts and `--reload` from production runtime.
- [ ] Publish Platform/Analyzer/Ingestor images to GHCR.
- [ ] Build amd64 + arm64 where dependencies support both.
- [ ] Use immutable version/SHA tags.

### Step 3 — Production Compose

- [ ] Add `docker-compose.prod.yaml` using registry images.
- [ ] Add `cloud`, `local`, `backup`, and `restore` profiles/overrides as appropriate.
- [ ] Keep Postgres/Kafka private.
- [ ] Expose only reverse proxy/Internal Tools/API entry points.

### Step 4 — Database backup

- [ ] Implement one-shot `db-backup` container/script.
- [ ] `pg_dump` and compress output.
- [ ] Upload directly to S3/R2.
- [ ] Calculate and verify SHA-256.
- [ ] Publish `latest.json` only after a successful upload.
- [ ] Add nightly scheduling.
- [ ] Add retention cleanup.

### Step 5 — Database restore

- [ ] Implement `db-restore latest|<object-key>`.
- [ ] Verify manifest and checksum before restore.
- [ ] Protect non-empty DB unless explicitly forced.
- [ ] Document new-host bootstrap command.

### Step 6 — Shared developer access

- [ ] Define canonical read-only credentials/policy for developers.
- [ ] Define per-developer scratch write prefix when needed.
- [ ] Keep backup prefix restricted.
- [ ] Configure Internal Tools to use presigned/read-only dataset access.

### Step 7 — Migration rehearsal

- [ ] Deploy on a second clean VM/local machine from registry images.
- [ ] Restore DB only from object storage.
- [ ] Start against the existing centralized data bucket.
- [ ] Verify scheduler/job state and dataset READY manifests.
- [ ] Confirm no Parquet/MinIO volume copy was required.

## Acceptance Criteria

- A fresh machine needs no copied data-lake volume.
- The cloud profile runs without MinIO.
- All canonical Parquet and `_metadata` objects remain centralized in S3/R2.
- PostgreSQL backup is uploaded automatically and has a verified READY manifest.
- PostgreSQL can be restored on a clean host from object storage only.
- Kafka does not need to be copied during a planned drained migration.
- Developers can pull the same images and read canonical datasets using scoped credentials.
- Developer writes cannot overwrite canonical datasets unless explicitly authorized.
- Production Compose exposes only intended application ports.
- Target host requires only Docker/Compose plus deployment secrets/configuration.
