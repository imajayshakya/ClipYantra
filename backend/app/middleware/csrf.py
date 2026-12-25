"""SEC-001: CSRF protection middleware.

Validates state-changing requests (POST, PUT, PATCH, DELETE) by checking
a CSRF token submitted via header against the session cookie value.
Safe methods (GET, HEAD, OPTIONS) are not validated.
"""

import secrets
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# Methods that require CSRF validation
STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

CSRF_HEADER_NAME = "X-CSRF-Token"
CSRF_COOKIE_NAME = "csrf_token"
CSRF_TOKEN_LENGTH = 32


class CSRFMiddleware(BaseHTTPMiddleware):
    """CSRF protection middleware for state-changing requests."""

    def __init__(
        self,
        app: Callable,
        *,
        exempt_paths: set[str] | None = None,
        cookie_name: str = CSRF_COOKIE_NAME,
        header_name: str = CSRF_HEADER_NAME,
        token_length: int = CSRF_TOKEN_LENGTH,
    ) -> None:
        super().__init__(app)
        self.exempt_paths = exempt_paths or set()
        self.cookie_name = cookie_name
        self.header_name = header_name
        self.token_length = token_length

    def _generate_token(self) -> str:
        return secrets.token_urlsafe(self.token_length)

    def _get_cookie_token(self, request: Request) -> str | None:
        return request.cookies.get(self.cookie_name)

    def _get_header_token(self, request: Request) -> str | None:
        return request.headers.get(self.header_name)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path

        # Skip CSRF for exempt paths
        if path in self.exempt_paths:
            return await call_next(request)

        # Only validate state-changing methods
        if request.method not in STATE_CHANGING_METHODS:
            response = await call_next(request)
            # Set CSRF cookie on safe responses if not present
            if request.method in {"GET", "HEAD"} and self.cookie_name not in request.cookies:
                response.set_cookie(
                    key=self.cookie_name,
                    value=self._generate_token(),
                    httponly=True,
                    secure=False,  # Set True behind HTTPS
                    samesite="lax",
                    path="/",
                )
            return response

        # Validate CSRF token for state-changing requests
        cookie_token = self._get_cookie_token(request)
        header_token = self._get_header_token(request)

        if not cookie_token or not header_token:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "CSRF_TOKEN_MISSING",
                        "message": "CSRF token is required for state-changing requests.",
                    }
                },
            )

        if not self._tokens_match(cookie_token, header_token):
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "CSRF_TOKEN_INVALID",
                        "message": "CSRF token validation failed.",
                    }
                },
            )

        return await call_next(request)

    @staticmethod
    def _tokens_match(cookie_token: str, header_token: str) -> bool:
        """Constant-time comparison of CSRF tokens."""
        if len(cookie_token) != len(header_token):
            return False
        result = 0
        for a, b in zip(cookie_token, header_token):
            result |= ord(a) ^ ord(b)
        return result == 0
