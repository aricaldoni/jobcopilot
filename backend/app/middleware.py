"""Request logging and exception handling middleware."""

import time
import logging
import traceback
from uuid import uuid4

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger("jobcopilot")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs every request with method, path, status, and duration."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = str(uuid4())[:8]
        start = time.perf_counter()

        # Attach request_id so downstream code can reference it
        request.state.request_id = request_id

        response: Response | None = None
        try:
            response = await call_next(request)
        except Exception:
            # Let the global handler deal with it; log the failure here
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error(
                "[%s] %s %s → 500 (unhandled) %.0fms",
                request_id,
                request.method,
                request.url.path,
                duration_ms,
            )
            raise
        else:
            duration_ms = (time.perf_counter() - start) * 1000
            log_fn = logger.warning if response.status_code >= 400 else logger.info
            log_fn(
                "[%s] %s %s → %d %.0fms",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
            response.headers["X-Request-Id"] = request_id
            return response


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions. Returns structured JSON, never a traceback."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(
        "[%s] Unhandled exception on %s %s:\n%s",
        request_id,
        request.method,
        request.url.path,
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "detail": "An unexpected error occurred. Please try again later.",
            "request_id": request_id,
        },
    )
