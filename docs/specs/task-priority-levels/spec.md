# Task priority with a filter on the board and in the API

## Problem Statement

Our team cannot say how important a task is. Every task looks the same on the board, so people cannot see or find the urgent work, and other tools cannot read or set importance through the API.

## Solution

Each task has a priority: Low, Medium, High or Super high. A new task is Medium unless someone picks another level. People pick the priority in the Add a task form and change it on the task's page. The board and the task page show each task's priority as a label. The board gets priority filter links that work together with the status filter, for example High tasks that are In progress. The REST API sets, changes, returns and filters by priority too. The list keeps its order, oldest first, and a priority never changes a task's colour.

```mermaid
flowchart TD
    A[Person opens the board] --> B[Add a task form with a Priority choice, Medium preselected]
    B --> C[Task created with the chosen priority]
    C --> D[Board shows the task with its priority label]
    D --> E{Person picks filters}
    E -->|status and/or priority links| F[List shows only matching tasks, oldest first]
    D --> G[Person opens the task page]
    G --> H[Page shows the priority and a form to change it]
    H --> I[Person picks a new priority and saves]
    I --> G
    J[Tool calls the API] --> K{priority valid?}
    K -->|low, medium, high, super_high| L[Stored, returned in every task answer]
    K -->|other value| M[400 invalid_request, nothing changes]
```

## User Stories

1. As a team member, I want to pick a priority in the Add a task form, so that a task's importance is recorded from the start.
2. As a team member, I want the form to preselect Medium, so that a quick add still gets a sensible priority.
3. As a team member, I want to see each task's priority label on the board, so that I can spot important work at a glance.
4. As a team member, I want to see the priority on the task page, so that I know its importance when I look at one task.
5. As a team member, I want to change the priority on the task page, so that I can follow when plans shift.
6. As a team member, I want to be sent back to the task page after a change, with the new priority shown, so that I see that it worked.
7. As a team member, I want priority filter links on the board (All, Low, Medium, High, Super high), so that I can see only the tasks of one level.
8. As a team member, I want the priority filter and the status filter to work together, so that I can see, for example, High tasks that are In progress.
9. As a team member, I want the current filters to stay chosen when I click a link of the other filter, so that I do not lose my selection.
10. As a team member, I want the heading count to be the total of the chosen filters, so that the number matches the list.
11. As a team member, I want an unknown priority in the board's address to be ignored, as an unknown status is, so that a bad link still shows a board.
12. As a team member, I want the board to keep listing tasks oldest first, so that nothing moves unexpectedly.
13. As a team member, I want priorities shown as labels only, with no new colours, so that red keeps meaning blocked.
14. As a team member, I want tasks that existed before this change to be Medium, so that they show up in the filter.
15. As an API user, I want to give a priority when I create a task, so that other tools can record importance.
16. As an API user, I want a task created without a priority to be medium, so that old clients keep working.
17. As an API user, I want the priority in every task answer, so that other tools can read it.
18. As an API user, I want to change the priority with PATCH, and a PATCH that leaves it out to keep it, so that partial changes stay partial.
19. As an API user, I want to filter the task list by priority, together with status, offset and limit, so that I can fetch only what I need.
20. As an API user, I want a priority that is not low, medium, high or super_high (in a body or in the filter) refused with 400 and the code invalid_request, and nothing changed, so that bad data never gets stored.
21. As a team member, I want every value escaped and no JavaScript on the pages, so that the board stays safe and simple.

## Implementation Decisions

- A task gets a priority field with four values, lowest to highest: low, medium, high, super_high. The page labels are Low, Medium, High, Super high.
- The create model accepts priority, default medium. The change model accepts an optional priority; left out keeps the value. Null is not a valid priority. The response model always includes it.
- The task list in the API takes an optional priority query parameter that combines with status, offset and limit; total counts the matching tasks.
- Invalid values answer 400 invalid_request, like other validation errors.
- Schema change: a new numbered migration adds a non-null text priority column with default medium, so existing tasks become medium. Applied migrations are not edited. Another open change (due dates) may also add a migration; the number must be the next free one when built.
- Only the repository queries the database; its list function gains a priority filter.
- Board (server-rendered, string.Template, every value escaped, no JavaScript, ADR 0005): the Add a task form gets a priority select with Medium preselected; each item shows a priority label; a second row of filter links for priority keeps the chosen status in the address and the status links keep the chosen priority; an unknown priority in the address is ignored.
- Task page: shows the priority and a small form posting the new priority, which redirects back to the task page; an unknown value answers 400 with a short message page, as an unknown status does.
- Order stays oldest first. Priority adds no colour; the blocked red is unchanged.

## Testing Decisions

- Good tests check outside behaviour only: API answers and rendered HTML, not internal functions or SQL.
- Seam 1, the REST API on /v1/tasks through the existing test client: create with and without a priority, read and list include it, PATCH changes it and leaving it out keeps it, list filtered by priority alone and with status, invalid values in a body or the filter answer 400 invalid_request and change nothing.
- Seam 2, the rendered board and task pages through the same test client: the add form stores the chosen priority and defaults to Medium; labels show on the board and the task page; changing the priority on the task page redirects and shows the new value; combined filter links show only matching tasks and keep each other's choice; the count matches; unknown priority is ignored on the board; values are escaped and there is no script.
- A migration test checks that the new migration applies and existing tasks become medium.
- Prior art: the API tests, the page tests (the status filter and blocked-task tests) and the migration test in the tests folder.

## Out of Scope

- Sorting the board or the API list by priority.
- Colours or highlights for any priority.
- Priority counts on the board.
- Custom or more priority levels, and a history of changes.

## Further Notes

- Answer: the field is called Priority (the request said "category").
- Answer: a new task defaults to Medium.
- Answer: set in the Add a task form and changeable on the task page.
- Answer: shown on the board and the task page.
- Answer: the priority filter combines with the status filter.
- Answer: the API sets, returns and filters by priority too.
- Answer (notes): add Super high as a level.
- Answer: levels Low, Medium, High, Super high (low, medium, high, super_high): yes.
- Answer: keep the board oldest first.
- Answer: no colour, label only.
- Answer: test at the seams of the REST API and the rendered board and task pages: yes.
- Answer: second notes left empty.
- No option was assumed; every question was answered.
- No duplicate found.
- spec-task: 01a25bc9-eb6c-7000-a0a9-597991127f35
