# Plan keys and increment IDs

Apply to all new plans, including proposals promoted from [the discussion backlog](delta.md). Use the same key across roadmap, folder, checklist, PR, evidence and release history.

## Allocation

1. Search the plan catalog, backlog, existing increments and archive case-insensitively. Reuse the relevant plan if its outcome already covers the proposal.
2. Reserve one unique domain mnemonic matching `^[A-Z]{2,5}$` in the target `docs/plans/README.md` catalog. Record key, title, owner, lifecycle and link. The catalog owns allocation. Backlog suggestions are provisional until reserved. Never recycle a retired key.
3. Use `docs/plans/<KEY>-<lowercase-kebab-slug>/`. Choose a durable key independent of date, milestone, technology version or priority. A renamed title keeps its identity.
4. Allocate the next positive sequence in the plan, padded to at least two digits. After MSI-99 comes MSI-100. Check proposed, scheduled and retired IDs first. Reject duplicate numeric identities such as MSI-09 and MSI-009. Never renumber by delivery order.
5. A checkpoint keeps its ID when scheduled. Scheduling still requires bounded scope, dependencies, owner decision and registration. Task checklists need no additional IDs.

## Namespace examples

| Family                        | Examples                                | Meaning                                                                           |
| ----------------------------- | --------------------------------------- | --------------------------------------------------------------------------------- |
| Pilot                         | MSI, MSI-44                             | Market Structure and Entry Intelligence, correction replay acceptance             |
| Existing plan labels proposed | DEP, LOG, POLY, CTK, WRK, BFL, DAG, IND | Deployment, logging, Polycheck, ContractKit, workers, backfill, graph, indicators |
| Candidate keys                | DQI, BEN, DIV, BKT, SEC, REG            | Correctness, benchmarks, dividends, backtesting, sectors, regimes                 |
| Candidate keys                | CW, BRK, DRV, PFM, FND, NWS, RWR        | Warrants, brokers, derivatives, portfolios, fundamentals, news, Rust writer       |
| Reserved                      | SYS, TD, MIG, ADR, OW                   | Shared delivery, debt, migration, decisions, Omni Watch                           |

Existing P14-I12 and P15-I1 identify real work. Cite them directly when relevant. Do not mint a second identifier for that work, implement alias resolution or keep two registries. Plan 031 is provenance for MSI. Use MSI-44 alone for its checkpoint, without Rxx or MS-xx prefixes.

## Example after promotion

- Catalog entry — DIV · Dividend Intelligence · owner assigned at promotion
- Folder — `docs/plans/DIV-dividend-intelligence/`
- Increment — `DIV-03` Historical dividend ingestion
- Branch — `feature/DIV-03-historical-dividend-ingestion`
- Commit — `feat(ingestor): ingest historical dividend events (DIV-03)`
- PR — `[DIV-03] Implement historical dividend ingestion`
- Release entry after delivery — `[DIV-03] Historical dividend events are available for replay.`

Apply the [direct migration rule](README.md#direct-migration-rule) to naming changes. If an identifier is also a persisted lookup key, flag the affected data before changing it.
