# Tickets for #67: Board as status columns, with a limit of three tasks in Doing

## T01: Refuse a fourth task in Doing in the API

Area: backend. Blocked by: none.

### Parent

Parent: #67

### What to build

The API refuses to put more than three tasks in Doing. Creating a task in Doing, or moving a task into Doing from another status, answers 409 with the code doing_limit_reached and a message that names the limit of three, when Doing already holds three or more tasks. The check lives in the repository, in the same transaction as the write, so the pages can reuse it. Only Doing counts. A change to a task already in Doing is never refused. Tasks already over the limit stay as they are. A short ADR 0008 records the rule.

### Acceptance criteria

- [ ] Update to Doing of a fourth task answers 409 doing_limit_reached, and the task keeps its status
- [ ] Create with status doing is refused the same way when Doing holds three
- [ ] A task already in Doing can still be edited (for example its notes)
- [ ] Moving a Doing task to done or blocked frees a slot; Blocked tasks do not count
- [ ] With more than three in Doing, existing tasks are untouched and one more move into Doing is refused
- [ ] The API docs list the 409 answer for create and update
- [ ] ADR 0008 is added; tests carry the criterion id in their names; tests and linter pass

### Blocked by

None (can start immediately)

## T02: Show the board as four status columns

Area: frontend. Blocked by: none.

### Parent

Parent: #67

### What to build

The board shows one column for each status in the order To do, Doing, Done, Blocked. Each column has a heading with its task count and lists its tasks oldest first, at most 100. An empty column says it has no tasks. Blocked tasks stay in red. The filter links stay: a chosen status shows only its column, and an unknown value shows all four. Pages stay server-rendered with escaped values and no JavaScript.

### Acceptance criteria

- [ ] Four columns appear in order, each with its count and its own tasks
- [ ] Blocked tasks keep their red look
- [ ] An empty column shows a no-tasks message
- [ ] A filter such as /?status=doing shows only that column; an unknown filter shows all four
- [ ] Values are escaped; no JavaScript is added
- [ ] Tests on the web pages carry the criterion id in their names; tests and linter pass

### Blocked by

None (can start immediately)

## T03: Show a refusal page when Start is refused on the board

Area: frontend. Blocked by: T01.

### Parent

Parent: #67

### What to build

When a person presses Start (or any status change into Doing) and the limit of three is reached, the page shows a message that names the limit of three, with a link back to the board, and answers 409. The task keeps its status. Without this ticket, the status route would fail on the new error, so it ships together with T01.

### Acceptance criteria

- [ ] Start on a fourth task shows the refusal message and a link back to the board, with status 409
- [ ] The task keeps its status after the refusal
- [ ] Moving a Doing task out of Doing frees a slot at once, and Start then works
- [ ] A status change of a task that is already in Doing is never refused
- [ ] Tests on the web pages carry the criterion id in their names; tests and linter pass

### Blocked by

- T01
