"""Base CV CRUD endpoints."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models.base_cv import BaseCV
from app.models.user import User
from app.schemas.base_cv import BaseCVCreate, BaseCVRead, BaseCVUpdate

router = APIRouter(prefix="/base-cvs", tags=["base-cvs"])


@router.get("", response_model=List[BaseCVRead])
async def list_base_cvs(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all base CVs for the current user, newest first."""
    result = await db.execute(
        select(BaseCV)
        .where(BaseCV.user_id == user.id)
        .order_by(BaseCV.created_at.desc())
    )
    return result.scalars().all()


@router.post("", response_model=BaseCVRead, status_code=201)
async def create_base_cv(
    body: BaseCVCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a new base CV.

    Automatically deactivates any previously active CV so only the latest
    one is used for analysis.
    """
    # Deactivate all existing active CVs for this user
    await db.execute(
        update(BaseCV)
        .where(BaseCV.user_id == user.id, BaseCV.is_active.is_(True))
        .values(is_active=False)
    )

    cv = BaseCV(user_id=user.id, content=body.content, is_active=True)
    db.add(cv)
    await db.commit()
    await db.refresh(cv)
    return cv


@router.put("/{cv_id}", response_model=BaseCVRead)
async def update_base_cv(
    cv_id: UUID,
    body: BaseCVUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the content of an existing base CV."""
    result = await db.execute(
        select(BaseCV).where(BaseCV.id == cv_id, BaseCV.user_id == user.id)
    )
    cv = result.scalar_one_or_none()
    if cv is None:
        raise HTTPException(status_code=404, detail="Base CV not found")
    cv.content = body.content
    await db.commit()
    await db.refresh(cv)
    return cv


@router.delete("/{cv_id}", status_code=204)
async def delete_base_cv(
    cv_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a base CV.

    If the CV is currently active, the most recently created remaining CV is
    promoted to active.  Deleting the user's only CV is not allowed.
    """
    result = await db.execute(
        select(BaseCV).where(BaseCV.id == cv_id, BaseCV.user_id == user.id)
    )
    cv = result.scalar_one_or_none()
    if cv is None:
        raise HTTPException(status_code=404, detail="Base CV not found")

    if cv.is_active:
        others = await db.execute(
            select(BaseCV)
            .where(BaseCV.user_id == user.id, BaseCV.id != cv_id)
            .order_by(BaseCV.created_at.desc())
        )
        remaining = others.scalars().all()
        if not remaining:
            raise HTTPException(
                status_code=400,
                detail="Cannot delete your only CV. Upload a new one first.",
            )
        # Promote most recent remaining CV
        remaining[0].is_active = True

    await db.delete(cv)
    await db.commit()
