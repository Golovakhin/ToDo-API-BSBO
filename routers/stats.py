from fastapi import APIRouter

from routers.tasks import QUADRANTS, tasks_db

router = APIRouter(prefix="/tasks", tags=["Статистика"])


@router.get("/stats")
async def get_tasks_stats() -> dict:
    by_quadrant = dict.fromkeys(QUADRANTS, 0)
    by_status = {"completed": 0, "pending": 0}
    for task in tasks_db:
        by_quadrant[task["quadrant"]] += 1
        status = "completed" if task["completed"] else "pending"
        by_status[status] += 1
    return {
        "total_tasks": len(tasks_db),
        "by_quadrant": by_quadrant,
        "by_status": by_status,
    }
