# Show the board as status columns and limit Doing to three tasks

## Problem Statement

Our team keeps starting too much at once. The board shows tasks as one flat list with a filter, so nobody sees at a glance how the work is spread over To do, In progress, Done and Blocked. Nothing stops people from putting many tasks in Doing, through the web pages or through the API, so work piles up half finished.

## Solution

The board shows one column for each status: To do, In progress, Done and Blocked. Each column lists its tasks and shows its count. A task can never be moved into Doing when three tasks are already in Doing. The web pages and the API both refuse the move, leave the task where it is, and say why. People still move a task from its own page, as today.

```mermaid
flowchart TD
    A[Open the board] --> B[See four columns: To do, In progress, Done, Blocked]
    B --> C[Open a task and press Start]
    C --> D{Are 3 tasks already in Doing?}
    D -- No --> E[Task moves to In progress and the board shows it]
    D -- Yes --> F[Task stays where it is]
    F --> G[Page or API explains that the limit of 3 is reached]
    G --> H[Finish or block a task in Doing, then try again]
    H --> C
```

## User Stories

1. As a team member, I want the board to show one column for each status, so that I see how our work is spread at a glance
2. As a team member, I want the columns to be To do, In progress, Done and Blocked, so that every status has its place
3. As a team member, I want each column to show how many tasks it holds, so that I do not have to count them
4. As a team member, I want Blocked tasks to stay shown in red in their column, so that stuck work still stands out
5. As a team member, I want an empty column to say that it has no tasks, so that I know the board is not broken
6. As a team member, I want to add a task from the board as today, so that adding work stays quick
7. As a team member, I want to open a task from its card in a column, so that I can read its notes and change its status
8. As a team member, I want to move a task between columns from its task page as today, so that I keep a way of working I know
9. As a team member, I want a fourth task to be refused when I try to start it, so that we finish work before we begin more
10. As a team member, I want the refused task to stay in its current column, so that nothing moves by surprise
11. As a team member, I want a clear message on the page that says the limit of three in Doing is reached, so that I understand why it was refused
12. As a team member, I want to start a task again as soon as one task leaves Doing, so that the limit never blocks me without a reason
13. As a team member, I want to be able to move a task out of Doing at any time, so that the limit never traps work
14. As a team member, I want the limit to apply when I create a task straight into Doing, so that nobody can go around it
15. As a developer of another tool, I want the API to refuse a fourth task in Doing, so that my tool cannot break the team's rule
16. As a developer of another tool, I want a separate error code for this refusal, so that my tool can tell it apart from a bad request
17. As a developer of another tool, I want the refusal to change nothing, so that I can retry safely later
18. As a developer of another tool, I want the API docs to describe the new answer, so that I can handle it without guessing
19. As a team lead, I want existing boards that already hold more than three tasks in Doing to keep working, so that the rollout breaks nothing
20. As a team lead, I want no task to be moved automatically, so that the change surprises nobody
21. As a team lead, I want the limit to be the same on every entry point, so that the rule is trustworthy

## Implementation Decisions

- The board page renders four columns, one for each task status, in the order To do, In progress, Done, Blocked. Each column heading shows the status label and the number of tasks in it.
- The board keeps its page style: server-rendered, escaped values, no JavaScript, as the record of decisions on pages requires. Moving a task stays on the task page; cards in the columns do not get move buttons.
- The limit of tasks in Doing is a fixed value of three, defined in one place. It is not a setting.
- One rule decides the limit, and both the web pages and the API use it: a task may enter Doing only when fewer than three tasks are in Doing.
- The rule applies to every way a task can reach Doing: a status change from the API, a status change from the task page, and the creation of a task whose status is Doing.
- A task that is already in Doing and is saved again with the status Doing is not a move and is not refused.
- When the rule refuses a move, nothing is stored or changed and the task keeps its status.
- API: the refusal answers 409 with the error code doing_limit_reached and a plain message. The error body keeps the usual shape with a code and a message. The new answer is documented for the create and update operations.
- Web pages: the refusal shows a page with the message that the limit of three in Doing is reached, with a link back to the board, and the task stays where it is.
- Existing data: tasks already in Doing beyond three are left as they are. The limit only blocks new tasks from entering Doing. Such a board can still move tasks out of Doing.
- No schema change and no migration are needed, because the status is stored as text.
- The record of decisions on task status needs a short update or a new record for the limit.

## Testing Decisions

- A good test checks what people and tools see, through the app's HTTP test client, and not how the code is built inside.
- Seams, confirmed by the requester: the REST API (create and update of tasks) and the web pages (the board and the status change on a task page).
- API tests: the fourth task in Doing by update answers 409 with the code doing_limit_reached and does not change the task; creating a task directly in Doing as the fourth is refused; the third task is accepted; after a task leaves Doing, a new one is accepted; saving a Doing task again as Doing is accepted; a board with more than three tasks in Doing already still lets tasks leave Doing.
- Page tests: the board shows four columns with their counts and tasks, Blocked tasks stay marked; starting a fourth task from the task page shows the message and the task keeps its status.
- Prior art: the existing tests of the API and the web pages, which use the same HTTP test client and a test database.

## Out of Scope

- A limit that the team can change in a setting, and limits for other statuses.
- Moving tasks by drag and drop or by buttons on the cards.
- Moving extra Doing tasks back to To do automatically.
- Paging of long columns, and counts shown in the filter links (separate open issues cover paging and counts).
- Any change to the edit of a task title or notes.
- JavaScript on the board.

## Further Notes

Answers of the requester:
- Where the limit applies: both the web pages and the API.
- When a fourth task is started: refuse it, keep the task where it is, and say why.
- Columns: four, To do, In progress, Done, Blocked.
- Tasks already over the limit: leave them as they are and only block new entries to Doing.
- API answer: 409 with the code doing_limit_reached and a message.
- Moving tasks: keep it on the task page; the columns only display.
- The limit value: fixed at three for now.
- Test seams: the API and the web pages, as proposed.
- Notes fields of all three forms: nothing else.

Assumed, not confirmed: creating a task directly in Doing counts toward the limit and is refused as the fourth.
Assumed, not confirmed: saving a task that is already in Doing again with the status Doing is allowed.
Assumed, not confirmed: the refusal page on the web answers with status 409 and a link back to the board.
Assumed, not confirmed: the existing status filter links stay on the board.

No duplicate found. Open issues about counts per status, paging, editing titles and blank titles touch the same board but not the same idea.

spec-task: 01a25d46-03f0-7000-9a6b-db1d8d80d849
