# Tickets for #102: Task priority levels with a filter

## T01: Priority on tasks in the database and the REST API

Area: backend. Category: enhancement.

## Parent

#102

## What to build

Every task has a priority of Super High, High, Medium or Low (API values super_high, high, medium, low). Another tool can send a priority when it creates a task, leave it out and get High, change only the priority with a partial update, read it on every task, and filter the task list by priority together with status and paging. Tasks that exist today become High. A short decision record (ADR 0008) states the four levels, the default and the treatment of existing tasks. The pages need no visible change in this ticket, but the repository accepts the priority filter so the pages ticket can use it.

## Acceptance criteria

- [ ] A new numbered migration adds the priority column and sets every existing task to High. No applied migration changes.
- [ ] Create accepts an optional priority and defaults to high. Update changes only the priority when only it is sent.
- [ ] Every task response carries priority.
- [ ] The list filters by priority alone and with status. The total counts only matching tasks and the order stays oldest first.
- [ ] A priority outside the four levels, on create, update or the list filter, answers 400 with the code invalid_request.
- [ ] The API docs list the four levels.
- [ ] ADR 0008 is added.
- [ ] Tests at the REST API seam and for the migration, with the criterion ID in each test name. Tests and the linter pass.

## Blocked by

- None (can start immediately)

## T02: Priority on the board and the task page

Area: frontend. Category: enhancement.

## Parent

#102

## What to build

A person picks a priority in the Add a task form (High selected), sees a plain text priority label on each board task and on the task page, and changes it on the task page. The board has a second row of filter links (All, Super High, High, Medium, Low) that works with the status row, marks the current choices and keeps the heading count honest. The board stays oldest first, and an unknown priority in the address is ignored.

## Acceptance criteria

- [ ] The Add a task form has a priority choice with High selected. A task made with it has the chosen priority, and High when the field is missing.
- [ ] The board shows each task's priority label, and the task page shows it.
- [ ] The task page has a form to change the priority. The change leaves title, notes, status and creation date untouched. An unknown form value answers 400 with a clear page.
- [ ] The board has the priority link row with All. Each row keeps the other row's choice, and the current choices are marked.
- [ ] The heading count matches the chosen filters, and the order stays oldest first.
- [ ] An unknown priority in the address shows the board.
- [ ] Pages stay server-rendered with escaped values and no JavaScript. Tests at the rendered-page seam pass with the criterion ID in each test name, and the linter passes.

## Blocked by

- Blocked by T01
