"""The only module that queries the database (ADR 0002)."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas import TaskIn, TaskStatus, TaskUpdate

DOING_LIMIT = 3


class DoingLimitError(Exception):
    """A move into Doing was refused because Doing already holds DOING_LIMIT tasks."""


def _lock_for_write(session: Session) -> None:
    """Take the write lock now, so that a count and the write after it cannot interleave."""
    if session.get_bind().dialect.name != "sqlite":
        return
    raw = session.connection().connection.driver_connection
    if raw is not None and not raw.in_transaction:
        session.execute(text("BEGIN IMMEDIATE"))


def _check_doing_room(session: Session) -> None:
    """Raise DoingLimitError when Doing is full. Call it holding the write lock."""
    count = session.scalar(select(func.count()).select_from(Task).where(Task.status == "doing"))
    if (count or 0) >= DOING_LIMIT:
        session.rollback()
        raise DoingLimitError


def create_task(session: Session, data: TaskIn, *, now: datetime | None = None) -> Task:
    if data.status == "doing":
        _lock_for_write(session)
        _check_doing_room(session)
    task = Task(
        id=str(uuid4()),
        title=data.title,
        notes=data.notes,
        status=data.status,
        created_at=now or datetime.now(UTC),
    )
    session.add(task)
    session.commit()
    return task


def get_task(session: Session, task_id: str) -> Task | None:
    return session.get(Task, task_id)


def list_tasks(
    session: Session, *, offset: int, limit: int, status: TaskStatus | None = None
) -> tuple[list[Task], int]:
    query = select(Task)
    count = select(func.count()).select_from(Task)
    if status is not None:
        query = query.where(Task.status == status)
        count = count.where(Task.status == status)
    total = session.scalar(count) or 0
    page = session.scalars(query.order_by(Task.created_at, Task.id).offset(offset).limit(limit))
    return list(page), total


def update_task(session: Session, task: Task, change: TaskUpdate) -> Task:
    if change.status == "doing":
        _lock_for_write(session)
        session.refresh(task)
        if task.status != "doing":
            _check_doing_room(session)
    for field, value in change.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    session.commit()
    return task


def delete_task(session: Session, task: Task) -> None:
    session.delete(task)
    session.commit()
