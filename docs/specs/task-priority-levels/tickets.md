# Tickets: task priority (#37)

## T01: Task priority in the API and the database (area:backend)

## Parent

#37

## What to build

An API user can set, change, read and filter tasks by priority (low, medium, high, super_high). A task created without one is medium, and tasks that existed before are medium.

## Acceptance criteria

- [ ] A new numbered migration adds a non-null priority column, default medium; existing tasks become medium (migration test).
- [ ] POST /v1/tasks accepts priority and defaults to medium; every task answer includes priority.
- [ ] PATCH changes the priority; a PATCH that leaves it out keeps it; null is refused.
- [ ] GET /v1/tasks?priority= filters alone and with status, offset and limit; total counts the matching tasks; order stays oldest first.
- [ ] An invalid priority in a body or the filter answers 400 invalid_request and changes nothing.

## Blocked by

- None (can start immediately)

## T02: Priority on the board and the task page (area:frontend)

## Parent

#37

## What to build

A team member picks a priority in the Add a task form, sees it as a label on the board and the task page, changes it on the task page, and filters the board by priority together with status.

## Acceptance criteria

- [ ] The Add a task form has a priority select with Medium preselected, and stores the chosen priority.
- [ ] The board and the task page show the priority label (Low, Medium, High, Super high), with no new colour.
- [ ] The task page has a form that changes the priority and redirects back showing the new value; an unknown value answers 400 with a short message page.
- [ ] The board has priority filter links (All, Low, Medium, High, Super high) that keep the chosen status, and the status links keep the chosen priority; the count matches the list.
- [ ] An unknown priority in the board's address is ignored; every value is escaped and there is no script.

## Blocked by

- T01
