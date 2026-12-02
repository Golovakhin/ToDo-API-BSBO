from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from dependencies import CurrentUser, DatabaseSession, task_scope
from models import Task, User
from models.task import QUADRANTS, URGENT_DAYS, current_date, task_quadrant
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Задачи"])


async def find_task(
    db: DatabaseSession, task_id: int, user: User, *, for_update: bool = False
) -> Task:
    query = select(Task).where(Task.id == task_id, task_scope(user))
    if for_update:
        query = query.with_for_update()
    task = await db.scalar(query)
    if task is None:
        if await db.scalar(select(Task.id).where(Task.id == task_id)) is not None:
            raise HTTPException(403, "Нет доступа к этой задаче")
        raise HTTPException(404, "Задача не найдена")
    return task


def set_completion(task: Task, completed: bool) -> None:
    if bool(task.completed) != completed:
        task.completed = completed
        task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None) if completed else None


def task_response(task: Task, today: date) -> TaskResponse:
    days = task.days_until(today)
    urgent = task.urgency(today)
    quadrant = task.stored_quadrant if days is None else task_quadrant(bool(task.is_important), urgent)
    if task.completed:
        message = "Задача выполнена"
    elif days is None:
        message = "Дедлайн не указан"
    elif days < 0:
        message = "Задача просрочена"
    elif days == 0:
        message = "Срок истекает сегодня"
    else:
        message = "Срок ещё не истёк"
    return TaskResponse(
        id=task.id,
        user_id=task.user_id,
        title=task.title,
        description=task.description,
        is_important=bool(task.is_important),
        is_urgent=urgent,
        quadrant=quadrant,
        completed=bool(task.completed),
        created_at=task.created_at,
        completed_at=task.completed_at,
        deadline_at=task.deadline_at,
        days_until_deadline=days,
        status_message=message,
    )


@router.get("", response_model=list[TaskResponse])
async def get_all_tasks(db: DatabaseSession, user: CurrentUser) -> list[TaskResponse]:
    today = current_date()
    tasks = await db.scalars(select(Task).where(task_scope(user)).order_by(Task.id))
    return [task_response(task, today) for task in tasks]


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, db: DatabaseSession, user: CurrentUser) -> TaskResponse:
    today = current_date()
    urgent = task.deadline_at is not None and (task.deadline_at - today).days <= URGENT_DAYS
    record = Task(
        **task.model_dump(),
        user_id=user.id,
        stored_quadrant=task_quadrant(task.is_important, urgent),
        stored_urgency=urgent,
        completed=False,
    )
    db.add(record)
    await db.flush()
    response = task_response(record, today)
    await db.commit()
    return response


@router.get("/quadrant/{quadrant}", response_model=list[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: DatabaseSession, user: CurrentUser) -> list[TaskResponse]:
    if quadrant not in QUADRANTS:
        raise HTTPException(400, "Неверный квадрант. Используйте Q1, Q2, Q3, Q4")
    today = current_date()
    query = select(Task).where(task_scope(user), Task.effective_quadrant(today) == quadrant).order_by(Task.id)
    return [task_response(task, today) for task in await db.scalars(query)]


@router.get("/status/{status}", response_model=list[TaskResponse])
async def get_tasks_by_status(status: str, db: DatabaseSession, user: CurrentUser) -> list[TaskResponse]:
    if status not in ("completed", "pending"):
        raise HTTPException(404, "Статус не найден. Используйте completed или pending")
    today = current_date()
    completed = Task.completed.is_(True)
    query = select(Task).where(task_scope(user), completed if status == "completed" else ~completed).order_by(Task.id)
    return [task_response(task, today) for task in await db.scalars(query)]


@router.get("/search", response_model=list[TaskResponse])
async def search_tasks(
    db: DatabaseSession, user: CurrentUser, q: Annotated[str, Query(min_length=2)]
) -> list[TaskResponse]:
    keyword = q.strip()
    if len(keyword) < 2:
        raise HTTPException(422, "Введите минимум два символа для поиска")
    today = current_date()
    query = select(Task).where(
        task_scope(user),
        or_(Task.title.icontains(keyword, autoescape=True), Task.description.icontains(keyword, autoescape=True)),
    ).order_by(Task.id)
    tasks = [task_response(task, today) for task in await db.scalars(query)]
    if not tasks:
        raise HTTPException(404, "Задачи по запросу не найдены")
    return tasks


@router.get("/today", response_model=list[TaskResponse])
async def get_tasks_due_today(db: DatabaseSession, user: CurrentUser) -> list[TaskResponse]:
    today = current_date()
    query = select(Task).where(task_scope(user), Task.deadline_at == today).order_by(Task.id)
    return [task_response(task, today) for task in await db.scalars(query)]


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: DatabaseSession, user: CurrentUser) -> TaskResponse:
    return task_response(await find_task(db, task_id, user), current_date())


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate, db: DatabaseSession, user: CurrentUser) -> TaskResponse:
    task = await find_task(db, task_id, user, for_update=True)
    today = current_date()
    changes = task_update.model_dump(exclude_unset=True)
    if "completed" in changes:
        set_completion(task, changes.pop("completed"))
    for field, value in changes.items():
        setattr(task, field, value)
    urgent = task.urgency(today)
    if "deadline_at" in changes and task.deadline_at is None:
        urgent = False
    task.stored_urgency = urgent
    task.stored_quadrant = task_quadrant(bool(task.is_important), urgent)
    response = task_response(task, today)
    await db.commit()
    return response


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: DatabaseSession, user: CurrentUser) -> TaskResponse:
    task = await find_task(db, task_id, user, for_update=True)
    set_completion(task, True)
    response = task_response(task, current_date())
    await db.commit()
    return response


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
async def delete_task(task_id: int, db: DatabaseSession, user: CurrentUser) -> dict:
    task = await find_task(db, task_id, user, for_update=True)
    result = {"message": "Задача успешно удалена", "id": task.id, "title": task.title}
    await db.delete(task)
    await db.commit()
    return result
