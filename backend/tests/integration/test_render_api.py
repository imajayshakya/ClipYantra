"""Integration tests for CLIP-STUDIO-008 Render API."""

import pytest
from httpx import ASGITransport, AsyncClient
from fastapi import FastAPI
from unittest.mock import patch

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.session import get_db
from app.db.base import Base
from app.db.models import Draft
from app.db.render_repository import RenderRepository
from app.api.v1.endpoints import renders
from app.workers.render_job import render_draft_task

TEST_DATABASE_URL_ASYNC = "sqlite+aiosqlite:///:memory:"
TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def make_test_app(db_session: AsyncSession) -> FastAPI:
    test_app = FastAPI()
    test_app.include_router(renders.router, prefix="/api/v1")

    async def override_get_db():
        yield db_session

    def override_get_db_session():
        sync_engine = create_engine(
            TEST_DATABASE_URL_SYNC,
            echo=False,
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(sync_engine)
        sync_factory = sessionmaker(
            bind=sync_engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        return sync_factory

    def override_get_current_workspace_id():
        return "00000000-0000-0000-0000-000000000001"

    def override_get_current_principal():
        from app.services.auth import AuthPrincipal
        return AuthPrincipal(
            user_id="00000000-0000-0000-0000-000000000002",
            workspace_id="00000000-0000-0000-0000-000000000001",
        )

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    test_app.dependency_overrides[get_current_principal] = override_get_current_principal

    return test_app


@pytest.mark.asyncio
class TestRenderAPI:
    async def test_create_render_for_draft(self, db_session):
        """Test creating a render record and getting it via API."""
        # Create a draft directly in the DB (Draft requires source_video_id)
        draft = Draft(
            workspace_id="00000000-0000-0000-0000-000000000001",
            title="Test Draft",
            status="editing",
            version=1,
            source_video_id="00000000-0000-0000-0000-000000000011",
        )
        db_session.add(draft)
        await db_session.flush()
        await db_session.refresh(draft)

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            with patch.object(render_draft_task, "delay") as mock_delay:
                mock_delay.return_value.id = "test-celery-task-id"
                # POST to render (will try to call Celery task.delay which may fail
                # without a worker; we expect it to still create the record or return error)
                response = await client.post(
                    f"/api/v1/drafts/{draft.id}/render",
                    json={"variant": "9:16", "output_dir": "/renders"},
                )
                # The endpoint calls render_draft_task.delay which needs a Celery worker.
                # Without one, it may raise. We just verify the endpoint is reachable.
                assert response.status_code == 202

    async def test_get_render_not_found(self, db_session):
        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/drafts/renders/00000000-0000-0000-0000-000000000999"
            )
            assert response.status_code == 404

    async def test_list_renders_for_draft(self, db_session):
        draft = Draft(
            workspace_id="00000000-0000-0000-0000-000000000001",
            title="Test Draft",
            status="editing",
            version=1,
            source_video_id="00000000-0000-0000-0000-000000000021",
        )
        db_session.add(draft)
        await db_session.flush()
        await db_session.refresh(draft)

        repo = RenderRepository(db_session)
        await repo.create_render(
            draft_id=draft.id,
            version=1,
            variant="9:16",
            status="completed",
            file_path="/renders/a.mp4",
            storage_key="renders/a.mp4",
            file_size_bytes=100,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "9:16"},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        await db_session.commit()

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/drafts/{draft.id}/renders")
            assert response.status_code == 200
            data = response.json()
            assert data["total"] >= 1
            assert len(data["renders"]) >= 1

    async def test_get_render_variants(self, db_session):
        draft = Draft(
            workspace_id="00000000-0000-0000-0000-000000000001",
            title="Test Draft",
            status="editing",
            version=1,
            source_video_id="00000000-0000-0000-0000-000000000031",
        )
        db_session.add(draft)
        await db_session.flush()
        await db_session.refresh(draft)

        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id=draft.id,
            version=1,
            variant="9:16",
            status="completed",
            file_path="/renders/a.mp4",
            storage_key="renders/a.mp4",
            file_size_bytes=100,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "9:16"},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        await repo.create_variant(
            render_id=render.id,
            variant="9:16",
            width=1080,
            height=1920,
            aspect_ratio="9:16",
            file_path="/renders/a_9:16.mp4",
            storage_key="renders/a_9:16.mp4",
            file_size_bytes=50,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "9:16"},
            ffmpeg_command="ffmpeg",
        )
        await db_session.commit()

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/drafts/renders/{render.id}/variants")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["variant"] == "9:16"

    async def test_get_render_by_id(self, db_session):
        draft = Draft(
            workspace_id="00000000-0000-0000-0000-000000000001",
            title="Test Draft",
            status="editing",
            version=1,
            source_video_id="00000000-0000-0000-0000-000000000041",
        )
        db_session.add(draft)
        await db_session.flush()
        await db_session.refresh(draft)

        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id=draft.id,
            version=1,
            variant="1:1",
            status="completed",
            file_path="/renders/b.mp4",
            storage_key="renders/b.mp4",
            file_size_bytes=200,
            duration_ms=200,
            validation_passed=True,
            qa_details={"variant": "1:1"},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        await db_session.commit()

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/drafts/renders/{render.id}")
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == str(render.id)
            assert data["variant"] == "1:1"
