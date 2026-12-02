CREATE TABLE IF NOT EXISTS public.tasks (
    id SERIAL PRIMARY KEY,
    title VARCHAR(256) NOT NULL,
    description TEXT,
    is_important BOOLEAN DEFAULT FALSE,
    is_urgent BOOLEAN DEFAULT FALSE,
    quadrant VARCHAR(2) NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
    completed_at TIMESTAMP WITHOUT TIME ZONE
);

ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS is_urgent BOOLEAN DEFAULT FALSE;

INSERT INTO public.tasks (title, description, is_important, is_urgent, quadrant, completed)
SELECT sample.*
FROM (VALUES
    ('Сдать проект по FastAPI', 'Завершить разработку API и написать документацию', TRUE, TRUE, 'Q1', FALSE),
    ('Изучить SQLAlchemy', 'Прочитать документацию и попробовать примеры', TRUE, FALSE, 'Q2', FALSE),
    ('Сходить на лекцию', NULL, FALSE, TRUE, 'Q3', FALSE),
    ('Посмотреть сериал', 'Новый сезон любимого сериала', FALSE, FALSE, 'Q4', TRUE),
    ('Проверить подключение к PostgreSQL', 'Запустить тест и проверить ответ SELECT 1', TRUE, TRUE, 'Q1', FALSE),
    ('Подготовиться к защите проекта', 'Повторить SQL и работу асинхронных сессий', TRUE, FALSE, 'Q2', FALSE),
    ('Уточнить время консультации', 'Проверить расписание на сегодня', FALSE, TRUE, 'Q3', FALSE),
    ('Собрать список фильмов', 'Выбрать фильм на выходные', FALSE, FALSE, 'Q4', FALSE)
) AS sample(title, description, is_important, is_urgent, quadrant, completed)
WHERE NOT EXISTS (SELECT 1 FROM public.tasks WHERE tasks.title = sample.title);
