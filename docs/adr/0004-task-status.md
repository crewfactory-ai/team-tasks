# 0004. Task status

- Status: accepted
- Date: 2026-12-08

## Context

People move a task from "to do" to "done", sometimes back again.

## Decision

- A task has one status of four: `todo`, `doing`, `done` and `blocked`. A new task is `todo`.
- Any status may change to any other. There is no history of changes.
- The API filters lists by status with the query parameter `status`.
- At most three tasks may be in `doing`. Creating a task in `doing`, or setting a task to `doing`,
  when three are already there is refused: the repository raises `DoingLimitReachedError`, the API
  answers 409 with the code `doing_limit_reached`, and nothing is stored.
- A task that is already in `doing` is never refused, and an edit that does not set `doing` is never
  refused, so tasks that were in `doing` before the limit stay there.
- The repository counts and writes under one process lock, so two requests cannot both pass at two.
  The limit is fixed in the code, not a setting.

## Consequences

A new status is a change of `TaskStatus` in `app/schemas.py`, of the labels in `app/web/pages.py`
and of the tests. The column is text, so it needs no migration. The web pages reuse the repository rule, so they must answer
`DoingLimitReachedError` too.
