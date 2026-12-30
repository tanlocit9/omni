# Migration Plans

This is the migration registry, not a second implementation roadmap. The
[migration standard](../governance/002-migration-plan-standard.md) defines
lifecycle, authorization and gates; use the
[template](../governance/003-migration-plan-template.md) for new records.

| ID      | Migration                                                 | Status   | Prerequisites / activation                                                                                                        |
| ------- | --------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------- |
| MIG-001 | [MinIO to RustFS](001-minio-to-rustfs.md)                 | proposed | S3 compatibility, version-preserving rehearsal, backup/rollback and explicit owner approval; implementation increments unassigned |
| MIG-002 | [Spring Boot 4.1 upgrade](002-spring-boot-4-1-upgrade.md) | proposed | P1; resolve and assess pgJDBC immediately, qualify a compatible dependency set and matched Platform rollout                       |
| MIG-003 | [Kafka broker upgrade](003-kafka-broker-upgrade.md)       | proposed | P1; qualify supported broker, retained KRaft state, offsets, replay and rollback                                                  |

## Maintenance priorities

The December 21 weekly review recommends [pgJDBC assessment](002-spring-boot-4-1-upgrade.md#independent-pgjdbc-security-assessment)
first; patch independently if affected, without waiting for the framework
upgrade. MIG-002 is the first proposed migration for delivery. MIG-001 and
MIG-003 can prepare isolated rehearsals in parallel, but require separate
retained cutover windows. Priority is advisory; no roadmap execution order,
implementation increment or retained operation is authorized.

Migration status comes from the numbered plan and its environment-specific
evidence. The [implementation roadmap](../ROADMAP.md) continues
to own capability delivery and execution order. No migration is authorized by
its registration, or by roadmap automation.
