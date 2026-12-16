import logging
import time
from starlette.background import BackgroundTask, BackgroundTasks
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app import database
from .models import ApiPerformanceLog

log = logging.getLogger("medassist.performance")


def _write_perf_log(method: str, path: str, status_code: int, duration_ms: float) -> None:
    try:
        with database.SessionLocal() as db:
            db.add(
                ApiPerformanceLog(
                    method=method[:10],
                    path=path[:255],
                    status_code=status_code,
                    duration_ms=duration_ms,
                    is_error=status_code >= 500,
                )
            )
            db.commit()
    except Exception as exc:
        log.debug("Failed to persist performance log: %s", exc)


class PerformanceLoggingMiddleware(BaseHTTPMiddleware):
    """Measures API response time and error rate for matched /api/* routes without blocking responses."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api") or path == "/api/health" or request.method == "OPTIONS":
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)

        route = request.scope.get("route")
        normalized_path = getattr(route, "path", None) or "UNMATCHED"

        task = BackgroundTask(
            _write_perf_log,
            request.method,
            normalized_path,
            response.status_code,
            duration_ms,
        )
        if response.background is None:
            response.background = task
        elif isinstance(response.background, BackgroundTasks):
            response.background.add_task(
                _write_perf_log,
                request.method,
                normalized_path,
                response.status_code,
                duration_ms,
            )
        else:
            tasks = BackgroundTasks()
            tasks.add_task(response.background)
            tasks.add_task(
                _write_perf_log,
                request.method,
                normalized_path,
                response.status_code,
                duration_ms,
            )
            response.background = tasks

        return response