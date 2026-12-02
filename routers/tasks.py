from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Response, status

from database import QUADRANTS, task_ids, tasks_db
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Задачи"])


def task_quadrant(is_important: bool, is_urgent: bool) -> str:
    if is_important:
        return "Q1" if is_urgent else "Q2"
    return "Q3" if is_urgent else "Q4"


def find_task(task_id: int) -> dict[str, Any]:
    for task in tasks_db:
        if task["id"] == task_id:
            return task
    raise HTTPException(404, "Задача не найдена")


def set_completion(task: dict[str, Any], completed: bool) -> None:
    if task["completed"] != completed:
        task["completed"] = completed
        task["completed_at"] = datetime.now(timezone.utc) if completed else None


@router.get("")
async def get_all_tasks() -> dict:
    return {"count": len(tasks_db), "tasks": tasks_db}


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate) -> dict:
    record = {
        "id": next(task_ids),
        **task.model_dump(),
        "quadrant": task_quadrant(task.is_important, task.is_urgent),
        "completed": False,
        "created_at": datetime.now(timezone.utc),
        "completed_at": None,
    }
    tasks_db.append(record)
    return record


@router.get("/quadrant/{quadrant}")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in QUADRANTS:
        raise HTTPException(400, "Неверный квадрант. Используйте Q1, Q2, Q3, Q4")
    tasks = [task for task in tasks_db if task["quadrant"] == quadrant]
    return {"quadrant": quadrant, "count": len(tasks), "tasks": tasks}


@router.get("/status/{status}")
async def get_tasks_by_status(status: str) -> dict:
    if status not in ("completed", "pending"):
        raise HTTPException(404, "Статус не найден. Используйте completed или pending")
    completed = status == "completed"
    tasks = [task for task in tasks_db if task["completed"] == completed]
    return {"status": status, "count": len(tasks), "tasks": tasks}


@router.get("/search")
async def search_tasks(q: str) -> dict:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(422, "Введите минимум два символа для поиска")
    keyword = query.casefold()
    tasks = [
        task for task in tasks_db
        if keyword in task["title"].casefold()
        or keyword in (task["description"] or "").casefold()
    ]
    if not tasks:
        raise HTTPException(404, "Задачи по запросу не найдены")
    return {"query": query, "count": len(tasks), "tasks": tasks}


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int) -> dict:
    return find_task(task_id)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate) -> dict:
    task = find_task(task_id)
    changes = task_update.model_dump(exclude_unset=True)
    if "completed" in changes:
        set_completion(task, changes.pop("completed"))
    task.update(changes)
    if "is_important" in changes or "is_urgent" in changes:
        task["quadrant"] = task_quadrant(task["is_important"], task["is_urgent"])
    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int) -> dict:
    task = find_task(task_id)
    set_completion(task, True)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int) -> Response:
    tasks_db.remove(find_task(task_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
