# Architecture: board columns, limit of three in Doing (#67)

## Context
Pages and API both write through app/db/repository.py (ADR 0002). Pages are server-rendered, no JavaScript (ADR 0005). Status is a text column.

## Decisions
1. Check in the repository. Why: pages and API cannot disagree. Alternative: a check in each route.
2. Count and write in one transaction. Why: two simultaneous starts cannot both pass. Alternative: check only (race).
3. Refusal is a 409: code doing_limit_reached for the API, a message page with a link to the board for the pages. Alternative: redirect with a flash message (needs state).
4. The board queries each status (100, oldest first, with a total). Alternative: one query split in Python (the cap of 100 would span all statuses).
5. ADR 0008 extends ADR 0004.

## Components that change
- API: tasks.py (409 on create and update), errors.py.
- Database: repository.py. No migration.
- Web: pages.py, task_list template, style sheet.

## API change
POST /v1/tasks and PATCH /v1/tasks/{id} may answer 409 {code: doing_limit_reached, message}.

## Data model change
None.

## Page change
Four columns with counts, an empty message, Blocked in red. POST /tasks/{id}/status answers a 409 page.

## Test seams
REST API and web pages, via the test client.

```mermaid
sequenceDiagram
    actor U as Person or client
    participant R as Route
    participant P as repository
    participant D as SQLite
    U->>R: move task to doing
    R->>P: update_task
    P->>D: count doing
    alt fewer than 3
        P->>D: write, commit
        R-->>U: success
    else 3 or more
        P-->>R: DoingLimitReachedError
        R-->>U: 409
    end
```
