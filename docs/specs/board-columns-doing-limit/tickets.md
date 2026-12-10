# Tickets for #98

## T01: Refuse a fourth task in progress in the API
Area: backend. Blocked by: none.

## Parent

#98

## What to build

No more than three tasks can be `doing` at once. Creating a task with status `doing`, or patching a task that is not `doing` to `doing`, is refused when three tasks are already `doing`: the API answers `409` with `{"code": "doing_limit_reached", "message": ...}` and the task is not created or changed. One rule below the routes, so the web pages can reuse it. The count and the change run in one transaction. The 409 is in the OpenAPI schema of both routes. The decision record on task status is amended.

## Acceptance criteria

- [ ] A fourth task is refused on create and on patch with 409 and `doing_limit_reached`; the task is unchanged after a refusal
- [ ] The third task is accepted; the slot is free again after one task leaves In progress
- [ ] A task already `doing` can be patched (title, notes, status `doing`) without refusal
- [ ] Moves to done, blocked and todo are accepted when three are `doing`
- [ ] The limit counts all tasks, and two requests at once never give four `doing`
- [ ] The 409 body follows the error body (`code`, `message`) and is in OpenAPI
- [ ] The decision record on task status states the exception for `doing`
- [ ] Tests at the HTTP API seam; tests and lint pass

## Blocked by

None (can start immediately)

---

## T02: Show the board as four columns with a limit message
Area: frontend. Blocked by: T01.

## Parent

#98

## What to build

The board shows four columns in the order To do, In progress, Done, Blocked, each with its title and task count. Each task is a card in the column of its status, links to its task page, stays red when blocked, and has one button for the next status (Start, Mark done, Reopen, Unblock). The page stays server-rendered with escaped values and no JavaScript. The status filter links stay; a chosen filter shows only that column. A move into In progress that the rule refuses shows a `409` page with "In progress is full: at most 3 tasks. Finish or block one first." and a link to the board; the task keeps its status. The same holds on the task page buttons. A new task from the form starts in To do.

## Acceptance criteria

- [ ] Four columns in order, each with a count; each task in the column of its status
- [ ] Blocked cards are shown in red
- [ ] A card button moves the task to its next column
- [ ] The fourth move into In progress answers 409 with the message and a link back; the task keeps its status
- [ ] Moves out of In progress and to other statuses are never refused
- [ ] The filter shows one column; the limit still counts all tasks
- [ ] The task page buttons follow the same rule
- [ ] Tests at the board page seam; tests and lint pass

## Blocked by

- T01 (Refuse a fourth task in progress in the API)
