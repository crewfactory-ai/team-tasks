from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.api.deps import SessionDep
from app.api.errors import TaskNotFoundError
from app.db import repository
from app.db.models import Task
from app.schemas import (
    ErrorOut,
    TaskCounts,
    TaskIn,
    TaskOut,
    TaskPage,
    TaskStatus,
    TaskUpdate,
)

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])
NOT_FOUND = {404: {"model": ErrorOut}}


def to_out(task: Task) -> TaskOut:
    return TaskOut(
        id=UUID(task.id),
        title=task.title,
        notes=task.notes,
        status=task.status,
        created_at=task.created_at,
    )


def find(session: SessionDep, task_id: UUID) -> Task:
    task = repository.get_task(session, str(task_id))
    if task is None:
        raise TaskNotFoundError(str(task_id))
    return task


@router.post("", status_code=201)
def create_task(body: TaskIn, session: SessionDep) -> TaskOut:
    return to_out(repository.create_task(session, body))


@router.get("")
def list_tasks(
    session: SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    status: TaskStatus | None = None,
) -> TaskPage:
    tasks, total = repository.list_tasks(session, offset=offset, limit=limit, status=status)
    return TaskPage(items=[to_out(task) for task in tasks], offset=offset, limit=limit, total=total)


@router.get("/counts", response_model=TaskCounts)
def count_tasks(session: SessionDep) -> TaskCounts:
    return TaskCounts(**repository.count_by_status(session))


@router.get("/{task_id}", responses=NOT_FOUND)
def get_task(task_id: UUID, session: SessionDep) -> TaskOut:
    return to_out(find(session, task_id))


@router.patch("/{task_id}", responses=NOT_FOUND)
def update_task(task_id: UUID, body: TaskUpdate, session: SessionDep) -> TaskOut:
    return to_out(repository.update_task(session, find(session, task_id), body))


@router.delete("/{task_id}", status_code=204, responses=NOT_FOUND)
def delete_task(task_id: UUID, session: SessionDep) -> Response:
    repository.delete_task(session, find(session, task_id))
    return Response(status_code=204)
