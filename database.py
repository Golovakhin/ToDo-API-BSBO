from datetime import datetime, timezone
from itertools import count
from typing import Any


QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
initial_time = datetime.now(timezone.utc)

# Общее хранилище задач в памяти процесса.
tasks_db: list[dict[str, Any]] = [
    {
        "id": 1,
        "title": "Сдать проект по FastAPI",
        "description": "Завершить разработку API и написать документацию",
        "is_important": True,
        "is_urgent": True,
        "quadrant": "Q1",
        "completed": False,
        "created_at": initial_time,
        "completed_at": None,
    },
    {
        "id": 2,
        "title": "Изучить SQLAlchemy",
        "description": "Прочитать документацию и попробовать примеры",
        "is_important": True,
        "is_urgent": False,
        "quadrant": "Q2",
        "completed": False,
        "created_at": initial_time,
        "completed_at": None,
    },
    {
        "id": 3,
        "title": "Сходить на лекцию",
        "description": "Лекция по разработке API",
        "is_important": False,
        "is_urgent": True,
        "quadrant": "Q3",
        "completed": False,
        "created_at": initial_time,
        "completed_at": None,
    },
    {
        "id": 4,
        "title": "Посмотреть сериал",
        "description": "Новый сезон любимого сериала",
        "is_important": False,
        "is_urgent": False,
        "quadrant": "Q4",
        "completed": True,
        "created_at": initial_time,
        "completed_at": initial_time,
    },
]

task_ids = count(max((task["id"] for task in tasks_db), default=0) + 1)
