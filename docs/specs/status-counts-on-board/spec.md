## Problem Statement

Our team uses the task board to see where work stands, but the board only lists tasks. To know how many tasks are to do, in progress, done or blocked, a person has to filter the board one status at a time and count by eye. Other tools that use the REST API have the same problem: they must fetch every page of tasks and count them on their own.

## Solution

The board shows a strip of status counts at the top: one number for each of the four statuses (To do, In progress, Done, Blocked). The strip always shows all four statuses, even when a count is 0. The counts always cover the whole board, so they do not change when someone filters the list by status.

The REST API gets a new endpoint, GET /v1/tasks/counts, that answers the same four counts. The existing task list answer stays unchanged, so existing tools do not break.

```mermaid
flowchart TD
    A[Team member opens the board] --> B[Board shows the status counts strip]
    B --> C{Filter by a status?}
    C -- No --> D[Full task list is shown]
    C -- Yes --> E[List shows only that status]
    D --> F[Counts still cover all tasks]
    E --> F
    G[Other tool calls GET /v1/tasks/counts] --> H[Receives the same four counts]
```

## User Stories

1. As a team member, I want to see how many tasks are in each status at the top of the board, so that I can judge where the work stands at a glance.
2. As a team member, I want the counts for To do, In progress, Done and Blocked to be shown side by side, so that I can compare them quickly.
3. As a team member, I want a status with no tasks to show 0, so that the strip keeps the same shape and is easy to scan.
4. As a team member, I want the counts to cover the whole board even when I filter the list, so that the numbers do not jump around while I browse.
5. As a team member, I want the counts to update when I add a task, so that the strip is never out of date.
6. As a team member, I want the counts to update when I move a task to another status, so that I can see progress as it happens.
7. As a team member, I want the counts to update when I mark a task blocked or unblock it, so that I notice stuck work.
8. As a team member, I want the counts to update when I delete a task, so that removed tasks are not counted.
9. As a team member, I want to see all zeros on an empty board, so that I know that nothing is hidden.
10. As a team member, I want the Blocked count to be easy to find, so that I can raise stuck work in a stand-up.
11. As a team member, I want the strip to stay plain and fast, with no JavaScript, so that the board stays as simple as it is today.
12. As an integrator, I want to call GET /v1/tasks/counts, so that I get the number of tasks for each status in one request.
13. As an integrator, I want the answer to always hold all four statuses, so that my code needs no special case for a missing key.
14. As an integrator, I want the counts endpoint to be separate from the task list, so that my existing calls to the task list keep working.
15. As an integrator, I want the counts to be the same as the ones on the board, so that my dashboards match what the team sees.
16. As an integrator, I want the counts to be exact for the whole set of tasks, so that I do not need to page through the list.
17. As a maintainer, I want the counts to be computed by the database query layer, so that the existing rule that only the repository queries the database still holds.
18. As a maintainer, I want the new endpoint to follow the error conventions of the API, so that every error body still has a code and a message.
19. As a maintainer, I want the new endpoint to show up in the API documentation, so that other tools can discover it.
20. As a maintainer, I want the board values to be escaped as before, so that the page stays safe.

## Implementation Decisions

- A new read-only operation in the repository module counts tasks grouped by status. It returns one number for each of the four statuses, with 0 for a status that has no task. It always counts all tasks and takes no filter.
- The REST API gets one new route, GET /v1/tasks/counts, in the tasks router. It must be declared so that it is not mistaken for a task id.
- Answer shape (assumed): a JSON object with one integer member for each status (todo, doing, done, blocked). The answer has a response model in the schemas so that it appears in the API documentation.
- The board page reads the same counts from the repository and shows them in a strip above the task list. The labels are the existing status labels: To do, In progress, Done, Blocked.
- The strip always shows all four statuses, including those at 0.
- The strip ignores the status filter of the board: it always shows the counts of the whole board.
- The strip appears on the board page only, not on the task pages.
- The strip is rendered on the server with the existing template approach: every value escaped, no JavaScript.
- No schema change and no migration: the status column already holds the data.
- The existing task list answer and the existing endpoints do not change.
- The new status counts are a read of existing data, so the decision record on task status needs no change. The record lists three statuses while the code already has four, which is outside this change.

## Testing Decisions

- Test at these seams, confirmed by the requester: the REST API (the new counts endpoint) and the board web page, both through the app's HTTP test client, as the existing tests do. Test what people and tools see, not inner code.
- A good test checks external behaviour only: the status code, the answer body, and the text of the page.
- API tests: an empty database answers 0 for all four statuses; tasks in each status give the right counts; adding, moving, blocking and deleting a task change the counts; the existing task list answer is unchanged.
- Board tests: the strip shows all four labels with their counts; zero counts are shown; filtering the board by a status does not change the counts; the page has no script tag and escapes values.
- Prior art: the existing API tests for tasks and the existing web tests of the board and the blocked-task look.
- Tests and the linter must pass before a pull request is merged.

## Out of Scope

- Counts on the task pages.
- Counts that follow the board filter.
- Adding the counts to the existing task list answer.
- Clickable counts that filter the board.
- Charts, history, trends or any other statistics.
- Counts by assignee, date or any other field.
- New statuses and changes to the status rules.
- Updating the decision record on task status.

## Further Notes

Answers of the requester:
- How should the API give the counts? A new endpoint, GET /v1/tasks/counts.
- Should a status with no tasks show 0? Yes, always show all four statuses.
- Should the counts follow the filter? No, they always count all tasks.
- Where on the web? Only at the top of the board page.
- Test seams: Yes, the REST API and the board page through the HTTP client.
- Anything else? "Nothing else." (both forms)

Assumed, not confirmed:
- The answer of the counts endpoint is one integer member for each status.
- The counts endpoint needs no filter or query parameter.
- The strip uses the existing status labels.

Duplicate check incomplete: the issue list was too large to read

spec-task: 01a25c3b-761a-7000-8a5a-e3bf11bc942d
