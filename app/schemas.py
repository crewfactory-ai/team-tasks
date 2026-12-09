from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

TaskStatus = Literal["todo", "doing", "done", "blocked"]
TaskPriority = Literal["low", "medium", "high", "super_high"]


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = "todo"
    priority: TaskPriority = "medium"


class TaskUpdate(BaseModel):
    """A partial change: each field that is left out keeps its value."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None

    @field_validator("priority")
    @classmethod
    def priority_is_not_null(cls, value: TaskPriority | None) -> TaskPriority:
        """Leaving priority out keeps it; an explicit null is refused."""
        if value is None:
            raise ValueError("priority cannot be null")
        return value


class TaskOut(BaseModel):
    id: UUID
    title: str
    notes: str | None
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime


class TaskPage(BaseModel):
    items: list[TaskOut]
    offset: int
    limit: int
    total: int


class ErrorOut(BaseModel):
    code: str
    message: str
