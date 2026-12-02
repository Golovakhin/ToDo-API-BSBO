from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from auth_utils import DUMMY_HASH, create_access_token, hash_password, verify_password
from dependencies import CurrentUser, DatabaseSession, invalid_credentials
from models import User
from schemas_auth import PasswordChange, Token, UserCreate, UserResponse


router = APIRouter(prefix="/auth", tags=["Аутентификация"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: DatabaseSession) -> User:
    user = User(
        nickname=data.nickname,
        email=data.email.casefold(),
        hashed_password=await hash_password(data.password.get_secret_value()),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        if getattr(error.orig, "sqlstate", None) != "23505":
            raise
        raise HTTPException(400, "Пользователь с таким email или никнеймом уже существует") from None
    return user


@router.post("/login", response_model=Token)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DatabaseSession, response: Response
) -> Token:
    email = form.username.strip().casefold()
    if len(email) > 100 or len(form.password) > 128:
        raise invalid_credentials("Неверный email или пароль")
    user = await db.scalar(select(User).where(User.email == email))
    verified = await verify_password(form.password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not verified:
        raise invalid_credentials("Неверный email или пароль")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser) -> User:
    return user


@router.patch("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: PasswordChange, user: CurrentUser, db: DatabaseSession) -> None:
    # Обновляем прочитанный при аутентификации объект под блокировкой строки.
    await db.refresh(user, with_for_update=True)
    old_password = data.old_password.get_secret_value()
    new_password = data.new_password.get_secret_value()
    if not await verify_password(old_password, user.hashed_password):
        raise HTTPException(400, "Неверный текущий пароль")
    if old_password == new_password:
        raise HTTPException(400, "Новый пароль должен отличаться от текущего")
    user.hashed_password = await hash_password(new_password)
    await db.commit()
