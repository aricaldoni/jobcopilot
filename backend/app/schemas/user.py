"""User-related Pydantic schemas."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class UserRead(BaseModel):
    """Public user profile returned by GET /users/me."""

    id: UUID
    email: str
    name: str
    professional_name: Optional[str] = None
    picture_url: Optional[str] = None
    preferred_language: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    """Fields the user can edit via PATCH /users/me."""

    professional_name: Optional[str] = None
    preferred_language: Optional[str] = None  # 'es' | 'en' | 'pt' | None (auto-detect)
