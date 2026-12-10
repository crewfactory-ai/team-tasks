# Architecture: Task priority levels with a filter (#102)

## Context

Tasks have a status (todo, doing, done, blocked). The REST API (`app/api/tasks.py`) and the server-rendered pages (`app/web/pages.py`) both go through `app/db/repository.py`, the only module that queries the database (ADR 0002). Migrations are plain numbered SQL (ADR 0003). The spec adds a four-level priority, a default of High, and a priority filter that works with the status filter.

## Decisions

1. **Priority is a text column with a Literal type.** Why: it mirrors `TaskStatus` (ADR 0004), so no new mechanism. Alternative: a lookup table, rejected as too much for four fixed levels.
2. **One new migration `0002`** adds `priority TEXT NOT NULL DEFAULT 'high'`, which sets every existing task to High. Why: SQLite adds a NOT NULL column with a default in one statement, and no applied migration changes. Alternative: add it nullable and backfill, rejected as two steps for no gain.
3. **`list_tasks` takes an optional `priority` next to `status`.** Why: the repository stays the one seam, and the API and the pages share the filter and the total. Alternative: filter in the pages, rejected because the total and paging would drift.
4. **The API refuses a bad priority, the pages ignore it in an address.** Why: it follows the spec and today's status behaviour. A bad form value answers 400 with a page.
5. **A short ADR 0008 records the levels, the default and the existing tasks.** It is written by the backend ticket.

## Components that change

- API: `app/api/tasks.py` (`to_out`, list filter), `app/schemas.py` (`TaskPriority`, `TaskIn`, `TaskUpdate`, `TaskOut`).
- Database and migrations: `app/db/models.py`, `app/db/repository.py`, new `migrations/0002_add_task_priority.sql`, ADR 0008.
- Web pages: `app/web/pages.py`, `task_list.html`, `task_detail.html`.

## API change

- `POST /v1/tasks`: optional `priority`, default `high`.
- `PATCH /v1/tasks/{id}`: optional `priority`, only given fields change.
- Every task response carries `priority`.
- `GET /v1/tasks?priority=<level>` works with `status`, `offset` and `limit`. The total counts matching tasks, and the order stays oldest first. An unknown value answers 400 `invalid_request`.
- Values: `super_high`, `high`, `medium`, `low`. The API docs list them through the schema.

## Data model change

Table `tasks` gets `priority TEXT NOT NULL DEFAULT 'high'`. No index, as the board shows at most 100 tasks.

## Page change

- Add a task form: a priority choice with High selected.
- Board: a plain text label on each task, and a second row of links (All, Super High, High, Medium, Low). Each row keeps the other row's choice. The heading count follows both filters.
- Task page: shows the priority and has a form posted to `/tasks/{id}/priority`. An unknown value answers 400 with a page.
- No JavaScript. All values escaped.

## Test seams

- The REST API under `/v1/tasks`: create with and without a priority, a bad priority gives 400, a partial update of the priority only, the filter alone and with status, total, paging and order.
- The rendered pages: the board and the task page, as the spec lists.
- Migration: tasks that exist before `0002` get High.
- Tests assert only the HTTP answer, the body and the page.

## Sequence

```mermaid
sequenceDiagram
  actor P as Person
  participant W as Web pages
  participant A as REST API
  participant R as repository
  participant D as SQLite
  P->>W: GET /?priority=super_high&status=doing
  W->>R: list_tasks(status, priority)
  R->>D: SELECT with both filters, oldest first
  D-->>R: rows and total
  R-->>W: tasks, total
  W-->>P: board with labels and two filter rows
  P->>A: GET /v1/tasks?priority=bogus
  A-->>P: 400 invalid_request
```
