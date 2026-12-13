import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from shared import RoleEnum


# Strict signup role enum: physically prevents ADMIN registration at the schema layer
class SignUpRoleEnum(str, Enum):
    USER = "USER"
    SELLER = "SELLER"


# --- Incoming Schemas ---
class SignUpRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: SignUpRoleEnum = SignUpRoleEnum.USER


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# --- Outgoing Schemas ---
class UserResponse(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: RoleEnum
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"