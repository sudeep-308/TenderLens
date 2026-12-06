"""Pydantic schemas for user authentication and role-based access control."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

UserRole = Literal["admin", "bid_manager", "analyst", "viewer"]


class RegisterRequest(BaseModel):
    """Payload to register a new TenderLens user."""

    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = "bid_manager"


class LoginRequest(BaseModel):
    """Payload to authenticate with email and password."""

    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    """Public user representation returned by auth endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    default_company_id: int | None = None
    created_at: datetime


class AuthTokenOut(BaseModel):
    """JWT access token response paired with the authenticated user profile."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserRoleUpdate(BaseModel):
    """Admin payload to modify a user's role or active status."""

    role: UserRole | None = None
    is_active: bool | None = None
    default_company_id: int | None = None
