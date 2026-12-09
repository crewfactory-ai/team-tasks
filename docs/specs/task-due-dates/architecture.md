# Architecture: due dates on tasks (#33)

## Context
Tasks have title, notes, status (ADR 0004). FastAPI, SQLite, plain SQL migrations (ADR 0002, 0003), server-rendered pages (ADR 0005).

## Decisions
- D1 due_date is a strict YYYY-MM-DD day. Why: Pydantic date also takes timestamps and datetimes. Alt: plain date (too loose).
- D2 PATCH keeps exclude_unset: left out keeps, null clears. Alt: a sentinel (not needed).
- D3 today() is a FastAPI dependency the pages use; tests override it. Alt: monkeypatch.
- D4 is_overdue(task, today) is one pure function in the web module: todo/doing and today > due_date. Blocked keeps red.

## Components that change
- API: schemas TaskIn, TaskUpdate, TaskOut; to_out.
- Database: migration 0002 adds tasks.due_date (DATE, nullable); model and repository.
- Web: board item, task page, layout styles (.overdue orange).

## API change
POST and PATCH /v1/tasks accept due_date; every answer has due_date (null if unset). Bad day: 400 invalid_request, nothing changes.

## Data model change
tasks.due_date DATE NULL. Existing rows stay NULL.

## Page change
Board item shows the date; overdue item gets class overdue. Task page: "Due: <date>" or "No due date"; overdue card is orange. Blocked never gets overdue. All values escaped, no script.

## Test seams
1 /v1/tasks via test client. 2 board and task page HTML with today overridden. 3 migration test.

```mermaid
sequenceDiagram
    participant B as Browser
    participant P as Pages
    participant C as today()
    participant R as Repository
    participant D as SQLite
    B->>P: GET /
    P->>C: today
    P->>R: list_tasks
    R->>D: SELECT tasks with due_date
    D-->>R: rows
    R-->>P: tasks
    P->>P: is_overdue per task
    P-->>B: HTML, overdue items orange
```
