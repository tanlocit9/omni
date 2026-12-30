# Registered increments

[Plan and acceptance scope](README.md) · [Global generated registry](../registry.md)

Edit this record and regenerate the global view when metadata changes.

| id    | title                                                   | status     | priority | depends_on     | owned_modules                                                       | execution_mode    | requires_owner_decision | pr                                        | last_verified_commit                     |
| ----- | ------------------------------------------------------- | ---------- | -------- | -------------- | ------------------------------------------------------------------- | ----------------- | ----------------------- | ----------------------------------------- | ---------------------------------------- |
| P6-I1 | Server-side Query Service and read-only SQL boundary    | superseded | high     | [P3-I3, P5-I2] | [apps/query-service, libs/py-common, docs]                          | autonomous        | false                   | null                                      | 5ecb6c2                                  |
| P6-I2 | Omni Console Dataset Explorer and Parquet Viewer        | superseded | medium   | [P6-I1]        | [apps/omni-console, apps/query-service, docs]                       | autonomous        | false                   | null                                      | 5ecb6c2                                  |
| P6-I3 | SQL Console, Arrow results, history, and export         | superseded | medium   | [P6-I2]        | [apps/omni-console, apps/query-service]                             | autonomous        | false                   | null                                      | 5ecb6c2                                  |
| P6-I4 | Saved Queries, Dashboard, and private identity boundary | superseded | medium   | [P6-I3, P5-I3] | [apps/omni-console, apps/core, database/migrations, docker-compose] | approval_required | true                    | null                                      | null                                     |
| P7-I1 | Job-definition catalog and triggerability API           | completed  | high     | [P1-I2]        | [apps/core, apps/omni-console, docs/architecture/flows]             | autonomous        | false                   | https://github.com/tanlocit9/omni/pull/15 | 0d09cbe14719f83d2536573575795171eca6a168 |
| P7-I2 | Safe trigger and execution-status contract              | completed  | high     | [P7-I1, P4-I2] | [apps/core, database/migrations, docs/architecture/flows]           | autonomous        | false                   | https://github.com/tanlocit9/omni/pull/15 | 0d09cbe14719f83d2536573575795171eca6a168 |
| P7-I3 | Omni Console Jobs tab and execution visibility          | completed  | medium   | [P7-I1, P7-I2] | [apps/omni-console, apps/core, docs]                                | autonomous        | false                   | https://github.com/tanlocit9/omni/pull/15 | 0d09cbe14719f83d2536573575795171eca6a168 |
