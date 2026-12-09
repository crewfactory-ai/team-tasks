# Architecture: task priority (#37)

## Context
Tasks have a status only. Add a priority (low, medium, high, super_high), default medium, through the API, the repository and the pages.

## Decisions
- Priority is a Literal TaskPriority in the schemas, like TaskStatus (ADR 0004). Why: one validation place, 400 invalid_request. Alt: DB enum, refused (text column, ADR 0004).
- New SQL migration, next free number, NOT NULL DEFAULT 'medium'. Why: old rows become medium (ADR 0003). Alt: nullable, refused.
- The repository list_tasks gains an optional priority filter. Why: only it queries the DB (ADR 0002).
- Pages keep both filters in the query string, no JS (ADR 0005).

## Components that change
- API: schemas, tasks router.
- Database: Task model, repository, new migration.
- Web: board, add form, task page, POST /tasks/{id}/priority.

## API change
POST and PATCH /v1/tasks accept priority; every TaskOut returns it; GET /v1/tasks?priority=&status= filters, total counts matches.

## Data model change
tasks.priority TEXT NOT NULL DEFAULT 'medium'.

## Page change
Priority select (Medium preselected), labels, a priority filter row keeping status, a change form on the task page.

## Test seams
REST API and rendered pages via the test client; the migration test.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as GET /v1/tasks
    participant R as repository
    participant D as SQLite
    C->>A: ?priority=high&status=doing
    A->>A: validate (400 invalid_request)
    A->>R: list_tasks(priority, status)
    R->>D: SELECT, oldest first
    D-->>R: rows, count
    R-->>A: tasks, total
    A-->>C: TaskPage with priority
```
