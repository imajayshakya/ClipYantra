"""ClipYantra FastAPI Application Factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.sources import create_sources_router
from app.api.v1.api import api_router
from app.db.source_repository import SourceRepository
from app.middleware.csrf import CSRFMiddleware
from app.middleware.rate_limiting import RateLimitingMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.health import set_database_probe
from app.core.config import Settings, get_settings
from app.middleware.metrics import MetricsMiddleware
from app.core.exceptions import (
    ClipYantraException,
    AuthError,
    auth_error_handler,
    clipyantra_exception_handler,
    pydantic_validation_exception_handler,
    validation_exception_handler,
    register_exception_handlers,
)
from app.core.logging import setup_logging
from app.db.session import close_db, init_db
from app.workers.backup_tasks import celery_app as backup_celery_app


def create_app(
    settings: Settings | None = None,
    database_probe: object | None = None,
    source_store: "SourceRepository | None" = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    if settings is None:
        settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Application lifespan manager."""
        # Startup
        setup_logging()
        await init_db()
        yield
        # Shutdown
        await close_db()

    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url=f"{settings.API_V1_STR}/docs",
        redoc_url=f"{settings.API_V1_STR}/redoc",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Security headers middleware (SEC-001)
    app.add_middleware(SecurityHeadersMiddleware)

    # Rate limiting middleware (SEC-001)
    app.add_middleware(RateLimitingMiddleware)

    # CSRF protection middleware (SEC-001)
    app.add_middleware(
        CSRFMiddleware,
        exempt_paths={
            "/health",
            "/api/v1/health",
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/security-audit/logs",
        },
    )

    # Metrics middleware (MON-001)
    app.add_middleware(MetricsMiddleware)

    # Exception handlers
    register_exception_handlers(app)

    # Include API router
    app.include_router(api_router, prefix=settings.API_V1_STR)

    # Include health router directly at /health for liveness/readiness
    app.include_router(health_router, prefix="/health", tags=["health"])

    # Include sources router with source_store (source_store can be None for 503 testing)
    app.include_router(create_sources_router(source_store))

    # Set database probe for health endpoints
    if database_probe is not None:
        set_database_probe(database_probe)

    # Health check endpoint (outside API prefix for load balancers)
    @app.get("/health", tags=["health"])
    async def health_check() -> JSONResponse:
        return JSONResponse(
            content={"status": "healthy", "service": settings.PROJECT_NAME},
            status_code=200,
        )

    return app


# Backup Celery beat schedule (BKP-001)
backup_celery_app.conf.beat_schedule.update({
    "run-scheduled-backups": {
        "task": "app.workers.backup_tasks.run_scheduled_backups",
        "schedule": 3600.0,  # every hour
    },
    "run-retention-pruning": {
        "task": "app.workers.backup_tasks.run_retention_pruning",
        "schedule": 86400.0,  # every day
    },
})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:create_app", factory=True, host="0.0.0.0", port=8000)
