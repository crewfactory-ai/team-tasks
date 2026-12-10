# Architecture: board columns and a Doing limit (#76)

## Context
The board is one list with filter links. API and web both change status through repository.create_task and update_task, unchecked (ADR 0004: any status to any other).

## Decisions
- The rule sits in the repository: a move into Doing raises DoingLimitError when Doing holds 3 or more. Why: both entry points use it, so they cannot drift. Alternative: a check in each entry point.
- The count and the write share one transaction that holds the write lock. Why: two requests cannot both pass. Alternative: check, then write.
- DOING_LIMIT = 3 is one constant. Alternative: a setting (out of scope).
- Refusal is 409 with code doing_limit_reached. Alternative: 400.
- This is an exception to ADR 0004; this note is its record (no ADR file, by platform rule).

## Components that change
- API: errors.py handler, tasks.py responses.
- Database: repository.py. No migration.
- Web: pages.py, task_list.html.

## API change
POST /v1/tasks and PATCH /v1/tasks/{id} may answer 409 {code, message}. Nothing else changes.

## Data model change
None.

## Page change
Board: columns To do, In progress, Done, Blocked, each with a count and "no tasks" when empty; filter links removed. The status post answers a 409 page with a link back.

## Test seams
TestClient on /v1/tasks and on the pages (test_tasks_api.py, test_web.py). Watch #73 and #75 (same page).

```mermaid
sequenceDiagram
  Client->>API: PATCH /v1/tasks/id status=doing
  API->>Repository: update_task
  Repository->>DB: count doing, write (one transaction)
  alt Doing holds 3 or more
    Repository-->>API: DoingLimitError
    API-->>Client: 409 doing_limit_reached
  else
    API-->>Client: 200 task
  end
```
