# [Feature] Board with one column per status and a limit of three tasks in Doing

## Problem Statement

Our team keeps starting too much at once. The board shows tasks as one flat list with a status filter, so it is hard to see how much work is in progress, and nothing stops people from moving a fourth, fifth or tenth task into Doing. Work is started faster than it is finished.

## Solution

The board shows the tasks as columns, one for each status: To do, In progress (the status `doing`), Done and Blocked. Each task sits in the column of its status and keeps its buttons to move it on, mark it blocked, and open its page.

At most three tasks may be in Doing at the same time. When someone tries to put a fourth task in Doing, the move is refused, the task stays where it is, and a clear message says that the limit of three is reached and that a task must leave Doing first. The rule holds for the web board and for the API, so no tool can go around it. Tasks that are already in Doing when this ships are left alone; the rule only blocks new moves into Doing until fewer than three remain there.

```mermaid
flowchart TD
    A[Open the board] --> B[See four columns: To do, In progress, Done, Blocked]
    B --> C[Press Start on a task in To do]
    C --> D{Fewer than 3 tasks in In progress?}
    D -- Yes --> E[The task moves to In progress]
    D -- No --> F[The task stays where it is and a message explains the limit]
    F --> G[Finish or unblock work so a task leaves In progress]
    G --> C
```

## User Stories

1. As a team member, I want to see the board as one column for each status, so that I can see at a glance what is waiting, in progress, done and stuck.
2. As a team member, I want the columns in the order To do, In progress, Done, Blocked, so that work reads from left to right.
3. As a team member, I want each column to show how many tasks it holds, so that I can see the load without counting.
4. As a team member, I want a column with no task to still be shown with a short empty message, so that the board layout does not jump around.
5. As a team member, I want blocked tasks to stay visible in their own column and in red, so that stuck work is not forgotten.
6. As a team member, I want to keep the buttons I have today on each task (Start, Mark done, Reopen, Unblock, Mark blocked), so that moving a task still works in any browser with no drag and drop.
7. As a team member, I want each task title to link to its page, so that I can read its notes from the board.
8. As a team lead, I want the board to refuse a fourth task in In progress, so that the team finishes work before it starts more.
9. As a team member, I want a refused move to leave the task exactly where it was, so that nothing changes by accident.
10. As a team member, I want a clear message when a move is refused that names the limit of three, so that I know why and what to do next.
11. As a team member, I want to be able to start a task again as soon as one task leaves In progress, so that the limit never blocks me for good.
12. As a team member, I want to move a task out of In progress to To do, Done or Blocked at any time, so that the limit never stops me from finishing work.
13. As a team member, I want to reopen a Done task or unblock a Blocked task into In progress only while there is room, so that the limit cannot be bypassed that way.
14. As a team member, I want to add a new task straight into In progress only while there is room, so that creating a task cannot bypass the limit.
15. As an API client developer, I want a request that would exceed the limit to be refused with a clear error code and message, so that my tool can show the reason.
16. As an API client developer, I want a refused request to change nothing, so that I can retry safely.
17. As an API client developer, I want the same error body shape as the other errors (a code and a message), so that I handle it like the rest.
18. As an API client developer, I want listing tasks by status to keep working as today, so that my tool needs no change to build the columns.
19. As a team member with existing work, I want tasks that are already in In progress when this ships to stay there, so that my current work is not broken.
20. As a team member with existing work, I want the limit to apply only to new moves into In progress, so that I can still finish the extra tasks one by one.
21. As a team member, I want to change a task's title or notes while it is in In progress, even when more than three tasks are there from before, so that the limit does not block harmless edits.
22. As a team member, I want moving a task that is already in In progress to In progress again to do nothing and not be refused, so that repeated requests are harmless.
23. As a team lead, I want the limit to be exactly three for everyone, so that the rule is simple and the same for all.
24. As a maintainer, I want the rule to live in one place that both the web pages and the API use, so that they cannot disagree.
25. As a maintainer, I want tests that prove each case through the app's public behaviour, so that later changes cannot break the rule unnoticed.

