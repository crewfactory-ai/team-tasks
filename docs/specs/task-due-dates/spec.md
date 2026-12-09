# Due dates on tasks, with overdue tasks in orange

## Problem Statement

Our team has no way to say when a task must be finished. Tasks have a title, notes and a status, but no due date, so nobody can see on the board which tasks are late. People must remember deadlines outside the board.

## Solution

Each task can have an optional due date: a calendar day, set, changed or removed through the REST API. The board and the task page show the due date. A task that is past its due date and not Done is overdue, and the board shows it in orange. A blocked task stays red even when it is overdue, and its due date still shows. Done tasks are never orange.

```mermaid
flowchart TD
    A[Tool or person calls the API] --> B{Create or change a task with due_date}
    B -->|valid calendar day| C[Due date stored]
    B -->|null on change| D[Due date removed]
    B -->|not a valid day| E[400 invalid_request, nothing changes]
    C --> F[Person opens the board or the task page]
    D --> F
    F --> G{Has a due date?}
    G -->|no| H[No date shown, usual look]
    G -->|yes| I{Status}
    I -->|Done| J[Date shown, never orange]
    I -->|Blocked| K[Date shown, red wins]
    I -->|To do or In progress| L{Today later than due date?}
    L -->|yes| M[Date shown, task in orange: overdue]
    L -->|no, due today or later| N[Date shown, usual look]
```

## User Stories

1. As an API user, I want to give a due date when I create a task, so that its deadline is recorded from the start.
2. As an API user, I want to create a task without a due date, so that tasks with no deadline keep working as today.
3. As an API user, I want the due date in every task answer (create, read, list, change), so that other tools can read deadlines.
4. As an API user, I want a task with no due date to answer due_date null, so that the field is always present.
5. As an API user, I want to change a task's due date with PATCH, so that I can move a deadline.
6. As an API user, I want PATCH with due_date null to remove the due date, so that I can drop a deadline when plans change.
7. As an API user, I want a PATCH that leaves out due_date to keep the current due date, so that partial changes stay partial.
8. As an API user, I want a due date that is not a valid calendar day (for example 2026-02-30, a time, or text) refused with 400 and the code invalid_request, so that bad data never gets stored.
9. As an API user, I want a refused request to change nothing, so that the task stays as it was.
10. As a team member, I want to see each task's due date on the board, so that I know what is coming up.
11. As a team member, I want to see the due date on the task page, so that I know the deadline when I look at one task.
12. As a team member, I want the task page to say there is no due date when none is set, so that a missing date is clear.
13. As a team member, I want a To do or In progress task whose due date has passed to show in orange on the board, so that late work stands out.
14. As a team member, I want the overdue task to also look overdue on its task page, so that the signal is the same everywhere.
15. As a team member, I want a task due today not to be overdue yet, so that orange only means the deadline was missed.
16. As a team member, I want a Done task never to be orange, so that the board stays focused on what still needs attention.
17. As a team member, I want a blocked task that is overdue to stay red with its due date shown, so that the two signals never clash.
18. As a team member, I want tasks with no due date to keep their current look, so that nothing changes for them.
19. As a team member, I want the due date to be escaped and the pages to have no JavaScript, so that the board stays safe and simple.

## Implementation Decisions

- A task gets an optional due_date field: a calendar day, without a time, written as YYYY-MM-DD in the API.
- The request models for create and change accept due_date; the response model always includes it, null when not set.
- PATCH keeps today's partial-change rule: a field left out keeps its value; due_date given as null removes it. The change model must tell "left out" from "null".
- A value that is not a valid calendar day answers 400 with the code invalid_request, like other validation errors.
- The schema change is a new numbered migration that adds a nullable due-date column to the tasks table. Applied migrations are not edited. Existing tasks get no due date.
- Only the repository queries the database, as today.
- Overdue rule: a task is overdue when it has a due date, its status is todo or doing, and today is later than the due date. A task due today is not overdue. Done tasks are never overdue. Blocked tasks may be past their date but keep the red blocked look.
- "Today" comes from one small clock function in the application (the server's current date), so tests can fix today.
- Pages (server-rendered, string.Template, every value escaped, no JavaScript, per ADR 0005): each board item shows its due date when it has one; an overdue item gets an overdue marker class styled orange in the layout's styles; a blocked item keeps its blocked class and red colour, never the overdue one. The task page shows "Due: <date>" or "No due date", and an overdue task's card gets the orange overdue look.
- The web forms do not change: due dates are set only through the API.

## Testing Decisions

- Good tests check outside behaviour only: API answers and rendered HTML, not internal functions or SQL.
- Seam 1, the REST API on /v1/tasks through the existing test client: create with and without a due date, read and list show it, PATCH changes it, PATCH with null clears it, PATCH without it keeps it, invalid days answer 400 invalid_request and change nothing.
- Seam 2, the rendered board and task pages through the same test client, with today fixed through the clock function: overdue To do and In progress tasks are orange; due today is not orange; Done is never orange; blocked and overdue stays red with its date shown; no due date keeps the usual look; values are escaped and there is no script.
- A migration test checks that the new migration applies and existing tasks get no due date.
- Prior art: the API tests and the page tests in the tests folder (for example the blocked-task tests that check the red classes on the board and the task page), and the migration test.

## Out of Scope

- Setting or changing a due date from the web forms (the Add a task form and the task page).
- Sorting or filtering tasks by due date, or an overdue filter on the board.
- Due times, time zones per user, reminders and notifications.
- Overdue counts on the board.

## Further Notes

- Answer: a due date is a calendar day only.
- Answer: only tasks that are not Done can be overdue.
- Answer: blocked and overdue shows red, and the due date still shows.
- Answer: due dates are set through the API only; the board and the task page show them.
- Answer: a task becomes overdue the day after its due date; due today is not overdue.
- Answer: sending due_date null removes the due date.
- Answer: no sorting or filtering by due date for now.
- Answer: test at the seams of the REST API and the rendered board and task pages, with a fixed today: yes.
- Answer: notes, "Nothing else." (both forms).
- No option was assumed; every question was answered.
- No duplicate found.
- spec-task: 01a25ba9-dcb8-7000-a414-0de7f70d559a
