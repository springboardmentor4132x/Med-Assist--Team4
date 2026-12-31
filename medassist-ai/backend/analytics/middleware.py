import logging
import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app import database
from .models import ApiPerformanceLog

log = logging.getLogger("medassist.performance")


class PerformanceLoggingMiddleware(BaseHTTPMiddleware):
    """Measures API response time and error rate for /api/* routes."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api") or request.method == "OPTIONS":
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            route = request.scope.get("route")
            normalized_path = getattr(route, "path", path)
            try:
                with database.SessionLocal() as db:
                    db.add(
                        ApiPerformanceLog(
                            method=request.method,
                            path=normalized_path[:255],
                            status_code=status_code,
                            duration_ms=duration_ms,
                            is_error=status_code >= 500,
                        )
                    )
                    db.commit()
            except Exception as exc:
                log.debug("Failed to persist performance log: %s", exc)
