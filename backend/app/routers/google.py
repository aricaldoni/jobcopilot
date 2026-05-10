"""Google OAuth and Drive integration endpoints."""

import logging
import os
import secrets
import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.google import ConnectUrl, GoogleStatus
from app.services.google import ensure_drive_setup

# Allow plain-HTTP redirect URIs in dev (Google OAuth rejects non-HTTPS otherwise)
if settings.debug:
    os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/google", tags=["google"])

SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/spreadsheets",
]

# In-memory state → (user_id, expires_at) map.
# Adequate for a single-instance dev server; replace with Redis for multi-instance.
_states: dict[str, tuple[str, float]] = {}
_STATE_TTL = 600  # seconds


def _flow() -> Flow:
    return Flow.from_client_config(
        {
            "web": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/connect", response_model=ConnectUrl)
async def google_connect(user: User = Depends(get_current_user)):
    """Return the Google OAuth URL. The frontend should redirect the user there."""
    state = secrets.token_urlsafe(32)
    _states[state] = (str(user.id), time.time() + _STATE_TTL)

    flow = _flow()
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="false",
        prompt="consent",  # always prompt so we receive a refresh_token
        state=state,
    )
    return ConnectUrl(url=auth_url)


@router.get("/callback")
async def google_callback(
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db),
):
    """Google OAuth callback. Exchanges the authorization code for tokens,
    creates the Drive folder + tracking sheet, and redirects to the frontend.
    """
    entry = _states.pop(state, None)
    if entry is None:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")
    user_id, expires_at = entry
    if time.time() > expires_at:
        raise HTTPException(status_code=400, detail="OAuth state expired")

    # Exchange code for tokens
    try:
        flow = _flow()
        flow.fetch_token(code=code)
        creds = flow.credentials
    except Exception as exc:
        logger.error("Google token exchange failed for user %s: %s", user_id, exc)
        return RedirectResponse(f"{settings.frontend_url}/settings?drive=error")

    if not creds.refresh_token:
        logger.warning("No refresh_token for user %s — user should revoke and reconnect", user_id)
        return RedirectResponse(f"{settings.frontend_url}/settings?drive=no_refresh_token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    user.google_refresh_token = creds.refresh_token
    await db.commit()

    try:
        folder_id, sheet_id = await ensure_drive_setup(creds.refresh_token)
        user.drive_folder_id = folder_id
        user.sheet_id = sheet_id
        await db.commit()
    except Exception as exc:
        logger.error("Drive setup failed for user %s: %s", user_id, exc)
        return RedirectResponse(f"{settings.frontend_url}/settings?drive=setup_error")

    logger.info("Google Drive connected for user %s (folder=%s)", user_id, folder_id)
    return RedirectResponse(f"{settings.frontend_url}/settings?drive=connected")


@router.get("/status", response_model=GoogleStatus)
async def google_status(user: User = Depends(get_current_user)):
    """Return the current user's Google Drive connection status."""
    return GoogleStatus(
        connected=bool(user.google_refresh_token),
        drive_folder_id=user.drive_folder_id,
        sheet_id=user.sheet_id,
    )


@router.delete("/connection", status_code=204)
async def google_disconnect(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Clear the user's Google Drive connection."""
    user.google_refresh_token = None
    user.drive_folder_id = None
    user.sheet_id = None
    await db.commit()
