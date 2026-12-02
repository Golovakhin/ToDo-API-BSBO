import argparse
import asyncio
from pathlib import Path

from sqlalchemy import func, select, text


async def check_connection(seed: bool, verify_only: bool = False) -> None:
    from database import engine, init_db, is_supabase
    from models import Task

    provider = "Supabase" if is_supabase else "PostgreSQL"
    print(f"Проверка подключения к {provider}...")
    try:
        async with engine.connect() as connection:
            result = await connection.scalar(text("SELECT 1"))
            if result != 1:
                raise RuntimeError("Неожиданный результат SELECT 1.")
            version = await connection.scalar(text("SHOW server_version"))
        print(f"Подключение успешно. SELECT 1 = {result}")
        print(f"Сервер PostgreSQL {version}")
        if is_supabase:
            print("Подключение к Supabase требует TLS (ssl=require).")

        if seed:
            script = Path(__file__).with_name("sql") / "part4.sql"
            async with engine.begin() as connection:
                raw_connection = await connection.get_raw_connection()
                await raw_connection.driver_connection.execute(
                    script.read_text(encoding="utf-8")
                )
            print("Учебные задачи добавлены.")

        if not verify_only:
            await init_db()
        async with engine.connect() as connection:
            query = select(Task.stored_quadrant, func.count()).group_by(Task.stored_quadrant)
            counts = dict((await connection.execute(query)).all())
        print(f"Таблица tasks доступна. Всего задач: {sum(counts.values())}.")
        quadrants = ("Q1", "Q2", "Q3", "Q4")
        print(", ".join(f"{quadrant}: {counts.get(quadrant, 0)}" for quadrant in quadrants))
        print("Проверки пройдены.")
    finally:
        await engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Проверка подключения PostgreSQL")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--seed", action="store_true", help="Загрузить восемь учебных задач")
    mode.add_argument(
        "--verify-only", action="store_true", help="Проверить подключение в режиме чтения"
    )
    args = parser.parse_args()
    try:
        asyncio.run(check_connection(args.seed, args.verify_only))
        return 0
    except Exception as error:
        original = getattr(error, "orig", error)
        code = getattr(original, "sqlstate", None)
        message = str(error) if isinstance(error, RuntimeError) else type(original).__name__
        print(f"Ошибка проверки: {message}" + (f" (SQLSTATE {code})" if code else ""))
        print("Проверьте DATABASE_URL, состояние проекта и доступ к сети.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
