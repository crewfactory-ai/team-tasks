# 0004. Task status

- Status: accepted
- Date: 2026-12-08

## Context

People move a task from "to do" to "done", sometimes back again.

## Decision

- A task has one status of three: `todo`, `doing` and `done`. A new task is `todo`.
- Any status may change to any other. There is no history of changes.
- The API filters lists by status with the query parameter `status`.
- At most three tasks are in `doing` at the same time (`DOING_LIMIT` in `app/db/repository.py`).
  Only a move into `doing` counts: a new task created as `doing`, or a task of another status
  changed to `doing`. A task already in `doing` that is saved again as `doing` is accepted, so a
  board over the limit can still move tasks out.
- When the limit is reached, `POST /v1/tasks` and `PATCH /v1/tasks/{id}` answer 409 with the code
  `doing_limit_reached` and a message. Nothing is stored. Both routes document the 409 answer.

## Consequences

A new status is a change of `TaskStatus` in `app/schemas.py`, of the labels in `app/web/pages.py`
and of the tests. The column is text, so it needs no migration.
