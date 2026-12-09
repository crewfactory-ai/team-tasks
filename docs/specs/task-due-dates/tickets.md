## T01: Store and serve the optional due date through the API

### Parent

#24

### What to build

An API client can give a task an optional calendar date when it creates or changes the task, clear it with null, and read it back on every task answer. A date that is not valid is refused with invalid_request, and nothing is stored.

### Acceptance criteria

- [ ] A new migration adds the optional due date column, and a task that existed before it has no due date.
- [ ] POST /v1/tasks with a due_date, including a past date, stores it; without one the task has no due date.
- [ ] PATCH /v1/tasks/{id} sets a new due date, a null value clears it, and an omitted field keeps the value.
- [ ] Every task answer includes due_date as YYYY-MM-DD or null.
- [ ] An invalid calendar date gives 400 with code invalid_request, and the task is not created or changed.

### Area

area:backend

### Blocked by

None (can start immediately)

## T02: Show overdue due dates on the board and the task page

### Parent

#24

### What to build

A team member sees on the board which tasks are late, and sees the due date on each task page with an orange mark when it is overdue.

### Acceptance criteria

- [ ] On the board, a task that is not done and whose due date is before today is shown in orange.
- [ ] A done task is never shown in orange, and a blocked task with a past date is shown in orange.
- [ ] A task without a due date, or with a future date, is not shown in orange.
- [ ] The task page shows the due date as YYYY-MM-DD, or "No due date." when there is none.
- [ ] The task page marks the due date in orange only when the task is overdue.
- [ ] The status filter and the status counts on the board work as before.

### Area

area:frontend

### Blocked by

T01 (#<number of T01>)
