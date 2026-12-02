from fastapi import APIRouter
from sqlalchemy import Date, cast, func, select

from dependencies import CurrentUser, DatabaseSession, task_scope
from models import Task
from models.task import MOSCOW, QUADRANTS, current_date
from schemas import DeadlineResponse, TimingStatsResponse

router = APIRouter(prefix="/stats", tags=["Статистика"])


@router.get("")
async def get_tasks_stats(db: DatabaseSession, user: CurrentUser) -> dict:
    quadrant = Task.effective_quadrant(current_date())
    completed = Task.completed.is_(True)
    query = select(quadrant, completed, func.count()).where(task_scope(user)).group_by(quadrant, completed)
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
async def get_pending_deadlines(db: DatabaseSession, user: CurrentUser) -> list[DeadlineResponse]:
    today = current_date()
    query = select(Task).where(
        task_scope(user), Task.completed.is_not(True), Task.deadline_at.is_not(None)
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


@router.get("/timing", response_model=TimingStatsResponse)
async def get_timing_stats(db: DatabaseSession, user: CurrentUser) -> dict:
    completed = Task.completed.is_(True)
    completed_date = cast(Task.completed_at + MOSCOW.utcoffset(None), Date)
    today = current_date()
    query = select(
        func.count().filter(completed, completed_date <= Task.deadline_at).label("completed_on_time"),
        func.count().filter(completed, completed_date > Task.deadline_at).label("completed_late"),
        func.count().filter(~completed, Task.deadline_at >= today).label("on_plan_pending"),
        func.count().filter(~completed, Task.deadline_at < today).label("overdue_pending"),
    ).select_from(Task).where(task_scope(user))
    return dict((await db.execute(query)).mappings().one())
