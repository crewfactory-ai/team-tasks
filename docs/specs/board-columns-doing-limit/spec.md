## Problem Statement

Our team keeps starting too much at once. The board shows tasks as one long list with a status filter, so it is hard to see how much work is in progress, and nothing stops people from having many tasks in Doing at the same time. People start new work before they finish the work they already have.

## Solution

The board shows one column for each status: To do, Doing, Done and Blocked. Each column lists the tasks with that status, oldest first, and shows how many tasks it holds. The status filter links are removed, because the columns replace them.

The team works with a limit of three tasks in Doing. When someone tries to move a fourth task into Doing, the move is refused with a clear message that says to finish or move one of the three first, and the task stays where it was. The limit holds on the web pages and in the API, so other tools cannot go over it. If the board already holds more than three tasks in Doing, people can still move those out of Doing; only moves into Doing are refused.

```mermaid
flowchart TD
    A[Person opens the board] --> B[Sees four columns: To do, Doing, Done, Blocked]
    B --> C[Opens a task and chooses Start]
    C --> D{Does Doing hold fewer than three tasks?}
    D -- Yes --> E[Task moves to Doing and shows in the Doing column]
    D -- No --> F[Move is refused with a clear message]
    F --> G[Task stays where it was]
    G --> H[Person finishes or moves a task out of Doing]
    H --> C
```

## User Stories

1. As a team member, I want the board to show one column for each status, so that I can see at a glance what is waiting, in progress, done and stuck
2. As a team member, I want a Blocked column, so that stuck tasks stay visible and are not hidden
3. As a team member, I want each column to show how many tasks it holds, so that I can see how much work is in progress
4. As a team member, I want the tasks in each column listed oldest first, so that the order is the same as today
5. As a team member, I want an empty column to say that it has no tasks, so that I know the column is not broken
6. As a team member, I want each task in a column to link to its page, so that I can open it as I do today
7. As a team member, I want the board to hold at most three tasks in Doing, so that we finish work before we start new work
8. As a team member, I want a refused move into Doing to explain why, so that I know to finish a task first
9. As a team member, I want a refused task to stay in its old status, so that nothing changes by surprise
10. As a team member, I want to move a task out of Doing at any time, so that the limit never blocks finishing work
11. As a team member, I want to move a Doing task to Done or Blocked when Doing is full, so that I can free a place
12. As a team member, I want the board to keep working when it already holds more than three tasks in Doing, so that old data does not get the board stuck
13. As a team member, I want a new task to start in To do, so that adding a task never meets the limit
14. As a team member, I want the limit to apply to the task page buttons, so that the limit is not bypassed from the page
15. As a team member, I want the filter links gone, so that the board does not repeat what the columns show
16. As an API client developer, I want a refused move into Doing to answer 409 with the code doing_limit_reached, so that my tool can tell it apart from a bad request
17. As an API client developer, I want the error body to have a code and a message like every other error, so that my error handling stays the same
18. As an API client developer, I want a creation of a task with status doing to follow the same limit, so that no route goes over it
19. As an API client developer, I want a change that keeps a task in Doing to be accepted, so that editing a Doing task still works when Doing is full
20. As an API client developer, I want the list endpoint and its status parameter to stay as they are, so that my tools keep working
21. As a team lead, I want the limit to hold for everyone at once, so that the team follows one rule

## Implementation Decisions

- The limit is three tasks with the status Doing. It is a fixed value of the application, not a setting.
- A move into Doing is a change of a task's status to Doing from another status, on the task page or in the API, or the creation of a task whose status is Doing. It is refused when three or more tasks are already in Doing.
- A change that leaves a task in Doing, or moves it out of Doing, is never refused by the limit.
- The rule lives in one place below both the API and the web pages, so that they cannot differ. The check and the change happen together, so that two simultaneous moves cannot both pass.
- API: a refused move answers 409 with the code doing_limit_reached and a message that names the limit. No other API route changes.
- Web: the board is rendered as four columns in the order To do, Doing, Done, Blocked, each with its count in the heading. Blocked tasks stay shown in red. The status filter links are removed; a status given in the address is ignored.
- Web: a refused move on the task page shows a page with the message and a link back to the task, and changes nothing. The page answers with the status 409.
- The board still shows the first 100 tasks of each column at most, and the count of each column is its real total.
- No schema change and no migration: the status column is text and the new rule only reads it.
- The decision record of the task status needs a short update that names the limit and the Blocked status. A new decision record is not needed for the columns.

## Testing Decisions

- A good test checks external behaviour only: the answer of a request and the state seen by the next request, not the internals.
- Test at two seams, both through the application's existing test client: the HTTP API under the tasks path, and the web pages (the board and the task page).
- API cases: a fourth move into Doing answers 409 with the code doing_limit_reached and the task keeps its status; the third move is accepted; creation with status Doing follows the limit; a change that keeps a task in Doing is accepted when Doing is full; moving out of Doing is accepted when Doing holds more than three; a task moved out frees a place.
- Web cases: the board shows four columns with the right tasks and counts; an empty column shows a message; the filter links are gone; Blocked tasks are red; a refused Start shows the message and the task keeps its status; moving a task out of Doing works when Doing is over the limit.
- Prior art: the existing tests of the tasks API and of the web pages, which use the test client and a temporary database.

## Out of Scope

- A limit that the team can change, or a limit for each person or each column other than Doing.
- Dragging a task between columns, or any JavaScript.
- Paging of the columns beyond the first 100 tasks of each.
- Counts on filter links, and the endpoint of counts per status.
- A history of status changes and notifications about the limit.
- Editing a task's title and notes.

## Further Notes

Answers of the requester:
- Where the limit applies: everywhere, the web pages and the API.
- Columns: four, including Blocked.
- A fourth task in Doing: refused with a clear message, and the task stays where it was.
- Tasks already over the limit: only moves into Doing are refused.
- API answer: 409 with the code doing_limit_reached.
- Filter links: removed, the columns replace them.
- Test seams: the HTTP API and the web pages, through the existing test client. Confirmed.
- Notes: nothing else.

Assumed, not confirmed: the limit is a fixed three, not a setting.
Assumed, not confirmed: creating a task with status Doing through the API follows the same limit.
Assumed, not confirmed: a refused move on a web page answers with the status 409 and a page with a message.
Assumed, not confirmed: each column shows at most its first 100 tasks, with its real total as the count.

No duplicate found. Related open issues: #46 (the board shows only the first 100 tasks) and #48 (counts on the filter links) touch the same board page; this spec removes the filter links, so #48 would need a new look.

spec-task: 01a25c57-0f38-7000-8b13-a84f85c27276
