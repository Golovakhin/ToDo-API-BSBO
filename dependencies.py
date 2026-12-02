from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy import true
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import ColumnElement

from auth_utils import decode_access_token
from database import get_async_session
from models import Task, User, UserRole


DatabaseSession = Annotated[AsyncSession, Depends(get_async_session)]
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v2/auth/login")


def invalid_credentials(detail: str = "Не удалось проверить учётные данные") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], db: DatabaseSession
) -> User:
    try:
        user_id = decode_access_token(token)
    except (InvalidTokenError, ValueError):
        raise invalid_credentials() from None
    if not 0 < user_id <= 2_147_483_647:
        raise invalid_credentials()
    user = await db.get(User, user_id)
    if user is None:
        raise invalid_credentials()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_admin(current_user: CurrentUser) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(403, "Недостаточно прав доступа")
    return current_user


def task_scope(user: User) -> ColumnElement[bool]:
    return true() if user.role == UserRole.ADMIN else Task.user_id == user.id
