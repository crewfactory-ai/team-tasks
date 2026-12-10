"""The only module that queries the database (ADR 0002)."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas import TaskIn, TaskPriority, TaskStatus, TaskUpdate


def create_task(session: Session, data: TaskIn, *, now: datetime | None = None) -> Task:
    task = Task(
        id=str(uuid4()),
        title=data.title,
        notes=data.notes,
        status=data.status,
        priority=data.priority,
        created_at=now or datetime.now(UTC),
    )
    session.add(task)
    session.commit()
    return task


def get_task(session: Session, task_id: str) -> Task | None:
    return session.get(Task, task_id)


def list_tasks(
    session: Session,
    *,
    offset: int,
    limit: int,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
) -> tuple[list[Task], int]:
    query = select(Task)
    count = select(func.count()).select_from(Task)
    if status is not None:
        query = query.where(Task.status == status)
        count = count.where(Task.status == status)
    if priority is not None:
        query = query.where(Task.priority == priority)
        count = count.where(Task.priority == priority)
    total = session.scalar(count) or 0
    page = session.scalars(query.order_by(Task.created_at, Task.id).offset(offset).limit(limit))
    return list(page), total


def update_task(session: Session, task: Task, change: TaskUpdate) -> Task:
    for field, value in change.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    session.commit()
    return task


def delete_task(session: Session, task: Task) -> None:
    session.delete(task)
    session.commit()
