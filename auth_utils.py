import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from starlette.concurrency import run_in_threadpool


TOKEN_ISSUER = "todo-api"
TOKEN_LIFETIME = timedelta(hours=24)
ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummy-password-for-unknown-accounts")


def signing_key() -> str:
    key = os.getenv("SECRET_KEY", "")
    if len(key.encode()) < 32:
        raise RuntimeError("Укажите сгенерированный SECRET_KEY длиной не менее 32 байт в .env.")
    return key


async def hash_password(password: str) -> str:
    return await run_in_threadpool(password_hash.hash, password)


async def verify_password(password: str, stored_hash: str) -> bool:
    return await run_in_threadpool(password_hash.verify, password, stored_hash)


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "iss": TOKEN_ISSUER, "iat": now, "exp": now + TOKEN_LIFETIME}
    return jwt.encode(claims, signing_key(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> int:
    claims = jwt.decode(
        token, signing_key(), algorithms=[ALGORITHM], issuer=TOKEN_ISSUER,
        options={"require": ["sub", "iss", "iat", "exp"]},
    )
    return int(claims["sub"])
