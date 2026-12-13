from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from models.user import User
from schemas.auth import LoginRequest, SignUpRequest
from shared import (
    BadRequestError,
    RoleEnum,
    UnauthorizedError,
    create_access_token,
    hash_password,
    verify_password,
)


def register_user(db: Session, payload: SignUpRequest) -> User:
    # 1. Check if email already exists in DB
    existing_user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing_user:
        raise BadRequestError("An account with this email already exists")

    # 2. Build ORM Model with hashed password & safe role
    new_user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=RoleEnum(payload.role.value),
    )

    # 3. Persist to PostgreSQL
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def authenticate_user(db: Session, payload: LoginRequest) -> str:
    # 1. Query User from DB via Model
    user = db.scalar(select(User).where(User.email == payload.email.lower()))

    # 2. Verify credentials (use identical error message to prevent email enumeration)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")

    if not user.is_active:
        raise UnauthorizedError("Account is disabled")

    # 3. Mint signed JWT containing user_id and role
    return create_access_token(
        user_id=str(user.id),
        role=user.role,
        secret_key=settings.JWT_SECRET_KEY,
        expires_minutes=settings.JWT_EXPIRE_MINUTES,
    )