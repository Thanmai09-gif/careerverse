"""Authentication DTOs (Pydantic v2)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    """Input payload for new account registration."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return value.strip().lower()

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 non-space characters.")
        return cleaned


class LoginRequest(BaseModel):
    """Input payload for user login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    """Safe public user representation (never exposes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    role: Literal["student", "admin"]
    is_active: bool
    full_name: str | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token response returned after login/registration."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in_minutes: int
    user: UserResponse
