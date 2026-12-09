import re
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, Field

TaskStatus = Literal["todo", "doing", "done", "blocked"]
DAY_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_day(value: object) -> date:
    """Accept only a calendar day written YYYY-MM-DD, never a time or a number."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not DAY_PATTERN.fullmatch(value):
        raise ValueError("due_date must be a calendar day written YYYY-MM-DD")
    return date.fromisoformat(value)


DueDate = Annotated[date, BeforeValidator(parse_day)]


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = "todo"
    due_date: DueDate | None = None


class TaskUpdate(BaseModel):
    """A partial change: each field that is left out keeps its value."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: TaskStatus | None = None
    due_date: DueDate | None = None


class TaskOut(BaseModel):
    id: UUID
    title: str
    notes: str | None
    status: TaskStatus
    created_at: datetime
    due_date: date | None


class TaskPage(BaseModel):
    items: list[TaskOut]
    offset: int
    limit: int
    total: int


class ErrorOut(BaseModel):
    code: str
    message: str
