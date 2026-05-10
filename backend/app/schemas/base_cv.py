"""Base CV Pydantic schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class BaseCVCreate(BaseModel):
    """Payload for POST /base-cvs."""

    content: str = Field(..., min_length=1, max_length=50_000)


class BaseCVUpdate(BaseModel):
    """Payload for PUT /base-cvs/{id}."""

    content: str = Field(..., min_length=1, max_length=50_000)


class BaseCVRead(BaseModel):
    """Response for GET /base-cvs."""

    id: UUID
    content: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
