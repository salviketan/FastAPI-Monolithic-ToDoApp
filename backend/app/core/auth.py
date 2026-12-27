from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.logger import debug_logger

password_hash: PasswordHash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/token")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token."""
    to_encode: dict = data.copy()
    if expires_delta:
        expire: datetime = datetime.now(UTC) + expires_delta
    else:
        expire: datetime = datetime.now(UTC) + timedelta(
            minutes=settings.TOKEN_EXPIRE_MINUTES,
        )

    to_encode.update({"exp": expire})

    encoded_jwt: str = jwt.encode(
        to_encode,
        key=settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )

    return encoded_jwt


def verify_access_token(token: str) -> str | None:
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            key=settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError as err:
        debug_logger.warning("verify_access_token error: %s", err)
        return None
    else:
        return payload.get("sub")
