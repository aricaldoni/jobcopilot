"""Supabase JWT verification using ES256 and JWKS."""

import logging

import httpx
from fastapi import HTTPException
from jose import JWTError, jwt

from app.config import settings

logger = logging.getLogger(__name__)

_jwks_cache: dict | None = None


async def get_jwks() -> dict:
    """Fetch and cache Supabase public keys from the JWKS endpoint."""
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache

    url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("Failed to fetch Supabase JWKS: %s", exc)
            raise HTTPException(status_code=503, detail="Auth service unavailable")

    _jwks_cache = response.json()
    return _jwks_cache


async def decode_supabase_jwt(token: str) -> dict:
    """Verify an ES256 Supabase JWT and return the decoded payload.

    Raises HTTPException(401) on any verification failure.
    """
    try:
        unverified_header = jwt.get_unverified_header(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token header")

    kid = unverified_header.get("kid")
    alg = unverified_header.get("alg", "")

    if alg != "ES256":
        raise HTTPException(status_code=401, detail="Unsupported token algorithm")

    jwks = await get_jwks()
    matching_key = next(
        (k for k in jwks.get("keys", []) if k.get("kid") == kid),
        None,
    )
    if matching_key is None:
        # Key not in cache — could be a rotation; bust cache and retry once
        global _jwks_cache
        _jwks_cache = None
        jwks = await get_jwks()
        matching_key = next(
            (k for k in jwks.get("keys", []) if k.get("kid") == kid),
            None,
        )
    if matching_key is None:
        raise HTTPException(status_code=401, detail="Token signing key not found")

    try:
        payload = jwt.decode(token, matching_key, algorithms=["ES256"])
    except JWTError as exc:
        logger.warning("JWT verification failed: %s", exc)
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return payload
