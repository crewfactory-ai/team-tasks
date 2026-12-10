# 0004. Task status

- Status: accepted
- Date: 2026-12-08

## Context

People move a task from "to do" to "done", sometimes back again.

## Decision

- A task has one status of three: `todo`, `doing` and `done`. A new task is `todo`.
- Any status may change to any other. There is no history of changes.
- Exception: no more than three tasks are `doing` at once. Creating a task as `doing`, or changing
  a task that is not `doing` to `doing`, is refused when three tasks are already `doing`. The API
  answers `409` with the code `doing_limit_reached`, and the task is not created or changed. The
  limit counts all tasks, and the rule lives in `app/db/repository.py`.
- The API filters lists by status with the query parameter `status`.

## Consequences

A new status is a change of `TaskStatus` in `app/schemas.py`, of the labels in `app/web/pages.py`
and of the tests. The column is text, so it needs no migration.
