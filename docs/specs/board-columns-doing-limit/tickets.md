# Tickets for #49: board columns and a limit of three in Doing

## T01: Refuse a fourth task in Doing in the API
Area: backend. Blocked by: none.

### Parent
#49

### What to build
An API client that moves a fourth task into Doing, by a status change or by creating a task with status doing, gets 409 with the code doing_limit_reached and a message that names the limit of three. The task keeps its old status. A change that keeps a task in Doing, or moves it out, is always accepted, also when Doing holds more than three. The rule lives in one place below the API and the web pages, and the count and the write happen together. The decision record of the task status names the limit and the Blocked status.

### Acceptance criteria
- [ ] A fourth move into Doing answers 409 with the code doing_limit_reached and the task keeps its status
- [ ] The third move into Doing is accepted
- [ ] Creating a task with status doing follows the limit
- [ ] A change that keeps a task in Doing is accepted when Doing is full
- [ ] Moving a task out of Doing is accepted when Doing holds more than three, and it frees a place
- [ ] The error body has a code and a message, and the list endpoint with its status parameter is unchanged
- [ ] The decision record of the task status is updated
- [ ] Tests through the test client on the tasks path, with the criterion ID in each name

### Blocked by
None (can start immediately)

## T02: Board with four status columns
Area: frontend. Blocked by: none.

### Parent
#49

### What to build
The board shows one column for each status in the order To do, Doing, Done, Blocked. Each column lists its tasks oldest first, each linking to its task page, and shows its real total in the heading, with at most its first 100 tasks. An empty column says it has no tasks. Blocked tasks stay red. The status filter links are gone and a status in the address is ignored.

### Acceptance criteria
- [ ] The board shows four columns in the right order with the right tasks and counts
- [ ] Tasks are oldest first and link to their pages
- [ ] An empty column shows a message
- [ ] A column shows at most 100 tasks and its count is the real total
- [ ] The filter links are gone and a status in the address changes nothing
- [ ] Blocked tasks are red
- [ ] Tests through the test client on the board page, with the criterion ID in each name

### Blocked by
None (can start immediately)

## T03: Refused move into Doing on the task page
Area: frontend. Blocked by: T01.

### Parent
#49

### What to build
A person who chooses Start on a task page while Doing holds three tasks sees a page that says to finish or move one of the three first, with a link back to the task. The page answers with status 409 and the task keeps its status. Moving a task out of Doing, to Done or Blocked, still works when Doing is full or over the limit. A new task added on the board still starts in To do.

### Acceptance criteria
- [ ] A refused Start answers 409 with the message and a link back to the task, and the task keeps its status
- [ ] A Start with fewer than three tasks in Doing works as before
- [ ] Mark done and Mark blocked work on a Doing task when Doing is full or over the limit
- [ ] A new task from the board starts in To do
- [ ] Tests through the test client on the task page, with the criterion ID in each name

### Blocked by
- T01
