# Pydantic модели
from pydantic import BaseModel, ConfigDict, Field, StrictBool


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    is_important: StrictBool
    is_urgent: StrictBool
