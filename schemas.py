from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Title = Annotated[str, Field(min_length=3, max_length=100)]
Description = Annotated[str, Field(max_length=500)]
Quadrant = Literal["Q1", "Q2", "Q3", "Q4"]


class TaskBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Title = Field(description="Название задачи")
    description: Description | None = Field(default=None, description="Описание задачи")
    is_important: bool = Field(description="Важность задачи")


class TaskCreate(TaskBase):
    model_config = ConfigDict(extra="forbid")

    deadline_at: date | None = Field(default=None, description="Плановая дата выполнения, ГГГГ-ММ-ДД")


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Title | None = None
    description: Description | None = None
    is_important: bool | None = None
    deadline_at: date | None = None
    completed: bool | None = None

    @field_validator("title", "is_important", "completed")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Поле можно пропустить, но нельзя передать null")
        return value


class TaskResponse(BaseModel):
    id: int = Field(description="Уникальный идентификатор задачи", examples=[1])
    user_id: int | None = Field(description="Идентификатор владельца")
    title: str
    description: str | None
    is_important: bool
    quadrant: Quadrant = Field(description="Квадрант матрицы Эйзенхауэра", examples=["Q1"])
    is_urgent: bool = Field(description="Рассчитанная срочность")
    completed: bool = False
    created_at: datetime | None
    completed_at: datetime | None = None
    deadline_at: date | None = None
    days_until_deadline: int | None = None
    status_message: str


class DeadlineResponse(BaseModel):
    title: str
    description: str | None
    created_at: datetime | None
    deadline_at: date
    days_until_deadline: int


class TimingStatsResponse(BaseModel):
    completed_on_time: int
    completed_late: int
    on_plan_pending: int
    overdue_pending: int
