# Tickets for #76: Board columns and a limit of three tasks in Doing

## T01: Refuse a fourth task in Doing in the REST API

Area: backend. Blocked by: None.

## Parent

#76

## What to build

The team's tools cannot put more than three tasks in Doing. A request that creates a task with the status Doing, or sets a task to Doing, is refused with 409, the code doing_limit_reached and a message saying that Doing holds three tasks and one must move out first. The task keeps its old status and nothing changes. The limit of three is one constant. The rule is a shared check in the repository, run in one transaction with the write, so the web pages can reuse it. Other changes to a task in Doing, and moves out of Doing, always work. If Doing is already over three, nothing is changed and new moves in are refused until Doing holds two or fewer.

## Acceptance criteria

- [ ] The third task may enter Doing; the fourth is refused with 409, code doing_limit_reached and a message, and keeps its status
- [ ] A task created with the status Doing is refused when Doing is full
- [ ] After a task leaves Doing, another may enter
- [ ] A PATCH of the title of a task in Doing works when Doing is full
- [ ] With more than three tasks in Doing at the start, every other change works and new moves into Doing are refused
- [ ] Existing endpoints, fields and error codes stay as they are
- [ ] Tests use the HTTP test client and carry the criterion ID in their name

## Blocked by

None (can start immediately)

## T02: Show the board as one column for each status

Area: frontend. Blocked by: None.

## Parent

#76

## What to build

The board page shows four columns in the order To do, In progress, Done, Blocked. Each column lists its tasks oldest first (the first 100), each linking to its task page, and blocked tasks stay red. Each heading shows the count of tasks in its column. An empty column says that it has no tasks. The add-task form stays on the page. The status filter links and their query parameter are gone. The API list endpoint does not change.

## Acceptance criteria

- [ ] The board shows four columns with the right tasks, oldest first, each linked to its page
- [ ] Each column heading shows its count
- [ ] Blocked tasks stay red
- [ ] An empty column says it has no tasks
- [ ] The add-task form is still on the board
- [ ] The filter links are gone
- [ ] Pages stay server rendered, escaped and without JavaScript
- [ ] Tests use the HTTP test client and carry the criterion ID in their name

## Blocked by

None (can start immediately)

## T03: Show a clear refusal on the web pages when Doing is full

Area: frontend. Blocked by: T01.

## Parent

#76

## What to build

When someone presses Start (or any status button) on a task page and the move would make a fourth task in Doing, the web shows a page with the same plain message, a link back to the task, and the status 409. The task keeps its old status. Moves out of Doing and a new task that starts as To do are never refused. The page uses the shared check from T01.

## Acceptance criteria

- [ ] Start on a fourth task shows the refusal message with a 409 status and a link back
- [ ] The task keeps its old status after a refusal
- [ ] Moving a task out of Doing, and then another in, works
- [ ] Adding a task as To do is never limited
- [ ] The message text is escaped and the page has no JavaScript
- [ ] Tests use the HTTP test client and carry the criterion ID in their name

## Blocked by

- T01
