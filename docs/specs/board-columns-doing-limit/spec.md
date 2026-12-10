## Problem Statement

Our team keeps starting too much at once. The board shows one flat list of tasks with a coloured status label, so it is hard to see at a glance what is waiting, what is in progress, what is done and what is stuck. Nothing stops people from moving a fourth, fifth or tenth task into In progress, so work piles up unfinished. Other tools that use the API can do the same.

## Solution

The board shows one column for each status: To do, In progress, Done and Blocked. Each task is a card in the column of its status, with a button to move it on (for example Start or Mark done).

No more than three tasks can be In progress (status `doing`) at the same time. The rule holds everywhere: on the web pages and in the API. When someone tries to put a fourth task into In progress, the move is refused with a clear message, and the task keeps its status. The API answers `409` with the code `doing_limit_reached`.

```mermaid
flowchart TD
    A[Person opens the board] --> B[Sees four columns: To do, In progress, Done, Blocked]
    B --> C[Presses a button on a card, for example Start]
    C --> D{Is the task moving into In progress?}
    D -- No --> G[Task moves to its new column]
    D -- Yes --> E{Are 3 tasks already In progress?}
    E -- No --> G
    E -- Yes --> F[Move refused with a clear message, task keeps its status]
    F --> H[Person finishes or blocks a task in progress, then tries again]
    G --> B
    H --> B
```

## User Stories

1. As a team member, I want the board to show one column for each status, so that I see the state of all our work at a glance
2. As a team member, I want a To do column, so that I see what is waiting to be started
3. As a team member, I want an In progress column, so that I see what we are working on now
4. As a team member, I want a Done column, so that I see what is finished
5. As a team member, I want a Blocked column, so that stuck tasks stay visible and no task disappears from the board
6. As a team member, I want each column to show how many tasks it holds, so that I see how full In progress is
7. As a team member, I want blocked tasks to stay shown in red, so that they still stand out
8. As a team member, I want a button on each card that moves the task on (Start, Mark done, Reopen, Unblock), so that I can move work without opening the task page
9. As a team member, I want the board to refuse a fourth task in In progress, so that we finish work before we start more
10. As a team member, I want a clear message when a move is refused, saying that In progress is full at three tasks, so that I know what to do next
11. As a team member, I want a refused task to keep its status, so that nothing changes by accident
12. As a team member, I want to start a task again as soon as one of the three leaves In progress, so that the limit never blocks me for longer than needed
13. As a team member, I want the same rule on the task page buttons, so that there is no way around the limit on the web
14. As a team member, I want a task that is already In progress to stay there when I edit it, so that the limit never moves a task by itself
15. As a team member, I want a new task from the board form to start in To do, so that adding a task never breaks the limit
16. As a developer of another tool, I want `PATCH /v1/tasks/{task_id}` to refuse status `doing` when three tasks are In progress, so that the API cannot go around the limit
17. As a developer of another tool, I want `POST /v1/tasks` with status `doing` to be refused when three tasks are In progress, so that creating a task cannot go around the limit
18. As a developer of another tool, I want a `409` with the code `doing_limit_reached` and a message, so that I can tell this refusal apart from a bad request
19. As a developer of another tool, I want the refusal to follow the existing error body with `code` and `message`, so that my error handling needs no special case
20. As a developer of another tool, I want other status changes (for example to done or blocked) never to be refused by the limit, so that people can always finish or block work
21. As a team member, I want the status filter links to keep working, so that I can look at one column alone
22. As a team lead, I want the limit counted over all tasks of the team, whatever filter is chosen, so that the filter cannot hide the rule
23. As a team lead, I want two people who start a task at the same moment never to end up with four in progress, so that the limit holds
24. As a team member, I want the page to need no JavaScript, so that it works like the rest of the board

## Implementation Decisions

- The limit is three tasks with status `doing`, a fixed rule of the product, not a setting.
- One rule, kept in one place below the API and the web pages: a change that would make a fourth task `doing` is refused. Both the API and the pages call it, so they cannot differ.
- The rule applies when a task is created with status `doing`, and when a task that is not `doing` is changed to `doing`. Saving a task that is already `doing` is never refused. Moves to any other status are never refused.
- The count of tasks in `doing` and the status change happen together in one database transaction, so that two requests at the same moment cannot both pass.
- API: a refused request answers `409` with the body `{"code": "doing_limit_reached", "message": ...}`, and the task is not changed or created. The new response is documented in the OpenAPI schema of the two routes.
- Web: a refused move shows a page with a clear message ("In progress is full: at most 3 tasks. Finish or block one first.") and a link back to the board. The page answers `409`. The task keeps its status.
- The board page renders four columns in the order To do, In progress, Done, Blocked, each with its title and count. Each card links to the task page, keeps the red style for blocked tasks, and has one button that posts the next status to the existing status route. The next status of each task stays as today.
- The board is still rendered on the server with escaped values and no JavaScript. The columns need no schema change and no migration.
- The decision records on task status and on server-rendered pages say that any status may change to any other. This spec changes that rule for `doing`; the architect records the change in the decision records.

## Testing Decisions

- A good test checks only what a person or another tool sees: the HTTP answer, the body and the page, never how the code is organised.
- Test at two seams, as the requester agreed: the HTTP API under `/v1/tasks`, and the board page at `/`, both through the existing TestClient-style tests.
- API cases: the fourth task refused on create and on patch with `409` and `doing_limit_reached`; the task unchanged after a refusal; the third task accepted; a task already in progress patched (title, notes, status `doing`) without refusal; moves to done, blocked and todo accepted when three are in progress; the slot free again after one task leaves In progress.
- Page cases: four columns in order with counts; each task in the column of its status; blocked cards in red; the button moves a task; the fourth move is refused with the message and the task stays; the filter shows one column.
- Prior art: the existing API tests and the page tests, which already cover status changes, the filter and the blocked style.

## Out of Scope

- Drag and drop between columns, and any JavaScript.
- A limit that can be changed, or a limit for any status other than In progress.
- Limits for each person or for each project.
- Showing more than the first 100 tasks on the board (that is a separate open issue about the board's size).
- Editing a task's title or notes, counts on the filter links, and trimming of titles.
- A history of status changes.

## Further Notes

Answers of the requester:
- Where the limit applies: Everywhere, web pages and API.
- When a fourth task is moved to In progress: refuse the move, show a clear message; the task keeps its status.
- Blocked gets its own column: yes, four columns.
- How tasks move: buttons on each card.
- API refusal: 409 with the code doing_limit_reached and a clear message.
- Test seams: yes, the HTTP API and the board page.
- Anything else: nothing else.

Assumed, not confirmed: the limit of three is fixed and not a setting.
Assumed, not confirmed: the status filter links stay, and a chosen filter shows only that column.
Assumed, not confirmed: the limit counts all tasks in the team, whatever the filter.

No duplicate found. Related but different: the open issue about the board showing only the first 100 tasks.

spec-task: 01a25ef6-a5c2-7000-9cd0-3a609971613a
