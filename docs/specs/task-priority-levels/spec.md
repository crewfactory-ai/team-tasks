## Problem Statement

Our team cannot tell which tasks matter most. Every task on the board looks the same apart from its status, so people cannot mark a task as urgent or narrow the board to the tasks that need attention first. Other tools that use the REST API have the same gap.

## Solution

Every task gets a priority with four levels, from most to least urgent: Super High, High, Medium and Low. The person sets it when adding a task and can change it later on the task page. The board and the task page show it as a plain text label. The board has a priority filter that works together with the status filter. The REST API creates, changes, returns and filters by priority too.

A new task is High when nobody picks a level. Every task that exists today becomes High. The board stays ordered oldest first.

```mermaid
flowchart TD
    A[Person opens the board] --> B[Adds a task and picks a priority, High by default]
    B --> C[Board lists the tasks, each with its priority label]
    C --> D[Person picks a priority filter, for example Super High]
    D --> E{Is a status filter chosen too?}
    E -- Yes --> F[Board shows tasks with that priority and that status]
    E -- No --> G[Board shows all tasks with that priority]
    C --> H[Person opens a task page]
    H --> I[Changes the priority and saves]
    I --> C
```

## User Stories

1. As a team member, I want every task to have a priority of Super High, High, Medium or Low, so that I can tell which work matters most
2. As a team member, I want to pick a priority in the Add a task form, so that a task is ranked from the start
3. As a team member, I want a new task to be High when I pick nothing, so that adding a task stays as quick as today
4. As a team member, I want to see each task's priority on the board, so that I can compare tasks at a glance
5. As a team member, I want to see the priority on the task page, so that I know how important the task is
6. As a team member, I want to change a task's priority on its page, so that I can react when the work becomes more or less urgent
7. As a team member, I want a priority change to leave the title, notes, status and creation date untouched, so that nothing changes by accident
8. As a team member, I want to filter the board by priority, so that I can look at only the Super High tasks
9. As a team member, I want an All choice in the priority filter, so that I can go back to every task
10. As a team member, I want the priority filter to work together with the status filter, so that I can see only High tasks that are In progress
11. As a team member, I want the chosen filters to be marked as current, so that I know what the board shows
12. As a team member, I want the heading count to match the chosen filters, so that the number is honest
13. As a team member, I want the board to stay ordered oldest first, so that it behaves as I am used to
14. As a team member, I want an unknown priority in the address to be ignored, so that a wrong link still shows the board
15. As a team lead, I want all existing tasks to become High, so that the filter finds them and none is left without a level
16. As a developer of another tool, I want to send a priority when I create a task, so that I can create ranked tasks
17. As a developer of another tool, I want to leave the priority out when I create a task, so that existing integrations keep working and get High
18. As a developer of another tool, I want to change only the priority with a partial update, so that I do not resend the other fields
19. As a developer of another tool, I want every returned task to carry its priority, so that I can show it
20. As a developer of another tool, I want to filter the task list by priority, together with status and paging, so that I fetch only what I need
21. As a developer of another tool, I want a priority outside the four levels refused with the usual invalid request error, so that bad data never enters the board
22. As a developer of another tool, I want the API documentation to list the four levels, so that I know the allowed values
23. As a team member, I want the pages to need no JavaScript, so that they work like the rest of the board

## Implementation Decisions

- The field is called priority. The API values are super_high, high, medium and low. The pages show Super High, High, Medium and Low.
- A task always has a priority. A new task that gets none is high, on the pages and in the API.
- A new numbered migration adds the stored column and sets every existing task to high. No applied migration is edited.
- The create request accepts an optional priority. The partial update accepts an optional priority, and only given fields change. The task response always includes it.
- The API task list accepts a priority filter next to the status filter. Both apply together, the total counts only matching tasks, and the order stays oldest first. A priority outside the four values answers 400 with the code invalid_request.
- The Add a task form gets a priority choice with High selected. The task page shows the priority and has a form to change it, posted to the server like the status buttons. An unknown form value answers 400 with a clear page, like an unknown status.
- The board shows the label on each task and a second row of filter links: All, Super High, High, Medium, Low. Each row keeps the other row's choice. An unknown priority in the address is ignored, as an unknown status is today.
- Queries stay in the repository module only. Pages stay server-rendered, with escaped values and no JavaScript.
- A short new decision record states the four levels, the default and the treatment of existing tasks.

## Testing Decisions

- A good test checks only what a person or another tool sees: the HTTP answer, the body and the rendered page, never how the code is organised.
- Test at two seams: the REST API under the tasks path, and the rendered web pages (the board and the task page).
- API cases: create with and without a priority; an invalid priority refused with 400; a partial update of only the priority; every response carries it; the list filtered by priority and by priority with status; total, paging and order.
- Page cases: the form creates a task with the chosen priority and with High by default; the board shows the label; the task page shows and changes it; the filter alone and with status; an unknown value shows the board; the heading count.
- Migration case: tasks from before the change get High.
- Prior art: the existing API, page and migration tests, which already cover the status filter, the forms and schema changes.

## Out of Scope

- Ordering the board by priority.
- Colours, icons or other styling of the priority.
- Other priority levels, or a setting to change the list.
- A history of priority changes.
- Paging of the board beyond the first 100 tasks.
- Editing a task's title or notes.

## Further Notes

Answers of the requester:
- Name of the field: Priority (the message said category).
- Level of a new task: High (own answer).
- Where it is set: in the Add a task form and on the task page.
- Filter: both filters work together.
- API: yes, the API and the web pages.
- Notes: add a fourth level, Super High.
- Levels: yes, four: Super High, High, Medium, Low.
- Existing tasks: become High.
- Order: keep oldest first.
- Look: a plain text label, no colour.
- Test seams: yes, the REST API and the rendered pages.

Assumed, not confirmed: the API values are super_high, high, medium and low.
Assumed, not confirmed: an unknown priority in a page address is ignored, and one in the API list filter answers 400.
Assumed, not confirmed: the priority filter links show on the board next to the status links.

No duplicate found. Related but different: the open issues about board columns, counts and paging.

spec-task: 01a25f27-0f30-7000-86de-853bfeaccdfa
