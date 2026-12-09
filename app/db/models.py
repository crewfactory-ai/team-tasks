from datetime import date, datetime

from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str]
    notes: Mapped[str | None]
    status: Mapped[str]
    created_at: Mapped[datetime]
    due_date: Mapped[date | None]
