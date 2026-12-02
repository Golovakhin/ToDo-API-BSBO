from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from auth_utils import signing_key
from database import engine, get_async_session, init_db, is_supabase
from routers import admin, auth, stats, tasks
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        signing_key()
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
    version="3.0.0",
    contact={"name": "Андрей Головахин"},
    swagger_ui_init_oauth={"clientId": "swagger-ui"},
    lifespan=lifespan,
)

app.include_router(tasks.router, prefix="/api/v2")
app.include_router(stats.router, prefix="/api/v2")
app.include_router(auth.router, prefix="/api/v2")
app.include_router(admin.router, prefix="/api/v2")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    if request.url.path.startswith("/api/v2/auth/"):
        error = RequestValidationError([
            {key: value for key, value in item.items() if key != "input"}
            for item in error.errors()
        ])
    return await request_validation_exception_handler(request, error)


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
