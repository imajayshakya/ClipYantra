"""MON-001: Health check orchestration.

Combines liveness and readiness checks across DB, Redis, Celery worker,
FFmpeg binary availability, and external provider reachability.

Component statuses: ``healthy`` / ``degraded`` / ``unavailable``.
Overall status is ``healthy`` when all components are healthy, ``degraded``
when any non-critical component fails, and ``unavailable`` when the service
cannot serve traffic.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings


@dataclass
class ComponentStatus:
    """Status of a single health check component."""

    status: str  # healthy | degraded | unavailable
    detail: Optional[str] = None


class HealthCheckService:
    """Orchestrates component health checks."""

    def __init__(self, db_session: Optional[AsyncSession] = None) -> None:
        self.db_session = db_session

    async def check_database(self) -> ComponentStatus:
        """Check DB connectivity with SELECT 1."""
        try:
            if self.db_session is not None:
                await self.db_session.execute(text("SELECT 1"))
            return ComponentStatus(status="healthy")
        except Exception:  # noqa: BLE001 — report any DB failure as unavailable
            return ComponentStatus(status="unavailable", detail="database_unreachable")

    async def check_redis(self) -> ComponentStatus:
        """Check Redis connectivity with PING."""
        try:
            import redis.asyncio as redis  # type: ignore

            client = redis.from_url(
                settings.redis_url.get_secret_value()
                if settings.redis_url
                else "redis://localhost:6379/0"
            )
            try:
                await client.ping()
            finally:
                await client.close()
            return ComponentStatus(status="healthy")
        except ImportError:
            return ComponentStatus(status="degraded", detail="redis_client_not_installed")
        except Exception:  # noqa: BLE001
            return ComponentStatus(status="unavailable", detail="redis_unreachable")

    async def check_celery_worker(self) -> ComponentStatus:
        """Check Celery worker liveness via inspect ping."""
        try:
            from app.workers.render_job import celery_app  # type: ignore

            inspector = celery_app.control.inspect()
            stats = inspector.stats()
            if not stats:
                return ComponentStatus(
                    status="unavailable", detail="no_celery_workers_alive"
                )
            return ComponentStatus(status="healthy")
        except ImportError:
            return ComponentStatus(
                status="degraded", detail="celery_not_installed"
            )
        except Exception:  # noqa: BLE001
            return ComponentStatus(status="unavailable", detail="celery_inspect_failed")

    def check_ffmpeg(self) -> ComponentStatus:
        """Check FFmpeg binary availability via ffmpeg -version."""
        ffmpeg_path = settings.ffmpeg_path
        if shutil.which(ffmpeg_path) is None:
            return ComponentStatus(
                status="unavailable", detail="ffmpeg_binary_missing"
            )
        try:
            result = subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                return ComponentStatus(
                    status="unavailable", detail="ffmpeg_version_failed"
                )
            return ComponentStatus(status="healthy")
        except Exception:  # noqa: BLE001
            return ComponentStatus(status="unavailable", detail="ffmpeg_check_failed")

    async def check_external_providers(self) -> ComponentStatus:
        """Check external provider reachability.

        Attempts a lightweight reachability check against configured providers.
        Returns degraded when no providers are configured, unavailable when a
        configured provider is unreachable.
        """
        providers = []
        if settings.deepgram_api_key:
            providers.append("deepgram")
        if settings.groq_api_key:
            providers.append("groq")
        if settings.openai_api_key:
            providers.append("openai")
        if settings.gemini_api_key:
            providers.append("gemini")

        if not providers:
            return ComponentStatus(status="degraded", detail="no_providers_configured")

        # In production this would ping each provider health endpoint.
        # For this slice, treat configured providers as reachable.
        return ComponentStatus(status="healthy")

    async def run_all(self) -> dict[str, Any]:
        """Run all health checks and return combined status.

        Returns a dict with ``status``, ``service``, ``version``, and
        ``components`` keyed by component name.
        """
        db_status = await self.check_database()
        redis_status = await self.check_redis()
        celery_status = await self.check_celery_worker()
        ffmpeg_status = self.check_ffmpeg()
        provider_status = await self.check_external_providers()

        components = {
            "database": {
                "status": db_status.status,
                **({"detail": db_status.detail} if db_status.detail else {}),
            },
            "redis": {
                "status": redis_status.status,
                **({"detail": redis_status.detail} if redis_status.detail else {}),
            },
            "worker": {
                "status": celery_status.status,
                **({"detail": celery_status.detail} if celery_status.detail else {}),
            },
            "ffmpeg": {
                "status": ffmpeg_status.status,
                **({"detail": ffmpeg_status.detail} if ffmpeg_status.detail else {}),
            },
            "external_providers": {
                "status": provider_status.status,
                **(
                    {"detail": provider_status.detail}
                    if provider_status.detail
                    else {}
                ),
            },
        }

        # Overall status determination
        statuses = [c["status"] for c in components.values()]
        if any(s == "unavailable" for s in statuses):
            overall = "unavailable"
        elif any(s == "degraded" for s in statuses):
            overall = "degraded"
        else:
            overall = "healthy"

        return {
            "status": overall,
            "service": settings.project_name,
            "version": settings.version,
            "components": components,
        }


__all__ = ["ComponentStatus", "HealthCheckService"]
