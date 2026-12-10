# Architecture: board columns and a limit of three in Doing (#98)

## Context
Only `app/db/repository.py` queries the database. The API (`app/api/tasks.py`) and the pages (`app/web/pages.py`) both call it.

## Decisions
- **Rule in the repository.** Apply the change, flush, count `doing`; over 3: roll back and raise `DoingLimitReachedError`. Why: one place for API and pages, and the write lock is taken before the count, so two requests cannot both pass. Alternative: count first (races) or check in each route (can differ).
- **Only a move into `doing` is checked** (create with `doing`, or a task not yet `doing`). Saving a `doing` task and any other move pass.
- **The count covers the whole table**, never the filtered view.
- **ADR 0004 is amended** (by T01): any status may change to any other, except into `doing` when three are there.

## Components that change
- API: create and patch routes, error handler.
- Database: repository only. No migration.
- Web: board page and template, status route, refusal page.

## API change
`POST /v1/tasks` and `PATCH /v1/tasks/{id}` answer `409` `{"code": "doing_limit_reached", "message": ...}` (`ErrorOut`, in OpenAPI). The task is not created or changed.

## Data model change
None. `status` stays text.

## Page change
`/` shows four columns (To do, In progress, Done, Blocked) with counts and cards with one button. `?status=` shows one column. A refused `POST /tasks/{id}/status` answers a `409` page with the message and a link to the board.

## Test seams
The HTTP API under `/v1/tasks` and the page `/`, through the TestClient.

```mermaid
sequenceDiagram
    participant P as Person
    participant W as Web page
    participant R as Repository
    participant D as Database
    P->>W: POST /tasks/id/status doing
    W->>R: update_task(task, doing)
    R->>D: UPDATE, flush, count doing
    D-->>R: count
    alt count over 3
        R->>D: rollback
        R-->>W: DoingLimitReachedError
        W-->>P: 409 page, status kept
    else count 3 or less
        R->>D: commit
        W-->>P: 303 to the task
    end
```
