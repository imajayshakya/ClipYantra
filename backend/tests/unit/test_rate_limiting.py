"""SEC-001 unit tests: rate limiting middleware (token bucket, 429 responses)."""

import time

import pytest

from app.middleware.rate_limiting import RateLimitingMiddleware, TokenBucket


class TestTokenBucket:
    def test_consume_within_capacity(self):
        bucket = TokenBucket(capacity=5, refill_rate=10.0)
        for _ in range(5):
            allowed, _ = bucket.consume(1)
            assert allowed is True

    def test_consume_exceeds_capacity(self):
        bucket = TokenBucket(capacity=2, refill_rate=1.0)
        assert bucket.consume(1)[0] is True
        assert bucket.consume(1)[0] is True
        allowed, retry_after = bucket.consume(1)
        assert allowed is False
        assert retry_after > 0

    def test_refill_restores_tokens(self):
        bucket = TokenBucket(capacity=1, refill_rate=10.0)
        assert bucket.consume(1)[0] is True
        assert bucket.consume(1)[0] is False
        # Wait for refill
        time.sleep(0.2)
        allowed, _ = bucket.consume(1)
        assert allowed is True

    def test_retry_after_positive_when_exhausted(self):
        bucket = TokenBucket(capacity=1, refill_rate=2.0)
        bucket.consume(1)
        allowed, retry_after = bucket.consume(1)
        assert allowed is False
        assert retry_after > 0


class TestRateLimitingMiddlewareConfig:
    def test_default_config_values(self):
        mw = RateLimitingMiddleware(app=None)
        assert mw.workspace_capacity == 100
        assert mw.workspace_refill_rate == 10.0
        assert mw.ip_capacity == 50
        assert mw.ip_refill_rate == 5.0

    def test_custom_config_values(self):
        mw = RateLimitingMiddleware(
            app=None,
            workspace_capacity=10,
            workspace_refill_rate=1.0,
            ip_capacity=5,
            ip_refill_rate=0.5,
        )
        assert mw.workspace_capacity == 10
        assert mw.workspace_refill_rate == 1.0
        assert mw.ip_capacity == 5
        assert mw.ip_refill_rate == 0.5

    def test_exempt_paths(self):
        mw = RateLimitingMiddleware(app=None)
        assert "/health" in mw.EXEMPT_PATHS
        assert "/api/v1/health" in mw.EXEMPT_PATHS
