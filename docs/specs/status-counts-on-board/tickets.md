# Tickets: Status counts on the board and in the API

## T01: Counts endpoint GET /v1/tasks/counts

Area: backend
Labels: enhancement, ready-for-agent, area:backend

### Parent

#41

### What to build

An integrator calls GET /v1/tasks/counts and gets the number of tasks for each of the four statuses (todo, doing, done, blocked) in one request, 0 for a status with no task. The repository gets one read-only operation that counts all tasks by status; the route is declared so it is not mistaken for a task id; the answer has a response model in the schemas so that it shows in the API documentation. The task list answer and the other endpoints do not change. No migration.

### Acceptance criteria

- [ ] An empty database answers 200 with 0 for all four statuses.
- [ ] Tasks in each status give the right counts, and the answer always holds all four members as integers.
- [ ] Adding, moving, blocking and deleting a task change the counts.
- [ ] The existing task list answer is unchanged.
- [ ] The endpoint shows in the API documentation with its response model.
- [ ] Tests (named with the criterion ID) and the linter pass.

### Blocked by

None (can start immediately)

## T02: Status counts strip on the board

Area: frontend
Labels: enhancement, ready-for-agent, area:frontend

### Parent

#41

### What to build

A team member opens the board and sees a strip above the task list with one count for each status: To do, In progress, Done, Blocked, side by side. The strip always shows all four, zeros included, always counts the whole board even when the list is filtered by a status, and appears on the board page only. It reads the counts from the repository operation that T01 adds, uses the existing status labels, and is rendered on the server with every value escaped and no JavaScript.

### Acceptance criteria

- [ ] The board shows the four labels with their counts, and 0 on an empty board.
- [ ] Filtering the board by a status does not change the counts.
- [ ] The counts update after a task is added, moved, blocked, unblocked or deleted.
- [ ] The strip is not on the task pages, and the page has no script tag.
- [ ] Tests (named with the criterion ID) and the linter pass.

### Blocked by

- T01: Counts endpoint GET /v1/tasks/counts
