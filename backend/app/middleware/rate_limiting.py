"""SEC-001: Rate limiting middleware.

Per-workspace + per-IP token bucket rate limiting with configurable limits.
Returns HTTP 429 with Retry-After header when limit is exceeded.
Health check endpoints are not rate limited.
"""

import time
from collections import defaultdict
from threading import Lock
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class TokenBucket:
    """Token bucket rate limiter for a single key."""

    def __init__(self, capacity: int, refill_rate: float) -> None:
        self.capacity = capacity
        self.refill_rate = refill_rate  # tokens per second
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()
        self._lock = Lock()

    def consume(self, tokens: int = 1) -> tuple[bool, float]:
        """Attempt to consume tokens.

        Returns (allowed, retry_after_seconds).
        """
        with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            self.last_refill = now
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)

            if self.tokens >= tokens:
                self.tokens -= tokens
                return True, 0.0

            needed = tokens - self.tokens
            retry_after = needed / self.refill_rate if self.refill_rate > 0 else 0.0
            return False, retry_after


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """Middleware enforcing per-workspace and per-IP rate limits."""

    # Endpoints excluded from rate limiting
    EXEMPT_PATHS = {"/health", "/api/v1/health"}

    def __init__(
        self,
        app: Callable,
        *,
        workspace_capacity: int = 100,
        workspace_refill_rate: float = 10.0,
        ip_capacity: int = 50,
        ip_refill_rate: float = 5.0,
    ) -> None:
        super().__init__(app)
        self.workspace_buckets: dict[str, TokenBucket] = defaultdict(
            lambda: TokenBucket(workspace_capacity, workspace_refill_rate)
        )
        self.ip_buckets: dict[str, TokenBucket] = defaultdict(
            lambda: TokenBucket(ip_capacity, ip_refill_rate)
        )
        self.workspace_capacity = workspace_capacity
        self.workspace_refill_rate = workspace_refill_rate
        self.ip_capacity = ip_capacity
        self.ip_refill_rate = ip_refill_rate

    def _is_exempt(self, path: str) -> bool:
        return path in self.EXEMPT_PATHS or path.startswith("/docs") or path.startswith("/openapi")

    def _get_workspace_id(self, request: Request) -> str:
        """Extract workspace ID from request headers or query."""
        workspace_id = request.headers.get("X-Workspace-ID")
        if workspace_id:
            return workspace_id
        # Fallback to IP-based key when no workspace header
        client = request.client
        return f"ip:{client.host}" if client else "unknown"

    def _get_client_ip(self, request: Request) -> str:
        client = request.client
        return client.host if client else "unknown"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path

        if self._is_exempt(path):
            return await call_next(request)

        workspace_id = self._get_workspace_id(request)
        client_ip = self._get_client_ip(request)

        workspace_bucket = self.workspace_buckets[workspace_id]
        ip_bucket = self.ip_buckets[client_ip]

        workspace_allowed, workspace_retry = workspace_bucket.consume(1)
        ip_allowed, ip_retry = ip_bucket.consume(1)

        if not workspace_allowed or not ip_allowed:
            retry_after = max(workspace_retry, ip_retry)
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please try again later.",
                        "retry_after": int(retry_after) + 1 if retry_after > 0 else 1,
                    }
                },
                headers={"Retry-After": str(max(1, int(retry_after) + 1))},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Workspace-Remaining"] = str(
            int(workspace_bucket.tokens)
        )
        response.headers["X-RateLimit-IP-Remaining"] = str(int(ip_bucket.tokens))
        return response
