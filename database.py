import os
from collections.abc import AsyncIterator
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

load_dotenv(Path(__file__).with_name(".env"))
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("Укажите DATABASE_URL в файле .env.")

url = make_url(DATABASE_URL)
if url.drivername != "postgresql+asyncpg":
    raise RuntimeError("Используйте префикс postgresql+asyncpg:// в DATABASE_URL.")

host = url.host or ""
is_supabase = host.endswith((".supabase.com", ".supabase.co"))
connect_args = {"timeout": 10, "statement_cache_size": 0}
if is_supabase:
    connect_args["ssl"] = "require"

engine = create_async_engine(url, pool_pre_ping=True, connect_args=connect_args)
async_session_maker = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)


class Base(DeclarativeBase):
    pass


async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with async_session_maker() as session:
        yield session


async def init_db() -> None:
    async with engine.begin() as connection:
        if is_supabase:
            await connection.execute(text("SELECT deadline_at, is_urgent, user_id FROM public.tasks LIMIT 0"))
            await connection.execute(text("SELECT id, nickname, email, hashed_password, role FROM public.users LIMIT 0"))
        else:
            await connection.run_sync(Base.metadata.create_all)
            await connection.execute(text("ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS deadline_at DATE"))
            await connection.execute(text(
                "ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS is_urgent BOOLEAN NOT NULL DEFAULT FALSE"
            ))
            await connection.execute(text(
                "ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS user_id INTEGER "
                "CONSTRAINT fk_tasks_user_id REFERENCES public.users(id) ON DELETE CASCADE"
            ))
            await connection.execute(text("CREATE INDEX IF NOT EXISTS ix_tasks_user_id ON public.tasks(user_id)"))
