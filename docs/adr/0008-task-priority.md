# 0008. Task priority

- Status: accepted
- Date: 2026-12-09

## Context

People want to tell the urgent tasks from the others, and to list the tasks of one priority.

## Decision

- A task has one priority of four levels: `super_high`, `high`, `medium` and `low`.
- A new task is `high` when no priority is given.
- Every task that exists before migration `0002` becomes `high`.
- The API filters lists by priority with the query parameter `priority`, alone or with `status`.
  A priority outside the four levels answers 400 with the code `invalid_request`.

## Consequences

The column is text with a default, like the status (ADR 0004). A new level is a change of
`TaskPriority` in `app/schemas.py`, of the labels in `app/web/pages.py` and of the tests.
The column has no index, as the board shows at most 100 tasks.
