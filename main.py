from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from database import engine, get_async_session, init_db, is_supabase
from routers import stats, tasks
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
        scheduler = start_scheduler()
        try:
            yield
        finally:
            scheduler.shutdown()
    finally:
        await engine.dispose()


app = FastAPI(
    title="ToDo лист API",
    description="API для управления задачами с использованием матрицы Эйзенхауэра",
    version="2.0.0",
    contact={"name": "Андрей Головахин"},
    lifespan=lifespan,
)

app.include_router(tasks.router, prefix="/api/v2")
app.include_router(stats.router, prefix="/api/v2")


@app.get("/")
async def read_root() -> dict:
    return {
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "contact": app.contact,
        "database": "PostgreSQL (Supabase)" if is_supabase else "PostgreSQL",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", responses={503: {"description": "База данных недоступна"}})
async def health_check(
    response: Response, db: Annotated[AsyncSession, Depends(get_async_session)]
) -> dict:
    try:
        await db.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError, TimeoutError):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unhealthy", "database": "disconnected"}
    return {"status": "healthy", "database": "connected"}
