# Architecture: Due dates on tasks (#24)

Spec: team-tasks/docs/specs/task-due-dates/spec.md

## Context

Tasks are stored in SQLite through SQLAlchemy (ADR 0002). Schema changes are plain SQL files applied once in name order (ADR 0003). The web pages are server-rendered with string.Template and escaped values (ADR 0005). The HTTP 400 handler already maps request validation errors to the code invalid_request. A task has id, title, notes, status and created_at today.

## Decisions

1. Store the due date as a nullable DATE column, added by a new migration 0002_add_task_due_date.sql. Why: applied migrations are never edited, and a nullable column leaves existing tasks without a date. Alternative: a separate due_dates table, rejected because the spec has one optional field per task.
2. Type the field as a Python date in the model and in the schemas. Why: pydantic refuses a value that is not a calendar date, such as 2026-02-30, and the existing handler answers 400 invalid_request with nothing stored. Alternative: a string field with manual parsing, rejected because it duplicates validation.
3. Keep the partial-update rule of the existing code. TaskUpdate gets due_date: date | None = None, and update_task already uses exclude_unset, so an omitted field keeps its value and an explicit null clears it. Alternative: a separate clear endpoint, rejected because the spec asks for one update path.
4. Compute overdue when a page is rendered and never store it. A pure function is_overdue(due_date, status, today) in app/web/pages.py returns true when the date is set, the status is not done and the date is before today. Why: no stored flag can go stale, and the API stays unchanged for this rule. Alternative: a stored overdue flag, rejected for staleness. Today is the server's date, as the spec assumes.
5. The web pages only display the date. Setting it on the pages stays out of scope, as the spec says.

## Components that change

- API: app/schemas.py (TaskIn, TaskUpdate and TaskOut gain due_date); app/api/tasks.py (to_out copies due_date).
- Database and migrations: app/db/models.py (Task.due_date); app/db/repository.py (create_task passes due_date); new file migrations/0002_add_task_due_date.sql.
- Web pages: app/web/pages.py (item and task_detail, and is_overdue); the templates under app/web/templates/ gain an overdue class and a due-date line.

## API change

- POST /v1/tasks accepts an optional due_date as a calendar date, past dates included.
- PATCH /v1/tasks/{id} accepts due_date. A null value clears it. An omitted field keeps the value.
- Every task answer (POST, GET one, PATCH, GET list) has due_date as a YYYY-MM-DD string or null.
- An invalid date gives 400 with code invalid_request, and nothing is stored or changed.

## Data model change

tasks gains due_date DATE NULL. No index, because the board reads at most 100 rows and does not sort by due date.

## Page change

- Board (/): a task with an overdue due date is marked in orange. Done tasks, tasks without a date and tasks with a future date are not marked. Blocked tasks count as not done. The status filter and the counts do not change.
- Task page (/tasks/{id}): shows the due date as YYYY-MM-DD, or "No due date." when there is none, and marks it in orange when it is overdue.

## Test seams

- API: the HTTP client on /v1/tasks for create, patch, get and list, including the 400 case.
- Pages: the HTML of / and /tasks/{id}. Tests set due dates one day before and one day after the real date, so no clock mock is needed and no dependency is added.
- Pure rule: is_overdue, called directly with its inputs.
- Migration: apply_migrations on a database that already has a task from 0001, which must keep the task with a null due date.

## Main request sequence

```mermaid
sequenceDiagram
    participant C as API client
    participant A as Tasks API
    participant V as Schemas
    participant R as Repository
    participant D as SQLite
    participant P as Task pages
    C->>A: POST /v1/tasks with title and due_date
    A->>V: validate TaskIn
    alt due_date is not a calendar date
        V-->>A: validation error
        A-->>C: 400 invalid_request, nothing stored
    else valid or omitted
        A->>R: create_task
        R->>D: insert row with due_date
        D-->>R: stored
        R-->>A: task
        A-->>C: 201 with due_date or null
    end
    C->>P: GET / (board)
    P->>D: list tasks
    D-->>P: rows
    P-->>C: orange mark when not done and past due
```
