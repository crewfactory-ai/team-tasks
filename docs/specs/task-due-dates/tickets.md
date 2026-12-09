# Tickets: due dates on tasks (#33)

## T01: Due dates in the tasks API

### Parent
#33

### What to build
An API user can set, change and remove an optional due date (a calendar day, YYYY-MM-DD) on a task, and reads it in every task answer. A new migration adds a nullable due-date column; existing tasks get no due date.

### Acceptance criteria
- [ ] POST /v1/tasks with a due_date stores it and answers it; without one answers due_date null.
- [ ] GET one task, the task list and PATCH answers always include due_date.
- [ ] PATCH with due_date changes it; due_date null removes it; leaving it out keeps it.
- [ ] A due_date that is not a valid calendar day (2026-02-30, a time, text) answers 400 invalid_request and changes nothing.
- [ ] A new numbered migration adds the nullable column; the migration test shows it applies and existing tasks have no due date.
- [ ] Only the repository queries the database.

### Blocked by
None (can start immediately)

## T02: Due dates and overdue orange on the board and task page

### Parent
#33

### What to build
A team member sees each task's due date on the board and the task page. A To do or In progress task whose due date has passed shows in orange; due today, Done and no-date tasks keep their look; a blocked task stays red with its date shown. Today comes from one clock function that tests fix.

### Acceptance criteria
- [ ] The board shows each task's due date when it has one.
- [ ] The task page shows "Due: <date>" or "No due date".
- [ ] With today fixed, overdue To do and In progress tasks get the orange overdue look on the board and the task page.
- [ ] A task due today is not orange; a Done task is never orange; a task with no due date keeps its look.
- [ ] A blocked overdue task keeps its red blocked classes, never the overdue one, and shows its date.
- [ ] Values are escaped and the pages have no script; the web forms do not change.

### Blocked by
T01
