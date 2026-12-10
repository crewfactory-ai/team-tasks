"""The only module that queries the database (ADR 0002)."""

import threading
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas import TaskIn, TaskStatus, TaskUpdate

DOING_LIMIT = 3
# One app process on SQLite (ADR 0002): one lock makes the count and the write one step.
DOING_LOCK = threading.Lock()


class DoingLimitReachedError(Exception):
    """Three tasks are in doing and a task tried to enter it (ADR 0004)."""

    def __init__(self) -> None:
        super().__init__(f"At most {DOING_LIMIT} tasks may be in Doing.")


def count_doing(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Task).where(Task.status == "doing")) or 0


def create_task(session: Session, data: TaskIn, *, now: datetime | None = None) -> Task:
    task = Task(
        id=str(uuid4()),
        title=data.title,
        notes=data.notes,
        status=data.status,
        created_at=now or datetime.now(UTC),
    )
    with DOING_LOCK:
        if task.status == "doing" and count_doing(session) >= DOING_LIMIT:
            raise DoingLimitReachedError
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
    fields = change.model_dump(exclude_unset=True)
    with DOING_LOCK:
        enters_doing = fields.get("status") == "doing" and task.status != "doing"
        if enters_doing and count_doing(session) >= DOING_LIMIT:
            raise DoingLimitReachedError
        for field, value in fields.items():
            setattr(task, field, value)
        session.commit()
    return task


def delete_task(session: Session, task: Task) -> None:
    session.delete(task)
    session.commit()