## Implementation Decisions

- The board page is rebuilt to render four columns, one for each task status, in a fixed order. The status filter links become unnecessary for the columns; the board shows all tasks, grouped by status. Pages stay rendered on the server, every value escaped, with no JavaScript, as ADR 0005 requires.
- Moving a task stays a button that posts a form, as today. There is no drag and drop, so no new decision about JavaScript is needed.
- A single rule, "at most three tasks in Doing", is applied wherever a task can enter Doing: creating a task with status Doing, updating a task's status to Doing through the API, and the board's status buttons. The rule belongs in the data layer that already holds all database access, so the web pages and the API share it.
- The rule counts the tasks in Doing and refuses the change when the count is already three or more and the task is not already in Doing. Moves out of Doing, and any change that does not set the status to Doing, are never refused.
- API contract: a refused request answers with HTTP status 409 and the error body used everywhere else, with the code `doing_limit_reached` and a message that names the limit of three. Nothing is stored or changed on a refusal.
- Web contract: a refused move on the board shows a page or notice with the same message, with a link back to the board. The task stays in its column.
- No schema change and no migration: the status column is text and the count is a query on it. The count and the check should be made so that two requests at the same time cannot both pass at two tasks.
- The limit of three is a fixed rule in the code, not a setting.
- The API list endpoint and the task models do not change.
- The decision record about task status is updated, or a new short decision record is added, to state the limit, since others must follow it.

## Testing Decisions

- A good test checks external behaviour only: the status codes, the error body, the page content and the stored result, not how the code is built.
- Test at these seams, confirmed with the requester: the API (create and update a task, list tasks) and the web board pages (the columns, the refusal message), both through the app's test client.
- Cases to cover: four columns in order with the right tasks and counts; empty columns; a blocked task in the Blocked column; moving into Doing at zero, one and two tasks succeeds; a fourth task is refused on the API (409, `doing_limit_reached`) and on the board, and stays where it was; creating a task directly in Doing at the limit is refused; moving a task out of Doing makes room again; reopening or unblocking into Doing at the limit is refused; a task already in Doing set to Doing again is not refused; with more than three tasks in Doing from before, edits of title or notes still work and new moves into Doing are refused until fewer than three remain.
- Prior art: the existing tests of the API, of the pages and of the migrations, which use the app's test client and a temporary database.

## Out of Scope

- Drag and drop and any JavaScript on the board.
- A limit on any status other than Doing, and a limit that can be set per team or changed in a setting.
- Moving the extra tasks out of Doing automatically when this ships.
- A history of status changes, assignees, and other new task fields.
- Paging of the board and counts of each status in an endpoint (separate open issues exist for them).
- Editing a task's title and notes on its page.

## Further Notes

Answers of the requester, given in Slack:
- Columns: four columns, To do, In progress, Done, Blocked.
- Where the limit applies: everywhere, the web board and the API.
- When a fourth task is started: refuse the move, keep the task where it is, and say why.
- Moving between columns: buttons on each task, no drag and drop.
- Tasks already in Doing: leave them as they are; only block new moves into Doing until there are fewer than three.
- Test seams: the API and the web board pages, through the app's test client (confirmed).
- Extra notes: nothing else.

Assumed, not confirmed: the API refuses with HTTP 409 and the code `doing_limit_reached`.
Assumed, not confirmed: creating a task directly in Doing, and reopening or unblocking into Doing, follow the same limit.
Assumed, not confirmed: setting a task that is already in Doing to Doing again is allowed, and edits that do not change the status are never refused.
Assumed, not confirmed: the limit of three is fixed in the code and not configurable.

No duplicate found. Open issues ask for counts on the filters, paging of the board, editing a task and trimming titles; none asks for columns or a limit in Doing.

spec-task: 01a25db7-eb6d-7000-aafa-0d5931b68b21
