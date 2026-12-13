import os
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable

import jwt
from fastapi import Depends
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel

from shared.exceptions import ForbiddenError, UnauthorizedError

COOKIE_NAME = "access_token"


class RoleEnum(str, Enum):
    USER = "USER"
    SELLER = "SELLER"
    ADMIN = "ADMIN"


class TokenPayload(BaseModel):
    user_id: str
    role: RoleEnum


password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hasher.verify(password, hashed_password)


DEFAULT_JWT_SECRET = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me-in-production-32-chars")
DEFAULT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
JWT_ALGORITHM = "HS256"


def create_access_token(
    user_id: str,
    role: RoleEnum,
    secret_key: str = DEFAULT_JWT_SECRET,
    expires_minutes: int = DEFAULT_EXPIRE_MINUTES,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, secret_key, algorithm=JWT_ALGORITHM)


def decode_access_token(
    token: str,
    secret_key: str = DEFAULT_JWT_SECRET,
) -> TokenPayload:
    try:
        payload = jwt.decode(token, key=secret_key, algorithms=[JWT_ALGORITHM])
        user_id: str | None = payload.get("sub")
        role_str: str | None = payload.get("role")

        if not user_id or not role_str:
            raise UnauthorizedError("Token missing required claims")

        return TokenPayload(user_id=user_id, role=RoleEnum(role_str))

    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Token has expired")
    except (jwt.InvalidTokenError, ValueError):
        raise UnauthorizedError("Invalid authentication token")


bearer_scheme = HTTPBearer(auto_error=False)
cookie_scheme = APIKeyCookie(name=COOKIE_NAME, auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    access_token_cookie: str | None = Depends(cookie_scheme),
) -> TokenPayload:
    """
    Extracts the JWT from either:
      1. Authorization: Bearer <token> header (Swagger UI / Postman / mobile)
      2. HttpOnly 'access_token' cookie (Browser Web frontend)
    """
    token: str | None = None

    if credentials and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    elif access_token_cookie:
        token = access_token_cookie

    if not token:
        raise UnauthorizedError("Missing authentication token")

    return decode_access_token(token)


def require_roles(*allowed_roles: RoleEnum) -> Callable[[TokenPayload], TokenPayload]:
    def role_checker(current_user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
        if current_user.role not in allowed_roles:
            allowed_names = ", ".join(r.value for r in allowed_roles)
            raise ForbiddenError(f"Requires one of roles: [{allowed_names}]")
        return current_user

    return role_checker