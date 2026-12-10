# 0008. A limit of three tasks in Doing

- Status: accepted
- Date: 2026-12-09

## Context

The team starts too much at once. ADR 0004 lets any status change to any other, so nothing stops
a fourth task from entering Doing.

## Decision

- This extends ADR 0004. At most three tasks may have the status `doing`. The limit is fixed, not a setting.
- Only Doing counts. Blocked, To do and Done tasks do not use a slot.
- A task created in Doing, or moved into Doing from another status, is refused when Doing already
  holds three or more tasks. A change to a task already in Doing is never refused.
- Tasks that are over the limit stay as they are. Only one more move into Doing is refused.
- The check lives in `app/db/repository.py`, in the same session as the write, and raises
  `DoingLimitReachedError`. The pages and the API both write through it.
- The API answers `409` with the code `doing_limit_reached` and a message that names the limit.

## Consequences

The limit is stored nowhere, so there is no migration. A page that changes a status must handle
`DoingLimitReachedError`. API clients must handle the new `409` answer on create and update.
