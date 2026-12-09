from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import UserRole


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=2, max_length=150)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: UserRole
    is_active: bool


class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = "bearer"


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    name: str
    age: int | None = None
    gender: str | None = None
    occupation: str | None = None
    state: str | None = None
    annual_income: int | None = None
    category: str | None = None
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = Field(default=None, max_length=32)
    occupation: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    annual_income: int | None = Field(default=None, ge=0)
    category: str | None = Field(default=None, max_length=50)


class SchemeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    ministry: str | None = None
    level: str
    state: str | None = None
    eligible_categories: list[str]
    eligible_occupations: list[str]
    max_income: int | None = None
    min_age: int | None = None
    max_age: int | None = None
    official_url: str | None = None
    is_active: bool


class SchemeListResponse(BaseModel):
    items: list[SchemeResponse]
    total: int
    page: int
    limit: int
