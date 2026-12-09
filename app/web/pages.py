"""The web pages (ADR 0005): string.Template, every value escaped, data only from the repository."""

from datetime import date
from html import escape
from pathlib import Path
from string import Template
from typing import Annotated
from urllib.parse import parse_qs
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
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


def today() -> date:
    """The server's current day; tests override this dependency to fix today."""
    return date.today()


TodayDep = Annotated[date, Depends(today)]


def is_overdue(task: Task, day: date) -> bool:
    """A To do or In progress task is overdue the day after its due date."""
    return (
        task.due_date is not None
        and task.status in ("todo", "doing")
        and day > task.due_date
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


def item(task: Task, day: date) -> str:
    classes = f"{task.status} overdue" if is_overdue(task, day) else task.status
    due = (
        f'<span class="due">Due {escape(task.due_date.isoformat())}</span>'
        if task.due_date is not None
        else ""
    )
    return (
        f'<li class="{escape(classes)}">'
        f'<a href="/tasks/{escape(task.id)}">{escape(task.title)}</a>'
        f"{due}"
        f'<span class="status status-{escape(task.status)}">'
        f"{escape(STATUS_LABELS[task.status])}</span></li>"
    )


@router.get("/", response_class=HTMLResponse)
def task_list(session: SessionDep, day: TodayDep, status: str | None = None) -> HTMLResponse:
    chosen = status if status in STATUS_LABELS else None
    tasks, total = repository.list_tasks(session, offset=0, limit=100, status=chosen)
    links = [("All", "/", chosen is None)] + [
        (label, f"/?status={key}", chosen == key) for key, label in STATUS_LABELS.items()
    ]
    filters = " ".join(
        f'<a href="{escape(href)}" class="{"current" if current else ""}">{escape(label)}</a>'
        for label, href, current in links
    )
    items = (
        '<ul class="tasks">' + "".join(item(task, day) for task in tasks) + "</ul>"
        if tasks
        else '<p class="empty">No tasks yet.</p>'
    )
    body = template("task_list.html").substitute(count=total, filters=filters, items=items)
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
def task_detail(task_id: str, session: SessionDep, day: TodayDep) -> HTMLResponse:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    blocked = task.status == "blocked"
    if blocked:
        card_class = "card task-blocked"
    elif is_overdue(task, day):
        card_class = "card overdue"
    else:
        card_class = "card"
    due = (
        f"Due: {task.due_date.isoformat()}" if task.due_date is not None else "No due date"
    )
    body = template("task_detail.html").substitute(
        card_class=card_class,
        due=escape(due),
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
    repository.update_task(session, task, change)
    return RedirectResponse(f"/tasks/{task.id}", status_code=303)


@router.post("/tasks/{task_id}/delete")
def remove_task(task_id: str, session: SessionDep) -> Response:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    repository.delete_task(session, task)
    return RedirectResponse("/", status_code=303)
