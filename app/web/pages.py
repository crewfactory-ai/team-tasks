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
PRIORITY_LABELS = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
    "super_high": "Super high",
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


def unknown_priority() -> HTMLResponse:
    body = '<section class="card"><h1>Unknown priority</h1><a href="/">Back</a></section>'
    return page("Invalid priority", body, 400)


def priority_options(selected: str) -> str:
    return "".join(
        f'<option value="{escape(key)}"{" selected" if key == selected else ""}>'
        f"{escape(label)}</option>"
        for key, label in PRIORITY_LABELS.items()
    )


def board_href(status: str | None, priority: str | None) -> str:
    pairs = (("status", status), ("priority", priority))
    params = [f"{name}={value}" for name, value in pairs if value]
    return "/?" + "&".join(params) if params else "/"


def filter_links(links: list[tuple[str, str, bool]]) -> str:
    return " ".join(
        f'<a href="{escape(href)}" class="{"current" if current else ""}">{escape(label)}</a>'
        for label, href, current in links
    )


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
        f'<span class="priority">{escape(PRIORITY_LABELS[task.priority])}</span></li>'
    )


@router.get("/", response_class=HTMLResponse)
def task_list(
    session: SessionDep, status: str | None = None, priority: str | None = None
) -> HTMLResponse:
    chosen = status if status in STATUS_LABELS else None
    level = priority if priority in PRIORITY_LABELS else None
    tasks, total = repository.list_tasks(
        session, offset=0, limit=100, status=chosen, priority=level
    )
    filters = filter_links(
        [("All", board_href(None, level), chosen is None)]
        + [
            (label, board_href(key, level), chosen == key)
            for key, label in STATUS_LABELS.items()
        ]
    )
    priority_filters = filter_links(
        [("All", board_href(chosen, None), level is None)]
        + [
            (label, board_href(chosen, key), level == key)
            for key, label in PRIORITY_LABELS.items()
        ]
    )
    items = (
        '<ul class="tasks">' + "".join(item(task) for task in tasks) + "</ul>"
        if tasks
        else '<p class="empty">No tasks yet.</p>'
    )
    body = template("task_list.html").substitute(
        count=total,
        filters=filters,
        priority_filters=priority_filters,
        priority_options=priority_options("medium"),
        items=items,
    )
    return page("Tasks", body)


@router.post("/tasks")
async def add_task(request: Request, session: SessionDep) -> Response:
    fields = await form(request)
    try:
        data = TaskIn(
            title=fields.get("title", "").strip(),
            notes=fields.get("notes") or None,
            priority=fields.get("priority", "medium"),
        )
    except ValidationError as error:
        if any(detail["loc"][:1] == ("priority",) for detail in error.errors()):
            return unknown_priority()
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
        priority_label=escape(PRIORITY_LABELS[task.priority]),
        priority_options=priority_options(task.priority),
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


@router.post("/tasks/{task_id}/priority")
async def change_priority(
    task_id: str, request: Request, session: SessionDep
) -> Response:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    try:
        change = TaskUpdate(priority=(await form(request)).get("priority"))
    except ValidationError:
        return unknown_priority()
    repository.update_task(session, task, change)
    return RedirectResponse(f"/tasks/{task.id}", status_code=303)


@router.post("/tasks/{task_id}/delete")
def remove_task(task_id: str, session: SessionDep) -> Response:
    task = task_or_none(session, task_id)
    if task is None:
        return not_found()
    repository.delete_task(session, task)
    return RedirectResponse("/", status_code=303)
