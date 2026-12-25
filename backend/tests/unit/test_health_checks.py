"""MON-001 unit tests: HealthCheckService component checks."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.health_check import ComponentStatus, HealthCheckService


class FakeRedis:
    async def ping(self):
        return True

    async def close(self):
        return None


class TestHealthCheckService:
    def test_component_status_creation(self):
        status = ComponentStatus(status="healthy", detail="ok")
        assert status.status == "healthy"
        assert status.detail == "ok"

    @pytest.mark.asyncio
    async def test_check_database_healthy(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        service = HealthCheckService(db_session=session)
        result = await service.check_database()
        assert result.status == "healthy"

    @pytest.mark.asyncio
    async def test_check_database_unavailable(self):
        session = AsyncMock()
        session.execute = AsyncMock(side_effect=Exception("conn failed"))
        service = HealthCheckService(db_session=session)
        result = await service.check_database()
        assert result.status == "unavailable"
        assert result.detail == "database_unreachable"

    @pytest.mark.asyncio
    async def test_check_redis_healthy(self):
        service = HealthCheckService()
        with patch(
            "redis.asyncio.from_url", return_value=FakeRedis()
        ):
            result = await service.check_redis()
        assert result.status == "healthy"

    @pytest.mark.asyncio
    async def test_check_redis_unavailable(self):
        service = HealthCheckService()

        async def boom(*args, **kwargs):
            raise Exception("redis down")

        with patch("redis.asyncio.from_url", side_effect=boom):
            result = await service.check_redis()
        assert result.status == "unavailable"
        assert result.detail == "redis_unreachable"

    @pytest.mark.asyncio
    async def test_check_redis_not_installed(self):
        service = HealthCheckService()
        with patch.dict("sys.modules", {"redis.asyncio": None}):
            with patch("builtins.__import__", side_effect=ImportError("No module named 'redis'")):
                result = await service.check_redis()
        assert result.status == "degraded"
        assert result.detail == "redis_client_not_installed"

    def test_check_ffmpeg_healthy(self):
        service = HealthCheckService()
        with patch("shutil.which", return_value="/usr/bin/ffmpeg"):
            with patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="ffmpeg version 6.0"),
            ):
                result = service.check_ffmpeg()
        assert result.status == "healthy"

    def test_check_ffmpeg_missing(self):
        service = HealthCheckService()
        with patch("shutil.which", return_value=None):
            result = service.check_ffmpeg()
        assert result.status == "unavailable"
        assert result.detail == "ffmpeg_binary_missing"

    @pytest.mark.asyncio
    async def test_check_celery_worker_healthy(self):
        service = HealthCheckService()
        fake_inspector = MagicMock()
        fake_inspector.stats.return_value = {"worker1": {"pool": {"max-concurrency": 4}}}
        with patch("app.workers.render_job.celery_app.control.inspect", return_value=fake_inspector):
            result = await service.check_celery_worker()
        assert result.status == "healthy"

    @pytest.mark.asyncio
    async def test_check_celery_worker_unavailable(self):
        service = HealthCheckService()
        fake_inspector = MagicMock()
        fake_inspector.stats.return_value = {}
        with patch("app.workers.render_job.celery_app.control.inspect", return_value=fake_inspector):
            result = await service.check_celery_worker()
        assert result.status == "unavailable"
        assert result.detail == "no_celery_workers_alive"

    @pytest.mark.asyncio
    async def test_check_celery_worker_not_installed(self):
        service = HealthCheckService()
        with patch.dict("sys.modules", {}, clear=True):
            with patch(
                "builtins.__import__", side_effect=ImportError("No module named 'celery'")
            ):
                result = await service.check_celery_worker()
        assert result.status == "unavailable"
        assert result.detail == "celery_inspect_failed"

    @pytest.mark.asyncio
    async def test_check_external_providers_configured(self):
        service = HealthCheckService()
        import app.core.config as cfg
        orig_deepgram = cfg.settings.deepgram_api_key
        orig_groq = cfg.settings.groq_api_key
        cfg.settings.deepgram_api_key = "sk-123"
        cfg.settings.groq_api_key = None
        try:
            result = await service.check_external_providers()
        finally:
            cfg.settings.deepgram_api_key = orig_deepgram
            cfg.settings.groq_api_key = orig_groq
        assert result.status == "healthy"

    @pytest.mark.asyncio
    async def test_check_external_providers_none_configured(self):
        service = HealthCheckService()
        import app.core.config as cfg
        keys = ["deepgram_api_key", "groq_api_key", "openai_api_key", "gemini_api_key"]
        origs = {k: getattr(cfg.settings, k) for k in keys}
        try:
            for k in keys:
                setattr(cfg.settings, k, None)
            result = await service.check_external_providers()
        finally:
            for k, v in origs.items():
                setattr(cfg.settings, k, v)
        assert result.status == "degraded"
        assert result.detail == "no_providers_configured"

    @pytest.mark.asyncio
    async def test_run_all_healthy(self):
        service = HealthCheckService()
        service.check_database = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        service.check_redis = AsyncMock(return_value=ComponentStatus(status="healthy"))
        service.check_celery_worker = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        service.check_ffmpeg = lambda: ComponentStatus(status="healthy")
        service.check_external_providers = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        result = await service.run_all()
        assert result["status"] == "healthy"
        assert set(result["components"].keys()) == {
            "database",
            "redis",
            "worker",
            "ffmpeg",
            "external_providers",
        }

    @pytest.mark.asyncio
    async def test_run_all_degraded(self):
        service = HealthCheckService()
        service.check_database = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        service.check_redis = AsyncMock(
            return_value=ComponentStatus(status="degraded", detail="redis slow")
        )
        service.check_celery_worker = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        service.check_ffmpeg = lambda: ComponentStatus(status="healthy")
        service.check_external_providers = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        result = await service.run_all()
        assert result["status"] == "degraded"

    @pytest.mark.asyncio
    async def test_run_all_unavailable(self):
        service = HealthCheckService()
        service.check_database = AsyncMock(
            return_value=ComponentStatus(status="unavailable", detail="database_unreachable")
        )
        service.check_redis = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        service.check_celery_worker = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        service.check_ffmpeg = lambda: ComponentStatus(status="healthy")
        service.check_external_providers = AsyncMock(
            return_value=ComponentStatus(status="healthy")
        )
        result = await service.run_all()
        assert result["status"] == "unavailable"


__all__ = ["TestHealthCheckService"]
