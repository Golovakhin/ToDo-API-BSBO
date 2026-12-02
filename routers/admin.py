from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from dependencies import DatabaseSession, get_current_admin
from models import Task, User
from schemas_auth import UserTaskCount


router = APIRouter(prefix="/admin", tags=["Администрирование"])


@router.get("/users", response_model=list[UserTaskCount])
async def get_users(
    db: DatabaseSession, admin: Annotated[User, Depends(get_current_admin)]
) -> list[UserTaskCount]:
    query = (
        select(User.id, User.nickname, User.email, User.role, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
    )
    return [UserTaskCount.model_validate(row) for row in (await db.execute(query)).mappings()]
