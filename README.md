# ToDo API — матрица Эйзенхауэра

Учебное API на FastAPI, SQLAlchemy и PostgreSQL. Задачи и статистика доступны через
`/api/v2`. Приложение использует асинхронные сессии БД.

## Подготовка базы

- Для существующего проекта Supabase выполните `sql/part5.sql` в SQL Editor от
  имени владельца. Миграция добавляет nullable-поле `deadline_at` и включает RLS.
- Для пустой БД сначала выполните `sql/part4.sql`, затем `sql/part5.sql`.
- Для приложения используйте отдельную роль с `CONNECT`, `USAGE` на схему `public`
  и последовательность `public.tasks_id_seq`, правами `SELECT`, `INSERT`,
  `UPDATE`, `DELETE` на `public.tasks` и политикой RLS для этой роли.
- Скопируйте `.env.example` в `.env` и задайте `DATABASE_URL` для Supabase Session
  pooler. В имени пользователя используется формат `APP_ROLE.PROJECT_REF`.
  Специальные символы в пароле должны быть закодированы для URL.

## Запуск в PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_connection.py --verify-only
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

[Swagger UI](http://127.0.0.1:8000/docs) · [Проверка соединения](http://127.0.0.1:8000/health)

## Маршруты

| Метод и путь | Действие |
| --- | --- |
| `GET /` | Версия, сведения об API и ссылки на документацию |
| `GET /health` | Запрос `SELECT 1` в БД, ответ `503` при недоступности |
| `GET /api/v2/tasks` | Список задач |
| `POST /api/v2/tasks` | Создание задачи, ответ `201` |
| `GET /api/v2/tasks/quadrant/{quadrant}` | Фильтр по квадранту Q1–Q4 |
| `GET /api/v2/tasks/status/{status}` | Фильтр по статусу `completed` или `pending` |
| `GET /api/v2/tasks/search?q=текст` | Поиск по заголовку или описанию без учёта регистра |
| `GET /api/v2/tasks/{task_id}` | Задача по идентификатору |
| `PUT /api/v2/tasks/{task_id}` | Обновление переданных полей |
| `PATCH /api/v2/tasks/{task_id}/complete` | Отметка о выполнении |
| `DELETE /api/v2/tasks/{task_id}` | Удаление задачи, ответ `200` с идентификатором и заголовком |
| `GET /api/v2/stats` | Количество задач по квадрантам и статусам |
| `GET /api/v2/stats/deadlines` | Незавершённые задачи с дедлайном в порядке дат |

При создании укажите `deadline_at` в формате `ГГГГ-ММ-ДД`, например:

```json
{
  "title": "Подготовить отчёт",
  "description": "Проверить API в Swagger",
  "is_important": true,
  "deadline_at": "2026-12-05"
}
```

При обновлении можно передать только новую дату. `days_until_deadline` — это
разность между дедлайном и текущей московской датой. Ноль означает, что срок
истекает сегодня, отрицательное число означает просрочку. Задача считается
срочной, когда до срока не больше трёх дней. У старых задач без дедлайна
`deadline_at` и `days_until_deadline` равны `null`, а квадрант сохраняется.
