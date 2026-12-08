# 0004. Task status

- Status: accepted
- Date: 2026-12-08

## Context

People move a task from "to do" to "done", sometimes back again.

## Decision

- A task has one status of three: `todo`, `doing` and `done`. A new task is `todo`.
- Any status may change to any other. There is no history of changes.
- The API filters lists by status with the query parameter `status`.

## Consequences

A new status is a change of `TaskStatus` in `app/schemas.py`, of the labels in `app/web/pages.py`
and of the tests. The column is text, so it needs no migration.
