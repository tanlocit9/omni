# Services

- [Platform](../../apps/core/README.md) owns admission, dispatch, execution history,
  PostgreSQL readiness and operational APIs.
- [Ingestor](../../apps/ingestor/README.md) owns provider acquisition,
  normalization and source dataset publication.
- [Analyzer](../../apps/analyzer/README.md) owns analytics and derived datasets.
- [Query Service](../../apps/query-service/README.md) owns bounded read/query APIs.
- [Omni Console](../../apps/omni-console/README.md) owns operator presentation,
  local interaction and requests over approved APIs.

Start with the [ownership guide](../development/001-where-to-change.md) for
shared code and cross-service changes.
