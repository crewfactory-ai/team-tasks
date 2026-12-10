## Problem Statement

Our team keeps starting too much at once. The board shows one long list of tasks with filter links, so it is hard to see at a glance how much work is in progress, and nothing stops people from moving a fourth, fifth or tenth task into Doing. Work stays half done, and the board does not help the team finish what it started.

## Solution

The board page shows one column for each status: To do, In progress, Done and Blocked. Each column lists its tasks, oldest first, and blocked tasks stay shown in red. The columns replace the single list and its filter links, so there is one way to look at the board.

The team may have at most three tasks in Doing at the same time. When someone tries to move a fourth task into Doing, the change is refused with a clear message that says why, and the task keeps its old status. The rule holds on the web pages and in the REST API, so other tools cannot go over it. The limit is fixed at three.

If Doing already holds more than three tasks when this goes live, those tasks are left alone. Only new moves into Doing are refused, and they stay refused until Doing is down to two or fewer.

```mermaid
flowchart TD
    A["Open the board"] --> B["See one column for each status"]
    B --> C["Open a task page"]
    C --> D["Press a status button, for example Start"]
    D --> E{"Does the task enter Doing while Doing holds 3 or more?"}
    E -- "No" --> F["The status changes, back to the task page"]
    E -- "Yes" --> G["A message says Doing is full, the task keeps its status"]
    F --> B
    G --> C
```

## User Stories

1. As a team member, I want the board to show one column for each status, so that I can see at a glance where our work stands
2. As a team member, I want the columns to be To do, In progress, Done and Blocked, so that every status of a task has a place on the board
3. As a team member, I want each column to list its tasks oldest first, so that the order is the same as the list I know today
4. As a team member, I want each task in a column to link to its page, so that I can open it as I do today
5. As a team member, I want blocked tasks to stay shown in red, so that I still notice stuck work
6. As a team member, I want each column heading to show how many tasks it holds, so that I can read the load of Doing without counting
7. As a team member, I want an empty column to say that it has no tasks, so that I know the board is not broken
8. As a team member, I want the board to still have the form to add a task, so that I can add work from the same page
9. As a team member, I want the old filter links gone, so that there is one way to look at the board
10. As a team lead, I want no more than three tasks in Doing at once, so that the team finishes work before it starts more
11. As a team member, I want a refusal with a plain message when I try to start a fourth task, so that I understand why nothing changed
12. As a team member, I want a refused task to keep its old status, so that I lose nothing by trying
13. As a team member, I want to be taken back to a clear page after a refusal, so that I can choose another task or finish one first
14. As a team member, I want to move a task out of Doing to Done, Blocked or To do at any time, so that I can free a place
15. As a team member, I want to move a task into Doing again as soon as Doing holds fewer than three, so that the limit never blocks me needlessly
16. As a team member, I want to edit the title or notes of a task that is already in Doing, so that the limit does not stop small corrections
17. As a team member, I want a change that leaves the status of a Doing task as it is not to count as a new move, so that the limit only stops real additions
18. As a team member, I want to add a new task that starts as To do without any limit, so that capturing work is never blocked
19. As an API client developer, I want a request that sets a task to Doing to be refused when Doing is full, so that my tool cannot go over the limit
20. As an API client developer, I want a refusal with a stable error code and a message, so that my tool can tell the user why
21. As an API client developer, I want a task created directly with the status Doing to follow the same rule, so that there is no way around the limit
22. As an API client developer, I want a refused request to change nothing, so that I do not have to undo a half change
23. As an API client developer, I want the existing task endpoints, fields and error codes to stay as they are, so that my tool does not break
24. As a team lead, I want tasks that are already over the limit when this goes live to be left alone, so that nobody is surprised and no work is lost
25. As a team lead, I want new moves into Doing refused while Doing is over the limit, so that the situation only gets better
26. As a maintainer, I want the limit of three fixed in one place of the code, so that it is easy to find and keep consistent

## Implementation Decisions

- The rule belongs to the domain, not to one entry point: the web pages and the REST API both apply it through the same shared check, so that the two cannot drift apart. Only the repository queries the database, as the conventions say.
- The rule: a change is refused when it would put a task into Doing that is not in Doing yet, and Doing already holds three or more tasks. This covers creating a task with the status Doing, a status change through the API and a status change through a web page.
- A change that leaves a task in Doing is not a move into Doing and is always allowed. A task in Doing can still be edited in its other fields.
- The count of tasks in Doing and the change of the status are done together in one transaction, so that two requests at once cannot both pass the check.
- The limit is a fixed value of three. It is not a setting.
- Tasks already over the limit are grandfathered: nothing migrates and nothing is changed. No schema change and no migration are needed.
- The API refusal is an error body with a `code` and a `message`, like every other error. The code is a new one that names the full Doing column. The message says that Doing holds three tasks and that one must move out first.
- The web refusal is a page with the same plain message, a link back, and a client error status. The task keeps its status.
- The board page shows four columns in the order To do, In progress, Done, Blocked. Each column heading shows the column's count of tasks. The status filter links and their query parameter are removed from the board.
- The list endpoint of the API keeps its `status` filter and its paging. Only the board page changes.
- The pages stay server rendered, escaped and without JavaScript, as the decision record on pages says.
- The decision record that says any status may change to any other needs a follow-up record, because this rule is an exception. The architect writes it.

## Testing Decisions

- A good test checks external behaviour only: what a request returns and what the stored task looks like afterwards, never how the code is arranged inside.
- Test at these seams, confirmed by the requester: the REST API under the tasks path, and the web pages (the board and the task page), both through the app's HTTP interface with the test client. No new seam.
- Cases for the API: the third task may enter Doing; the fourth is refused with the new code and the task keeps its status; a task created with the status Doing is refused when Doing is full; moving a task out of Doing and then another in works; a PATCH of the title of a task that is in Doing works when Doing is full; Doing with more than three tasks at the start still lets every other change through and refuses new moves into Doing.
- Cases for the pages: the board shows four columns with the right tasks and counts; blocked tasks stay red; an empty column says so; the start button on a fourth task shows the refusal message and leaves the status; the filter links are gone.
- Prior art: the existing tests of the tasks API and of the web pages, which use the test client and a temporary database.

## Out of Scope

- A limit that the team can change in a setting, or a different limit for each person or column.
- Limits on any status other than Doing.
- Dragging and dropping tasks between columns, or any JavaScript.
- Paging inside a column.
- Changes to the API list endpoint, the task fields or the existing error codes.
- Any change to tasks that are already in Doing when this goes live.
- A history of status changes.

## Further Notes

Answers of the requester:
- Where the limit applies: web pages and API.
- Columns and the list: the columns replace the list and its filter links.
- A fourth task in Doing: refuse it and say why, the task keeps its old status.
- Tasks already over the limit: leave them, only refuse new moves into Doing.
- The limit value: fixed at three.
- Test seams: the REST API and the web pages through the HTTP interface, confirmed.
- Notes: nothing else (both forms).

Assumed, not confirmed:
- The API refusal uses a conflict status (409) with a code such as doing_limit_reached, and the web refusal uses a client error status with a message page.
- A task created with the status Doing counts as a move into Doing.
- Each column keeps today's cap of the first 100 tasks, oldest first; the open issue about the board showing only the first 100 tasks stays separate.
- The add-task form stays on the board page.

No duplicate found. Related but different: #73 (paging of the board) and #75 (counts for each status on the board) touch the same page, so the architect should watch for overlap with the column headings and the paging.

spec-task: 01a25d92-c469-7000-a4e3-c679cd048486
