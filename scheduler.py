import logging
from datetime import timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import or_, update

from database import async_session_maker
from models import Task
from models.task import MOSCOW, URGENT_DAYS, current_date


logger = logging.getLogger("uvicorn.error")


async def update_task_urgency() -> None:
    today = current_date()
    urgent = Task.deadline_at <= today + timedelta(days=URGENT_DAYS)
    quadrant = Task.effective_quadrant(today)
    statement = update(Task).where(
        Task.completed.is_not(True),
        Task.deadline_at.is_not(None),
        or_(
            Task.stored_urgency.is_distinct_from(urgent),
            Task.stored_quadrant.is_distinct_from(quadrant),
        ),
    ).values(stored_urgency=urgent, stored_quadrant=quadrant)
    async with async_session_maker.begin() as session:
        result = await session.execute(statement)
    logger.info("Автоматический пересчёт срочности. Обновлено задач: %d", result.rowcount)


def start_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=MOSCOW)
    scheduler.add_job(
        update_task_urgency,
        CronTrigger(hour=9, minute=0, timezone=MOSCOW),
        id="update_urgency",
        coalesce=True,
        max_instances=1,
        misfire_grace_time=3600,
    )
    scheduler.start()
    logger.info("Планировщик срочности запущен. Ежедневно в 09:00 МСК.")
    return scheduler
