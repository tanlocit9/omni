# Migration Plans

This is the migration registry, not a second implementation roadmap. The
[migration standard](../governance/002-migration-plan-standard.md) defines
lifecycle, authorization and gates; use the
[template](../governance/003-migration-plan-template.md) for new records.

| ID | Migration | Status | Prerequisites / activation |
| --- | --- | --- | --- |
| MIG-001 | [MinIO to RustFS](001-minio-to-rustfs.md) | proposed | S3 compatibility, version-preserving rehearsal, backup/rollback and explicit owner approval; implementation increments unassigned |

Migration status comes from the numbered plan and its environment-specific
evidence. The [implementation roadmap](../plans/roadmap/README.md) continues
to own capability delivery and execution order. No migration is authorized by
its registration, or by roadmap automation.
