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
from app.schemas import TaskIn, TaskUpdate

router = APIRouter(include_in_schema=False)
TEMPLATES = Path(__file__).parent / "templates"
STATUS_LABELS = {
    "todo": "To do",
    "doing": "In progress",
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


def doing_limit_refused() -> HTMLResponse:
    body = (
        '<section class="card"><h1>Doing is full</h1>'
        "<p>The limit of three tasks in Doing is reached. "
        "A task must leave Doing first.</p>"
        '<a href="/">Back to the board</a></section>'
    )
    return page("Doing is full", body, 409)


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
        f"{escape(STATUS_LABELS[task.status])}</span>"
        f'<form class="inline" method="post" action="/tasks/{escape(task.id)}/status">'
        f'<input type="hidden" name="status" value="{escape(NEXT_STATUS[task.status])}">'
        f'<button type="submit">{escape(NEXT_LABELS[task.status])}</button></form>'
        f"{'' if task.status == 'blocked' else BLOCK_FORM.format(id=escape(task.id))}</li>"
    )


def column(key: str, tasks: list[Task]) -> str:
    items = (
        '<ul class="tasks">' + "".join(item(task) for task in tasks) + "</ul>"
        if tasks
        else '<p class="empty">No tasks yet.</p>'
    )
    return (
        f'<section class="column column-{escape(key)}" data-status="{escape(key)}">'
        f'<h2>{escape(STATUS_LABELS[key])} <span class="count">{len(tasks)}</span></h2>'
        f"{items}</section>"
    )


def all_tasks(session: SessionDep, status: str | None) -> tuple[list[Task], int]:
    tasks: list[Task] = []
    while True:
        batch, total = repository.list_tasks(
            session, offset=len(tasks), limit=100, status=status
        )
        tasks += batch
        if not batch or len(tasks) >= total:
            return tasks, total


@router.get("/", response_class=HTMLResponse)
def task_list(session: SessionDep, status: str | None = None) -> HTMLResponse:
    chosen = status if status in STATUS_LABELS else None
    tasks, total = all_tasks(session, chosen)
    links = [("All", "/", chosen is None)] + [
        (label, f"/?status={key}", chosen == key) for key, label in STATUS_LABELS.items()
    ]
    filters = " ".join(
        f'<a href="{escape(href)}" class="{"current" if current else ""}">{escape(label)}</a>'
        for label, href, current in links
    )
    columns = "\n".join(
        column(key, [task for task in tasks if task.status == key]) for key in STATUS_LABELS
    )
    body = template("task_list.html").substitute(count=total, filters=filters, columns=columns)
    return page("Tasks", body)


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
        return doing_limit_refused()
    return RedirectResponse(f"/tasks/{task.id}", status_code=303)


@router.post("/tasks/{task_id}/delete")
def remove_task(task_id: str, session: SessionDep) -> Response:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    repository.delete_task(session, task)
    return RedirectResponse("/", status_code=303)
