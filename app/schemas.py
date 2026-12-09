from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

TaskStatus = Literal["todo", "doing", "done", "blocked"]


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = "todo"
    due_date: date | None = None


class TaskUpdate(BaseModel):
    """A partial change: each field that is left out keeps its value."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: TaskStatus | None = None
    due_date: date | None = None


class TaskOut(BaseModel):
    id: UUID
    title: str
    notes: str | None
    status: TaskStatus
    due_date: date | None
    created_at: datetime


class TaskPage(BaseModel):
    items: list[TaskOut]
    offset: int
    limit: int
    total: int


class ErrorOut(BaseModel):
    code: str
    message: str
