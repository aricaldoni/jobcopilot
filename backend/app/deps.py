"""Shared FastAPI dependencies."""

import logging

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import decode_supabase_jwt
from app.database import get_db
from app.models.user import User

logger = logging.getLogger(__name__)

_bearer = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate Supabase JWT and return (or auto-provision) the DB user."""
    payload = await decode_supabase_jwt(credentials.credentials)

    user_meta = payload.get("user_metadata", {})

    google_id: str | None = user_meta.get("provider_id")
    email: str | None = payload.get("email")
    name: str = user_meta.get("full_name") or user_meta.get("name") or ""
    picture_url: str | None = user_meta.get("avatar_url") or user_meta.get("picture")

    if not google_id or not email:
        raise HTTPException(status_code=401, detail="Token missing required user fields")

    result = await db.execute(select(User).where(User.google_id == google_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            google_id=google_id,
            email=email,
            name=name,
            picture_url=picture_url,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        logger.info("Auto-provisioned new user %s (%s)", user.id, email)

    return user
