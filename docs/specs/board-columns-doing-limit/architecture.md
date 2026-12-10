# Architecture: board columns and Doing limit

## Context
FastAPI, SQLAlchemy, SQLite. Pages are server-rendered (ADR 0005). The repository is the only module that queries the database (ADR 0002). Status is text: no migration.

## Decisions
1. The rule lives in the repository: create_task and update_task raise DoingLimitReachedError before any write. Why: the API and the pages share one rule. Alternative: a check in each route; it can drift.
2. DOING_LIMIT = 3 is a constant next to the rule. Alternative: a setting; out of scope.
3. Only a move into Doing counts (a new task in Doing, or another status changed to Doing). Doing saved as Doing passes, so a board over the limit can still move tasks out.
4. The board calls list_tasks once for each status; no new query. A filter link shows only that column.

## Components that change
- API: errors.py (409 handler), tasks.py (documents 409 on POST and PATCH).
- Database: repository.py only. No migration.
- Web: pages.py, task_list.html, a refusal page; ADR 0004 updated.

## API change
POST /v1/tasks and PATCH /v1/tasks/{id} answer 409 {code: doing_limit_reached, message}. Nothing is stored.

## Data model change
None.

## Page change
Board: four columns (To do, In progress, Done, Blocked) with count, empty text, Blocked in red. A refused Start shows a 409 page with a link to the board.

## Test seams
The HTTP test client on the API and on the pages, with the test database.

```mermaid
sequenceDiagram
  participant C as Client
  participant R as Route
  participant P as Repository
  C->>R: set status to doing
  R->>P: update_task
  P->>P: count tasks in Doing
  alt fewer than 3, or already Doing
    P-->>R: task saved
    R-->>C: 200 or redirect
  else 3 in Doing
    P-->>R: DoingLimitReachedError
    R-->>C: 409 doing_limit_reached
  end
```
