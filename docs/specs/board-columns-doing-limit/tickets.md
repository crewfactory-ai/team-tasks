# Tickets for #85

## T01: Refuse a fourth task in Doing on the API
Area: backend. Blocked by: None (can start immediately).

### Parent
#85

### What to build
At most three tasks may be in Doing. Creating a task in Doing, or setting a task to Doing, when three are already there is refused with HTTP 409, code `doing_limit_reached` and a message that names the limit of three. Nothing is stored. The rule sits in the data layer so the web pages can reuse it. State the limit in the task status decision record.

### Acceptance criteria
- [ ] Moving a task into Doing at zero, one and two tasks in Doing succeeds
- [ ] A fourth task is refused on create and on update: 409, `doing_limit_reached`, the standard code and message body, and the task is unchanged
- [ ] Reopening or unblocking into Doing at the limit is refused
- [ ] A task already in Doing set to Doing again is not refused; edits of title or notes are never refused, even with more than three in Doing from before
- [ ] Moving a task out of Doing makes room again
- [ ] Two concurrent requests cannot both pass at two tasks
- [ ] ADR 0004 states the limit; no migration; the list endpoint is unchanged
- [ ] Tests carry the criterion ID in their name; tests and lint pass

### Blocked by
None (can start immediately).

## T02: Show the board as four columns
Area: frontend. Blocked by: None (can start immediately).

### Parent
#85

### What to build
The board page shows all tasks in four columns in the order To do, In progress, Done, Blocked. Each column shows its count and a short empty message when it holds no task. Blocked tasks are red. Each task keeps its title link and its buttons (Start, Mark done, Reopen, Unblock, Mark blocked). Pages stay server-rendered, escaped, with no JavaScript.

### Acceptance criteria
- [ ] Four columns in the fixed order, each task in the column of its status
- [ ] Each column shows its count; an empty column shows an empty message
- [ ] A blocked task is in the Blocked column in red
- [ ] Each task title links to its page and the buttons still move the task
- [ ] Every value is escaped; no JavaScript
- [ ] Tests carry the criterion ID in their name; tests and lint pass

### Blocked by
None (can start immediately).

## T03: Explain a refused move on the board
Area: frontend. Blocked by: T01, T02.

### Parent
#85

### What to build
When a button on the board would put a fourth task in Doing, the move is refused. The person sees a page with the message that the limit of three is reached and that a task must leave Doing first, and a link back to the board. The task stays in its column. Starting a task works again once one leaves Doing.

### Acceptance criteria
- [ ] A refused Start, Reopen or Unblock answers 409 with the message that names the limit of three and a link to the board
- [ ] The refused task stays in its column and nothing is stored
- [ ] After a task leaves Doing, the same move works
- [ ] A task already in Doing set to Doing again does not show the refusal
- [ ] Tests carry the criterion ID in their name; tests and lint pass

### Blocked by
- T01
- T02
