# ToDo API — матрица Эйзенхауэра

Учебное API на FastAPI, SQLAlchemy и PostgreSQL. Задачи и статистика доступны через
`/api/v2`. Приложение использует асинхронные сессии БД.

## Подготовка базы

- Для существующего проекта Supabase выполните `sql/part5.sql` в SQL Editor от
  имени владельца. Миграция добавляет nullable-поле `deadline_at` и включает RLS.
- Для пустой БД сначала выполните `sql/part4.sql`, затем `sql/part5.sql`.
- После этого выполните `sql/part5-scheduler.sql` от имени владельца. Он
  добавляет `is_urgent` и заполняет поле по сохранённому квадранту.
- Выполните `sql/part6.sql`, чтобы создать таблицу пользователей и внешний ключ
  `tasks.user_id`. Ранее созданные задачи сохраняются и до назначения владельца
  доступны только администратору.
- Для приложения используйте отдельную роль с `CONNECT`, `USAGE` на схему `public`
  и последовательность `public.tasks_id_seq`, правами `SELECT`, `INSERT`,
  `UPDATE`, `DELETE` на `public.tasks` и политикой RLS для этой роли.
- Скопируйте `.env.example` в `.env` и задайте `DATABASE_URL` для Supabase Session
  pooler. В имени пользователя используется формат `APP_ROLE.PROJECT_REF`.
  Специальные символы в пароле должны быть закодированы для URL.
- Добавьте в `.env` значение `SECRET_KEY`, сгенерированное командой
  `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

Для роли из `DATABASE_URL` настройте доступ к `users` от имени владельца
базы. В примере замените `app_role` на имя серверной роли:

```sql
GRANT SELECT, INSERT (email, nickname, hashed_password), UPDATE (hashed_password)
ON public.users TO app_role;
GRANT USAGE ON SEQUENCE public.users_id_seq TO app_role;
CREATE POLICY users_backend ON public.users FOR ALL TO app_role
    USING (true) WITH CHECK (true);
```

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
| `POST /api/v2/auth/register` | Регистрация пользователя с ролью `user` |
| `POST /api/v2/auth/login` | Вход по email и паролю, выдача JWT на 24 часа |
| `GET /api/v2/auth/me` | Профиль авторизованного пользователя |
| `PATCH /api/v2/auth/change-password` | Смена пароля с проверкой текущего, ответ `204` |
| `GET /api/v2/admin/users` | Список пользователей с количеством задач, только для администратора |
| `GET /api/v2/tasks` | Список задач |
| `POST /api/v2/tasks` | Создание задачи, ответ `201` |
| `GET /api/v2/tasks/quadrant/{quadrant}` | Фильтр по квадранту Q1–Q4 |
| `GET /api/v2/tasks/status/{status}` | Фильтр по статусу `completed` или `pending` |
| `GET /api/v2/tasks/search?q=текст` | Поиск по заголовку или описанию без учёта регистра |
| `GET /api/v2/tasks/today` | Задачи с дедлайном на текущую дату по Москве |
| `GET /api/v2/tasks/{task_id}` | Задача по идентификатору |
| `PUT /api/v2/tasks/{task_id}` | Обновление переданных полей |
| `PATCH /api/v2/tasks/{task_id}/complete` | Отметка о выполнении |
| `DELETE /api/v2/tasks/{task_id}` | Удаление задачи, ответ `200` с идентификатором и заголовком |
| `GET /api/v2/stats` | Количество задач по квадрантам и статусам |
| `GET /api/v2/stats/deadlines` | Незавершённые задачи с дедлайном в порядке дат |
| `GET /api/v2/stats/timing` | Выполненные в срок или позже, незавершённые в плане или просроченные |

## Учетные записи и роли

После регистрации нажмите **Authorize** в Swagger UI и введите email в
поле `username`. FastAPI ожидает при входе форму, а при регистрации
принимает JSON с полями `nickname`, `email` и `password`. Для защищённых
запросов передавайте `Authorization: Bearer <access_token>`.

Обычный пользователь работает со своими задачами. Администратор видит
общую статистику и может работать с задачами любого владельца. При POST
владельцем всегда становится текущий пользователь. Смена пароля требует
полей `old_password` и `new_password`. Пароли хранятся как хеши Argon2id.

Чтобы назначить администратора, сначала зарегистрируйте выбранную учётную
запись и выполните в SQL Editor от имени владельца базы:

```sql
UPDATE public.users SET role = 'admin' WHERE email = 'admin@example.com';
```

Для ранее созданных задач назначьте владельца вручную в SQL Editor:

```sql
UPDATE public.tasks AS task
SET user_id = account.id
FROM public.users AS account
WHERE account.email = 'user@example.com' AND task.id = 1 AND task.user_id IS NULL;
```

## Срок выполнения

При создании можно указать `deadline_at` в формате `ГГГГ-ММ-ДД`, например:

```json
{
  "title": "Подготовить отчёт",
  "description": "Проверить API в Swagger",
  "is_important": true,
  "deadline_at": "2026-12-05"
}
```

При обновлении можно передать только новую дату или очистить её через
`"deadline_at": null`. Новая задача без срока считается несрочной.
`days_until_deadline` — это
разность между дедлайном и текущей московской датой. Ноль означает, что срок
истекает сегодня, отрицательное число означает просрочку. Задача считается
срочной, когда до срока не больше трёх дней. У старых задач без дедлайна
`deadline_at` и `days_until_deadline` равны `null`, а квадрант сохраняется.
Поле `status_message` поясняет состояние задачи. День дедлайна входит в
допустимый срок выполнения целиком. В статистику сроков входят задачи с
дедлайном, а у завершённых задач учитывается дата фактического завершения по Москве.

## Автоматический пересчёт

При запуске FastAPI стартует APScheduler. Каждый день в 09:00 по Москве он
одним запросом обновляет `is_urgent` и `quadrant` у незавершённых задач с
дедлайном, если вычисленные значения изменились. Для фоновых запусков
процесс FastAPI должен работать. API вычисляет значения по текущей дате
при каждом чтении, поэтому ответы актуальны и между фоновыми запусками.
