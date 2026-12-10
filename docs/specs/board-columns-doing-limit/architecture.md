# Architecture: board columns and a limit of three in Doing

## Context
Spec #85. FastAPI, SQLAlchemy, SQLite, server-rendered pages (ADR 0002, 0005). Only `app/db/repository.py` queries the database. The status column is text.

## Decisions
1. **The rule lives in the repository.** `create_task` and `update_task` raise `DoingLimitReachedError` when three tasks are in `doing` and the task is not already there. Why: web and API share one rule. Alternative: a check in each route; they could disagree.
2. **Count and write run under one process lock.** Why: one app process on SQLite, so two requests cannot both pass at two. Alternative: `BEGIN IMMEDIATE`.
3. **The API answers 409** with code `doing_limit_reached`. Alternative: 400; 409 is a state conflict.
4. **The board is one server-rendered page**, four fixed columns, buttons only. Alternative: drag and drop (needs JavaScript, ADR 0005).
5. ADR 0004 gets the limit. No migration.

## Components that change
- API: `app/api/errors.py` (handler), `app/api/tasks.py` (409 in docs).
- Database: `app/db/repository.py`. No migration.
- Web: `app/web/pages.py`, `task_list.html`.

## API change
POST `/v1/tasks` and PATCH `/v1/tasks/{id}` can answer 409 `doing_limit_reached`. Nothing is stored. Lists are unchanged.

## Data model change
None.

## Page change
`/` shows To do, In progress, Done, Blocked with counts, an empty message, blocked in red. A refused move shows a 409 page with the message and a link back.

## Test seams
The app's test client on the API and the web pages, with a temporary database.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API or web page
    participant R as Repository
    participant D as Database
    C->>A: Set a task to doing
    A->>R: update_task
    R->>D: Count tasks in doing
    alt fewer than 3 or already doing
        R->>D: Save status
        A-->>C: 200 or redirect
    else 3 already in doing
        R-->>A: DoingLimitReachedError
        A-->>C: 409 doing_limit_reached
    end
```
