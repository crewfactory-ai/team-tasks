## Problem Statement

Our team cannot see when a task is due. A task has no date today, so people cannot tell which tasks are late, and the board shows no deadlines.

## Solution

Each task can have an optional due date, written as a calendar date such as 2026-12-31. The due date is set through the API when a task is created, and it can be changed or cleared later. On the board, a task that is not done and whose due date has passed is shown in orange. The task page shows the due date too, with the same orange mark when the task is overdue. Tasks without a due date look as they do today.

```mermaid
flowchart TD
    A[Someone creates or edits a task through the API] --> B{Gives a due date?}
    B -- No --> C[Task has no due date]
    B -- Yes --> D[Task keeps the calendar date]
    C --> E[Board and task page show the task]
    D --> E
    E --> F{Not done and the date has passed?}
    F -- Yes --> G[Shown in orange]
    F -- No --> H[Shown as usual]
```

## User Stories

1. As a team member, I want to give a task a due date through the API, so that everyone knows when it is needed.
2. As a team member, I want a task to have no due date, so that tasks without a deadline stay simple.
3. As a team member, I want to change a task's due date later, so that I can update plans.
4. As a team member, I want to clear a task's due date, so that a task without a deadline is not shown as late.
5. As a team member, I want to enter a task with a past due date, so that I can record late work.
6. As a team member, I want overdue tasks in orange on the board, so that I see what is late at a glance.
7. As a team member, I want the task page to show the due date and the orange mark, so that I see the status when I open a task.
8. As a team member, I want a done task never to show as overdue, so that finished work is not flagged.
9. As a team member, I want the due date to be a calendar date, so that time zones do not confuse it.
10. As an API client, I want every task answer to include its due date, so that other tools can show it.
11. As an API client, I want an invalid due date refused with a clear error, so that bad dates are never stored.
12. As a team member, I want the existing status filter and the other board features to work as before, so that nothing I use changes.

## Implementation Decisions

- A task gets one optional due date, stored as a calendar date with no time and no time zone. Existing tasks have no due date. The change is a new numbered migration; applied migrations are not edited.
- Creating a task accepts an optional due date. Any valid calendar date is accepted, including a past date.
- Changing a task accepts a due date, and a null value clears it. When the field is left out, the due date keeps its value. The other fields behave as before.
- Every task answer of the API includes the due date, or null when there is none.
- A due date that is not a valid calendar date is refused with the code invalid_request, and nothing is stored or changed.
- A task is overdue when it has a due date, its status is not done, and the due date is before today. A blocked task is not done, so it can be overdue.
- The board marks overdue tasks in orange. The task page shows the due date and marks it in orange when the task is overdue.
- Setting or changing the due date on the web pages is not part of this change. The API is the only way to set it.

## Testing Decisions

- A good test checks only what a client sees: the API answers for creating, changing, clearing and reading a task, and the HTML of the board and the task page. It does not check how the date is stored.
- Modules tested: the task API, the board and task pages, and the migration that adds the due date.
- Prior art: the existing API tests for tasks, the page tests for the board and the task page, and the migration test in the tests folder.
- Cases to cover: create with a due date, create without one, create with a past date, create with an invalid date; change a due date; clear it with null; leave it out and keep it; read it back; overdue and orange on the board; orange on the task page; not orange when done; not orange when the date is in the future; the migration adds the column and keeps existing tasks.

## Out of Scope

- Setting or changing the due date on the web pages.
- Times of day and time zones.
- Reminders, notifications, and sorting or filtering the board by due date.
- Requiring a due date on every task.
- Changes to the status filter and the status counts.

## Further Notes

- Answers from the requester: a due date is optional (Q1); it is a calendar date (Q2); a task is overdue when it is not done and the date has passed (Q3); the orange shows on the board and on the task page (Q4); the due date can be changed and cleared through the API (Q5); any valid date is accepted, past dates included (Q6); the test seams are confirmed. Nothing else was added.
- Assumed, not confirmed: "today" is the server's date when the board or the task page is shown.
- Assumed, not confirmed: a blocked task counts as not done, so it is shown in orange when its date has passed.
- Possible duplicate: none. The open issues (#20 to #23) cover the title checks, the title edit, paging and the status counts. No duplicate found.
- spec-task: 01a25b7b-5c95-7000-8c77-b0cc360ba518
