# Architecture: board columns and a limit of three in Doing (#49)

## Context
The API and the web pages both call `app/db/repository.py`. `blocked` is already a TaskStatus; ADR 0004 lists three.

## Decisions
- D1: The rule lives in `create_task` and `update_task` of the repository, which raise `DoingLimitReachedError`. Why: one place below API and web. Alternative: a check in each route; they could differ.
- D2: Count and write run in one transaction that takes the SQLite write lock first. Why: two moves cannot both pass. Alternative: check, then write; racy.
- D3: `DOING_LIMIT = 3` is a constant. Alternative: a setting (out of scope).
- D4: The board calls `list_tasks` once per status (limit 100); its total is the count. Alternative: a count endpoint (out of scope).

## Components that change
- API: `errors.py` maps the error to 409.
- Database: `repository.py`. No migration.
- Web: `pages.py`, `task_list.html`, styles in `layout.html`.

## API change
POST and PATCH on `/v1/tasks` answer 409 `doing_limit_reached` for a move into Doing when Doing holds 3 or more. Staying in Doing or leaving it is never refused.

## Data model change
None. ADR 0004 gets the limit and Blocked.

## Page change
Board: four columns (To do, Doing, Done, Blocked) with counts, oldest first, an empty message, Blocked red, no filter links, `?status` ignored. A refused Start answers 409 with a message page and a link back.

## Test seams
The test client on `/v1/tasks` and on the web pages, with a temporary database.

```mermaid
sequenceDiagram
    participant C as Client
    participant R as API or web route
    participant P as repository
    participant D as SQLite
    C->>R: set status to doing
    R->>P: update_task(task, change)
    P->>D: lock, count doing
    alt move into Doing and count >= 3
        P-->>R: DoingLimitReachedError
        R-->>C: 409 doing_limit_reached
    else
        P->>D: write status, commit
        R-->>C: 200 task (web: 303)
    end
```
