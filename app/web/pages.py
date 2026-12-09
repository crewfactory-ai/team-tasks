"""The web pages (ADR 0005): string.Template, every value escaped, data only from the repository."""

from html import escape
from pathlib import Path
from string import Template
from urllib.parse import parse_qs
from uuid import UUID

from fastapi import APIRouter, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app.api.deps import SessionDep
from app.db import repository
from app.db.models import Task
from app.schemas import TaskIn, TaskStatus, TaskUpdate

router = APIRouter(include_in_schema=False)
TEMPLATES = Path(__file__).parent / "templates"
STATUS_LABELS = {
    "todo": "To do",
    "doing": "Doing",
    "done": "Done",
    "blocked": "Blocked",
}
NEXT_STATUS = {"todo": "doing", "doing": "done", "done": "todo", "blocked": "todo"}
NEXT_LABELS = {
    "todo": "Start",
    "doing": "Mark done",
    "done": "Reopen",
    "blocked": "Unblock",
}
BLOCK_FORM = (
    '<form class="inline" method="post" action="/tasks/{id}/status">'
    '<input type="hidden" name="status" value="blocked">'
    '<button class="ghost" type="submit">Mark blocked</button></form>'
)


def template(name: str) -> Template:
    return Template((TEMPLATES / name).read_text(encoding="utf-8"))


def page(title: str, body: str, status_code: int = 200) -> HTMLResponse:
    html = template("layout.html").substitute(title=escape(title), body=body)
    return HTMLResponse(html, status_code=status_code)


def not_found() -> HTMLResponse:
    return page("Not found", '<section class="card"><h1>No such task</h1></section>', 404)


async def form(request: Request) -> dict[str, str]:
    fields = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    return {name: values[0] for name, values in fields.items()}


def task_or_none(session: SessionDep, task_id: str) -> Task | None:
    try:
        return repository.get_task(session, str(UUID(task_id)))
    except ValueError:
        return None


def item(task: Task) -> str:
    return (
        f'<li class="{escape(task.status)}">'
        f'<a href="/tasks/{escape(task.id)}">{escape(task.title)}</a>'
        f'<span class="status status-{escape(task.status)}">'
        f"{escape(STATUS_LABELS[task.status])}</span></li>"
    )


def column(session: SessionDep, status: TaskStatus) -> str:
    tasks, total = repository.list_tasks(session, offset=0, limit=100, status=status)
    items = (
        '<ul class="tasks">' + "".join(item(task) for task in tasks) + "</ul>"
        if tasks
        else '<p class="empty">No tasks.</p>'
    )
    return (
        f'<section class="column column-{escape(status)}">'
        f'<h2>{escape(STATUS_LABELS[status])} <span class="muted">({total})</span></h2>'
        f"{items}</section>"
    )


@router.get("/", response_class=HTMLResponse)
def task_list(session: SessionDep) -> HTMLResponse:
    columns = "".join(column(session, status) for status in STATUS_LABELS)
    return page("Tasks", template("task_list.html").substitute(columns=columns))


@router.post("/tasks")
async def add_task(request: Request, session: SessionDep) -> Response:
    fields = await form(request)
    try:
        data = TaskIn(title=fields.get("title", "").strip(), notes=fields.get("notes") or None)
    except ValidationError:
        body = '<section class="card"><h1>A task needs a title</h1><a href="/">Back</a></section>'
        return page("Invalid task", body, 400)
    repository.create_task(session, data)
    return RedirectResponse("/", status_code=303)


@router.get("/tasks/{task_id}", response_class=HTMLResponse)
def task_detail(task_id: str, session: SessionDep) -> HTMLResponse:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    blocked = task.status == "blocked"
    body = template("task_detail.html").substitute(
        card_class="card task-blocked" if blocked else "card",
        block_form="" if blocked else BLOCK_FORM.format(id=escape(task.id)),
        id=escape(task.id),
        title=escape(task.title),
        status=escape(task.status),
        status_label=escape(STATUS_LABELS[task.status]),
        notes=escape(task.notes or "No notes."),
        created_at=escape(task.created_at.strftime("%Y-%m-%d %H:%M")),
        next_status=escape(NEXT_STATUS[task.status]),
        next_label=escape(NEXT_LABELS[task.status]),
    )
    return page(task.title, body)


@router.post("/tasks/{task_id}/status")
async def change_status(
    task_id: str, request: Request, session: SessionDep
) -> Response:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    try:
        change = TaskUpdate(status=(await form(request)).get("status"))
    except ValidationError:
        body = '<section class="card"><h1>Unknown status</h1></section>'
        return page("Invalid status", body, 400)
    try:
        repository.update_task(session, task, change)
    except repository.DoingLimitReachedError:
        body = (
            '<section class="card"><h1>Doing is full</h1>'
            "<p>Finish or move one of the three tasks in Doing first.</p>"
            f'<a href="/tasks/{escape(task.id)}">Back to the task</a></section>'
        )
        return page("Doing is full", body, 409)
    return RedirectResponse(f"/tasks/{task.id}", status_code=303)


@router.post("/tasks/{task_id}/delete")
def remove_task(task_id: str, session: SessionDep) -> Response:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    repository.delete_task(session, task)
    return RedirectResponse("/", status_code=303)
