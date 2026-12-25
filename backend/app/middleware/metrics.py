"""MON-001: Metrics middleware.

Records HTTP request count and duration as Prometheus metrics for all requests
except exempt paths (health/metrics).
"""

from __future__ import annotations

import time
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.services.metrics import metrics_registry

EXEMPT_PATHS = {"/metrics", "/health", "/api/v1/health", "/docs", "/openapi.json"}


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware that records HTTP request metrics."""

    def __init__(self, app: Callable) -> None:
        super().__init__(app)

    def _is_exempt(self, path: str) -> bool:
        return path in EXEMPT_PATHS or path.startswith("/docs") or path.startswith("/openapi")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if self._is_exempt(path):
            return await call_next(request)

        start = time.perf_counter()
        try:
            response = await call_next(request)
            return response
        finally:
            duration = time.perf_counter() - start
            status = str(getattr(response, "status_code", 0))
            metrics_registry.increment_request(
                method=request.method,
                endpoint=path,
                status=status,
                workspace="",
            )
            metrics_registry.observe_request_duration(
                method=request.method,
                endpoint=path,
                seconds=duration,
            )


__all__ = ["MetricsMiddleware", "EXEMPT_PATHS"]
