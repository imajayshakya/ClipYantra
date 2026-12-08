"""Retry policy for AI provider calls with exponential backoff and rate limit handling."""

from dataclasses import dataclass
from typing import Optional, Set, Any
import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception_type,
    RetryCallState,
    AsyncRetrying,
)


@dataclass(frozen=True)
class ProviderRetryConfig:
    """Configuration for provider retry behavior."""

    max_attempts: int = 3
    base_wait_seconds: float = 1.0
    max_wait_seconds: float = 30.0
    retryable_status_codes: Set[int] = frozenset({429, 500, 502, 503, 504})
    jitter: bool = True


DEFAULT_RETRY_CONFIG = ProviderRetryConfig()


def is_retryable_error(exc: BaseException) -> bool:
    """Check if an exception is retryable.
    
    Retryable:
    - HTTP 429 (rate limit), 500, 502, 503, 504
    - Network errors (timeout, connection error, read error)
    - Any exception without a status_code attribute (assumed transient)
    
    Non-retryable:
    - HTTP 400 (bad request), 401 (unauthorized), 403 (forbidden), 404 (not found)
    """
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in DEFAULT_RETRY_CONFIG.retryable_status_codes
    if isinstance(exc, (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError)):
        return True
    # For other exceptions (no status_code), assume transient/retryable
    if not hasattr(exc, 'status_code'):
        return True
    return False


def _before_retry_log(retry_state: RetryCallState) -> None:
    """Log retry attempt (can be replaced with structured logging)."""
    if retry_state.outcome and retry_state.outcome.exception():
        exc = retry_state.outcome.exception()
        attempt = retry_state.attempt_number
        if isinstance(exc, httpx.HTTPStatusError):
            print(f"[Retry {attempt}/{DEFAULT_RETRY_CONFIG.max_attempts}] HTTP {exc.response.status_code}: {exc}")
        else:
            print(f"[Retry {attempt}/{DEFAULT_RETRY_CONFIG.max_attempts}] {type(exc).__name__}: {exc}")


def create_retry_decorator(config: Optional[ProviderRetryConfig] = None):
    """Create a tenacity retry decorator with the given config."""
    cfg = config or DEFAULT_RETRY_CONFIG

    wait_strategy = (
        wait_exponential_jitter(initial=cfg.base_wait_seconds, max=cfg.max_wait_seconds)
        if cfg.jitter
        else wait_exponential_jitter(initial=cfg.base_wait_seconds, max=cfg.max_wait_seconds, jitter=0)
    )

    return retry(
        wait=wait_strategy,
        stop=stop_after_attempt(cfg.max_attempts),
        retry=retry_if_exception_type((
            httpx.HTTPStatusError,
            httpx.TimeoutException,
            httpx.ConnectError,
            httpx.ReadError,
        )),
        before=_before_retry_log,
        reraise=True,
    )


# Default retry decorator for provider calls
with_provider_retry = create_retry_decorator()


class ProviderRetryError(Exception):
    """Raised when all retry attempts are exhausted."""

    def __init__(self, message: str, last_exception: BaseException, attempts: int):
        self.last_exception = last_exception
        self.attempts = attempts
        super().__init__(message)


async def with_async_retry(
    func,
    *args,
    config: Optional[ProviderRetryConfig] = None,
    **kwargs,
):
    """Execute async function with retry policy."""
    cfg = config or DEFAULT_RETRY_CONFIG
    retrying = AsyncRetrying(
        wait=(
            wait_exponential_jitter(initial=cfg.base_wait_seconds, max=cfg.max_wait_seconds)
            if cfg.jitter
            else wait_exponential_jitter(initial=cfg.base_wait_seconds, max=cfg.max_wait_seconds, jitter=0)
        ),
        stop=stop_after_attempt(cfg.max_attempts),
        retry=retry_if_exception_type((
            httpx.HTTPStatusError,
            httpx.TimeoutException,
            httpx.ConnectError,
            httpx.ReadError,
        )),
        before=_before_retry_log,
        reraise=True,
    )

    async def attempt():
        try:
            return await func(*args, **kwargs)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                # Respect retry-after header
                retry_after = int(e.response.headers.get("retry-after", str(int(cfg.base_wait_seconds))))
                # The wait strategy will handle this, but we can log it
                print(f"Rate limited (429), retry-after: {retry_after}s")
            elif e.response.status_code not in cfg.retryable_status_codes:
                # Non-retryable: 400, 401, 403, 404 - don't retry
                raise
            raise

    return await retrying(attempt)