from datetime import datetime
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
    is_urgent: bool = Field(description="Срочность задачи")


class TaskCreate(TaskBase):
    model_config = ConfigDict(extra="ignore")


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Title | None = None
    description: Description | None = None
    is_important: bool | None = None
    is_urgent: bool | None = None
    completed: bool | None = None

    @field_validator("title", "is_important", "is_urgent", "completed")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Поле можно пропустить, но нельзя передать null")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Уникальный идентификатор задачи", examples=[1])
    quadrant: Quadrant = Field(description="Квадрант матрицы Эйзенхауэра", examples=["Q1"])
    completed: bool = False
    created_at: datetime
    completed_at: datetime | None = None
