# UI-CONTRACT.md · <app / scope>
Revision, owner, status, source decisions, exclusions and review trigger. Replace all placeholders. Mark unsupported requirements as proposed and missing evidence as unknown.

## User task and presentation
| Region / task | Existing component + variant | Token roles / layout | Narrow or enlarged text | Navigation, name, focus and feedback |
|---|---|---|---|---|
| … | … | … | … | … |

## Ownership and behavior
For each region name the source of truth, identity key, mapping function or boundary, view inputs, emitted intents, side effects and reset policy. Document units, time zone or permission semantics where applicable.

| Given state and identity | Event | Visible output | Forbidden output | Allowed action and next state |
|---|---|---|---|---|
| … | … | … | … | … |

## Enforcement
| Rule ID and status | Scope and evidence | Acceptance or negative test | Command or manual steps | Exception and expiry |
|---|---|---|---|---|
| … | … | … | … | … |

Example for a searchable list, only if applicable. Given visible results for A, switch to B and let B fail. Show B's error. Never label A's results as B or announce no matches. Retry B and return zero rows. Only now announce an empty result. Resolve a late A response and verify B stays empty.

Record checks executed vs pending, migration order, rollback and unresolved decisions.
