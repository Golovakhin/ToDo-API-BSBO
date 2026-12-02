from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task
from models.task import QUADRANTS, current_date
from schemas import DeadlineResponse

router = APIRouter(prefix="/stats", tags=["Статистика"])
DatabaseSession = Annotated[AsyncSession, Depends(get_async_session)]


@router.get("")
async def get_tasks_stats(db: DatabaseSession) -> dict:
    quadrant = Task.effective_quadrant(current_date())
    completed = Task.completed.is_(True)
    query = select(quadrant, completed, func.count()).group_by(quadrant, completed)
    by_quadrant = dict.fromkeys(QUADRANTS, 0)
    by_status = {"completed": 0, "pending": 0}
    for group, is_completed, count in await db.execute(query):
        by_quadrant[group] += count
        by_status["completed" if is_completed else "pending"] += count
    return {
        "total_tasks": sum(by_status.values()),
        "by_quadrant": by_quadrant,
        "by_status": by_status,
    }


@router.get("/deadlines", response_model=list[DeadlineResponse])
async def get_pending_deadlines(db: DatabaseSession) -> list[DeadlineResponse]:
    today = current_date()
    query = select(Task).where(
        Task.completed.is_not(True), Task.deadline_at.is_not(None)
    ).order_by(Task.deadline_at, Task.id)
    return [
        DeadlineResponse(
            title=task.title,
            description=task.description,
            created_at=task.created_at,
            deadline_at=task.deadline_at,
            days_until_deadline=(task.deadline_at - today).days,
        )
        for task in await db.scalars(query)
    ]
