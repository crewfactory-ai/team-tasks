"""The only module that queries the database (ADR 0002)."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas import TaskIn, TaskStatus, TaskUpdate

DOING_LIMIT = 3


class DoingLimitReachedError(Exception):
    def __init__(self) -> None:
        super().__init__(f"{DOING_LIMIT} tasks are already in progress")


def _refuse_over_limit(session: Session) -> None:
    """Count doing over the whole table, after the change is flushed (same transaction)."""
    doing = session.scalar(select(func.count()).select_from(Task).where(Task.status == "doing"))
    if (doing or 0) > DOING_LIMIT:
        session.rollback()
        raise DoingLimitReachedError


def create_task(session: Session, data: TaskIn, *, now: datetime | None = None) -> Task:
    task = Task(
        id=str(uuid4()),
        title=data.title,
        notes=data.notes,
        status=data.status,
        created_at=now or datetime.now(UTC),
    )
    session.add(task)
    session.flush()
    if task.status == "doing":
        _refuse_over_limit(session)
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
    was_doing = task.status == "doing"
    for field, value in change.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    session.flush()
    if task.status == "doing" and not was_doing:
        _refuse_over_limit(session)
    session.commit()
    return task


def delete_task(session: Session, task: Task) -> None:
    session.delete(task)
    session.commit()
