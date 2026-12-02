from datetime import date, datetime, timedelta, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text, case, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import ColumnElement

from database import Base


QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
URGENT_DAYS = 3
MOSCOW = timezone(timedelta(hours=3))


def current_date() -> date:
    return datetime.now(MOSCOW).date()


def task_quadrant(important: bool, urgent: bool) -> str:
    if important:
        return "Q1" if urgent else "Q2"
    return "Q3" if urgent else "Q4"


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str | None] = mapped_column(Text)
    is_important: Mapped[bool | None] = mapped_column(Boolean, server_default=false())
    stored_urgency: Mapped[bool] = mapped_column("is_urgent", Boolean, server_default=false())
    stored_quadrant: Mapped[str] = mapped_column("quadrant", String(2))
    completed: Mapped[bool | None] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
    deadline_at: Mapped[date | None] = mapped_column(Date)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", name="fk_tasks_user_id", ondelete="CASCADE"), index=True
    )
    owner: Mapped["User | None"] = relationship(back_populates="tasks")

    def days_until(self, today: date) -> int | None:
        return (self.deadline_at - today).days if self.deadline_at else None

    def urgency(self, today: date) -> bool:
        days = self.days_until(today)
        return self.stored_quadrant in ("Q1", "Q3") if days is None else days <= URGENT_DAYS

    @classmethod
    def effective_quadrant(cls, today: date) -> ColumnElement[str]:
        urgent = cls.deadline_at <= today + timedelta(days=URGENT_DAYS)
        return case(
            (cls.deadline_at.is_(None), cls.stored_quadrant),
            (cls.is_important.is_(True) & urgent, "Q1"),
            (cls.is_important.is_(True), "Q2"),
            (urgent, "Q3"),
            else_="Q4",
        )
