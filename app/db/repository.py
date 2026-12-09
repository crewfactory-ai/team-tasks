"""The only module that queries the database (ADR 0002)."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas import TaskIn, TaskStatus, TaskUpdate

DOING_LIMIT = 3


class DoingLimitReachedError(Exception):
    """A task cannot move into Doing: Doing already holds the limit."""

    def __init__(self, limit: int = DOING_LIMIT) -> None:
        super().__init__(limit)
        self.limit = limit


def _lock_for_write(session: Session) -> None:
    """Take the SQLite write lock first, so that the count and the write are one step."""
    connection = session.connection()
    if not connection.connection.dbapi_connection.in_transaction:
        connection.execute(text("BEGIN IMMEDIATE"))


def _count_doing(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Task).where(Task.status == "doing")) or 0


def _refuse_if_doing_is_full(session: Session) -> None:
    if _count_doing(session) >= DOING_LIMIT:
        session.rollback()
        raise DoingLimitReachedError


def create_task(session: Session, data: TaskIn, *, now: datetime | None = None) -> Task:
    if data.status == "doing":
        _lock_for_write(session)
        _refuse_if_doing_is_full(session)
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
    values = change.model_dump(exclude_unset=True)
    if values.get("status") == "doing":
        _lock_for_write(session)
        session.refresh(task)
        if task.status != "doing":
            _refuse_if_doing_is_full(session)
    for field, value in values.items():
        setattr(task, field, value)
    session.commit()
    return task


def delete_task(session: Session, task: Task) -> None:
    session.delete(task)
    session.commit()
