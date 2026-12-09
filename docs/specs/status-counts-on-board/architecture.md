# Architecture: Status counts on the board and in the API

## Context
Spec #41. Only the repository module queries the database (ADR 0002). Pages are server-rendered, every value escaped, no JavaScript (ADR 0005). The status column already holds the data; the code has four statuses.

## Decisions
1. One repository operation, count_by_status, returns the four counts, 0 for an empty status. Why: the API and the board share one rule, so their numbers match. Alternative: count in each caller from the task list; rejected, it pages through all tasks.
2. GET /v1/tasks/counts is declared before /{task_id}. Why: otherwise "counts" is read as a task id and answers 422. Alternative: another path; rejected, the spec names this one.
3. A response model TaskCounts in app/schemas.py with four integer members. Why: it appears in the API documentation. Alternative: a bare dict; rejected.
4. The strip always counts the whole board and ignores the status filter. Why: the spec says so.

## Components that change
- API: tasks router, schemas.
- Database and migrations: repository only. No migration.
- Web pages: board page and its template.

## API change
GET /v1/tasks/counts, no parameters, answers 200 with {todo, doing, done, blocked} as integers. No new error. The task list answer is unchanged.

## Data model change
None.

## Page change
A strip above the task list on the board only: To do, In progress, Done, Blocked, each with its count, 0 included.

## Test seams
The HTTP test client, as in the existing tests: the counts endpoint (empty, each status, add, move, block, delete, list unchanged) and the board page (four labels, zeros, filter does not change counts, no script tag, escaping).

## Main request
```mermaid
sequenceDiagram
    participant C as Client
    participant R as tasks router
    participant Q as repository
    participant D as database
    C->>R: GET /v1/tasks/counts
    R->>Q: count_by_status(session)
    Q->>D: count tasks grouped by status
    D-->>Q: rows
    Q-->>R: four counts, 0 filled
    R-->>C: 200 todo, doing, done, blocked
```
The board page calls the same repository operation.
