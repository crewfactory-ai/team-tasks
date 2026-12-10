# Board as status columns, with a limit of three tasks in Doing

## Problem Statement

Our team keeps starting too much at once. The board shows one long list of tasks, so it is hard to see at a glance what is in each status, and nothing stops people from moving a fourth, fifth or tenth task into Doing. Work piles up unfinished.

## Solution

The board shows one column for each status: To do, Doing, Done and Blocked. Each column lists its own tasks, oldest first, and Blocked tasks stay in red. At most three tasks can be in Doing at the same time. When someone tries to move one more task into Doing, the change is refused with a clear message, and the task keeps its status. The rule holds on the web pages and in the REST API, so other tools cannot get around it. Tasks that are Blocked do not use up a slot in Doing. The status filter links stay, and the board shows only the chosen column when a filter is picked.

```mermaid
flowchart TD
    A[Person opens the board] --> B[Sees four columns: To do, Doing, Done, Blocked]
    B --> C[Presses Start on a task in To do]
    C --> D{Are fewer than 3 tasks in Doing?}
    D -- Yes --> E[Task moves to the Doing column]
    D -- No --> F[Refusal message names the limit of three]
    F --> G[Task stays where it was]
    G --> H[Person finishes or blocks a Doing task]
    H --> C
    B --> I[Picks a filter link, for example Doing]
    I --> J[Board shows only that column]
```

## User Stories

1. As a team member, I want the board to show one column for each status, so that I can see at a glance what is to do, in progress, done and stuck.
2. As a team member, I want the Blocked tasks in their own column, so that stuck work stays visible.
3. As a team member, I want Blocked tasks to keep their red look, so that I notice them quickly.
4. As a team member, I want each column to list its tasks oldest first, so that the oldest work is easy to find.
5. As a team member, I want each column to show how many tasks it holds, so that I can see the load of Doing at a glance.
6. As a team member, I want an empty column to say that it has no tasks, so that the board does not look broken.
7. As a team member, I want to be unable to put more than three tasks in Doing, so that we finish work before we start more.
8. As a team member, I want a clear message when I try to start a fourth task, so that I know what to finish first.
9. As a team member, I want the refused task to keep its status, so that nothing changes by surprise.
10. As a team member, I want a Blocked task not to use up a slot in Doing, so that a stuck task does not stop others from starting.
11. As a team member, I want to unblock a task into To do and start it later, so that the limit is checked at the moment it enters Doing.
12. As a team member, I want to move a task out of Doing (done, back to To do, or blocked), so that a slot frees up at once.
13. As a team member, I want the filter links to stay, so that my saved addresses such as the Doing filter keep working.
14. As a team member, I want a chosen filter to show only that status's column, so that I can focus on it.
15. As an API client developer, I want the limit enforced in the API too, so that my tool cannot get around it.
16. As an API client developer, I want the refusal to be a 409 with the code doing_limit_reached, so that I can tell it apart from a bad request.
17. As an API client developer, I want the refusal to use the usual error body with a code and a message, so that I handle it like other errors.
18. As an API client developer, I want a task created with the status doing to count against the limit too, so that there is no second way in.
19. As an API client developer, I want a change to a task that is already in Doing (for example its notes) never to be refused, so that the limit only stops new entries.
20. As an API client developer, I want a refused change to leave the task untouched, so that I can retry safely.
21. As a team lead, I want tasks that are already over the limit when this ships to be left alone, so that nobody is surprised by the release.
22. As a team lead, I want only the move of one more task into Doing to be refused while Doing is over the limit, so that the team works down to three by itself.
23. As a maintainer, I want the API docs to list the new 409 answer, so that the contract is documented.

## Implementation Decisions

- The limit is three tasks with the status Doing. It is a fixed rule of the product, not a setting.
- Only tasks with the status Doing count. Blocked, To do and Done tasks never count.
- A change is refused only when it would move a task into Doing from another status (or create it in Doing) and Doing already holds three or more tasks. A change to a task that is already in Doing is never refused.
- The check lives in one place below both the API and the pages, so that they cannot disagree. It runs in the same database transaction as the change, so two people starting a task at the same moment cannot both pass the check.
- The API answers a refused move with status 409 and the error body code doing_limit_reached, with a message that names the limit of three. The error is listed in the API docs for create and update.
- The web pages answer a refused status change with a page that shows the same message and a link back to the board. The task keeps its status. This is an assumption on the page's exact shape (see Further Notes).
- The board shows four columns in the order To do, Doing, Done, Blocked. Each column has a heading with its task count. Pages stay server-rendered with escaped values and no JavaScript (ADR 0005).
- The filter links stay. With a filter chosen, only that status's column is shown. Without a filter, all four columns are shown. Unknown filter values behave as no filter, as today.
- Each column shows at most 100 tasks, as the board does today. Paging is a separate request.
- No schema change: the status column is text. The limit is not stored.
- The rule on statuses extends the task status decision record, so a short new decision record is added for the limit.

## Testing Decisions

- A good test checks external behaviour only: what the API answers and what the page shows, never how the check is built.
- Test at two seams, as the existing tests do: the REST API (create and update of tasks) and the web pages (the board and the status buttons).
- API cases: a fourth task refused on update with 409 and doing_limit_reached; a fourth task refused on create with status doing; the refused task unchanged; a task already in Doing can still be edited; moving a Doing task to done or blocked frees a slot; Blocked tasks do not count; over the limit at the start leaves existing tasks alone but refuses one more.
- Page cases: four columns in order with their counts and tasks; Blocked in red; an empty column message; the filter shows only its column; Start on a fourth task shows the refusal message and the task keeps its status.
- Prior art: the existing tests of the tasks API and of the web pages.

## Out of Scope

- A limit that a team can change, or a different limit for each column.
- Dragging and dropping tasks between columns, or any JavaScript.
- Paging inside a column.
- Counting Blocked tasks toward the limit.
- Forcing tasks that are already over the limit back down.
- Changes to the other open requests on the board (counts on filters, editing a task, paging).

## Further Notes

Answers of the requester:
- Where the limit is enforced: everywhere, the web pages and the API.
- A fourth task in Doing: refused with a message, the task keeps its status.
- Blocked column: yes, four columns.
- Blocked tasks count toward the limit: no, only Doing counts.
- API refusal: 409 with its own code, doing_limit_reached.
- Filter links: keep them; the board shows only the chosen column.
- Already over the limit when this ships: leave them as they are; only one more move into Doing is refused.
- Test seams: the REST API and the web pages. Confirmed.
- Notes: nothing else.

Assumed, not confirmed:
- The limit of three is fixed, not a setting.
- A task created in Doing through the API counts against the limit.
- A change to a task that is already in Doing is never refused.
- The refusal on a web page is a page with the message and a link back to the board.
- Each column shows at most 100 tasks.

No duplicate found. The open requests on counts per filter, editing a task, paging the board and trimming titles are different things.

spec-task: 01a25d68-e496-7000-8f21-b0dcbae25029
