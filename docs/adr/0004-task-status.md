# 0004. Task status

- Status: accepted
- Date: 2026-12-08

## Context

People move a task from "to do" to "done", sometimes back again. A task can also be stuck, and a
long Doing column hides what is really in progress.

## Decision

- A task has one status of four: `todo`, `doing`, `done` and `blocked`. A new task is `todo`.
- Any status may change to any other, with one exception: Doing holds at most three tasks
  (`DOING_LIMIT = 3` in `app/db/repository.py`). A move into Doing, by a status change or by
  creating a task with status `doing`, is refused when Doing already holds three or more tasks.
  The API answers 409 with the code `doing_limit_reached`.
- A change that keeps a task in Doing, or moves it out, is never refused, also when Doing holds
  more than three tasks.
- The rule lives in `create_task` and `update_task` of the repository. The count and the write run
  in one transaction that takes the SQLite write lock first, so two moves cannot both pass.
- There is no history of changes.
- The API filters lists by status with the query parameter `status`.

## Consequences

A new status is a change of `TaskStatus` in `app/schemas.py`, of the labels in `app/web/pages.py`
and of the tests. The column is text, so it needs no migration. The limit is a constant, not a
setting.
