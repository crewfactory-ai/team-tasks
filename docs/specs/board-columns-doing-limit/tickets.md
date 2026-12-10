# Tickets: board columns and Doing limit

## T01: Refuse a fourth task in Doing through the API

Area: backend. Blocked by: none.

## Parent

#58

## What to build

The API refuses to put a fourth task in Doing, by update or by creation. The refusal answers 409 with the code doing_limit_reached and a plain message, and changes nothing. One rule in the repository decides, so the pages can reuse it. The API docs describe the new answer, and the record of decisions on task status is updated for the limit of three.

## Acceptance criteria

- [ ] PATCH of a fourth task to Doing answers 409 with code doing_limit_reached and a message, and the task keeps its status
- [ ] POST of a task with status Doing as the fourth answers 409 and stores nothing
- [ ] The third task in Doing is accepted; after a task leaves Doing, a new one is accepted
- [ ] Saving a task already in Doing again with status Doing is accepted
- [ ] A board with more than three tasks in Doing still lets tasks leave Doing
- [ ] The 409 answer is documented on create and update in the API docs, and the status record of decisions is updated
- [ ] Tests use the HTTP test client and carry the criterion ID in their names

## Blocked by

None (can start immediately)

## T02: Show the board as four status columns

Area: frontend. Blocked by: none.

## Parent

#58

## What to build

The board shows one column for each status, in the order To do, In progress, Done, Blocked. Each heading shows the status label and the number of tasks. Cards link to the task page. An empty column says it has no tasks. Blocked tasks stay shown in red. Adding a task and the status filter links stay; a filter link shows only its column. The page stays server-rendered, escaped, with no JavaScript.

## Acceptance criteria

- [ ] The board shows four columns in the stated order, each with its count and its tasks
- [ ] An empty column shows a message that it has no tasks
- [ ] Blocked tasks are marked in red in their column
- [ ] A card opens its task page, and the add form still works
- [ ] The filter links stay, and a filter shows only the chosen column
- [ ] Page tests use the HTTP test client and carry the criterion ID in their names

## Blocked by

None (can start immediately)

## T03: Refuse a fourth task in Doing on the task page

Area: frontend. Blocked by: T01.

## Parent

#58

## What to build

When a person presses Start on a task page and three tasks are already in Doing, the page shows a refusal that says the limit of three in Doing is reached, answers 409 and links back to the board. The task stays in its column. The page uses the rule from T01.

## Acceptance criteria

- [ ] Starting a fourth task from its page answers 409 with the message that the limit of three in Doing is reached
- [ ] The refusal page has a link back to the board, and the task keeps its status
- [ ] Starting a task works again after one task leaves Doing
- [ ] Moving a task out of Doing is always possible, also on a board over the limit
- [ ] Page tests use the HTTP test client and carry the criterion ID in their names

## Blocked by

- T01
