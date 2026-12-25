"""Unit tests for CLIP-STUDIO-008 render repository."""

import pytest

from app.db.render_repository import RenderRepository
from app.db.models import Render, RenderVariant


class TestRenderRepository:
    @pytest.mark.asyncio
    async def test_create_and_get_render(self, db_session):
        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id="00000000-0000-0000-0000-000000000010",
            version=1,
            variant="9:16",
            status="completed",
            file_path="/renders/draft_1_9:16.mp4",
            storage_key="renders/draft_1_9:16.mp4",
            file_size_bytes=12345,
            duration_ms=10000,
            validation_passed=True,
            qa_details={"variant": "9:16", "checks": []},
            ffmpeg_command="ffmpeg -i in.mp4 out.mp4",
            error_message=None,
        )
        assert render.id is not None
        assert render.draft_id == "00000000-0000-0000-0000-000000000010"
        assert render.version == 1
        assert render.variant == "9:16"
        assert render.status == "completed"
        assert render.validation_passed is True

        fetched = await repo.get_render_by_id(render.id)
        assert fetched is not None
        assert fetched.id == render.id
        assert fetched.file_path == "/renders/draft_1_9:16.mp4"

    @pytest.mark.asyncio
    async def test_get_render_by_id_not_found(self, db_session):
        repo = RenderRepository(db_session)
        result = await repo.get_render_by_id("00000000-0000-0000-0000-000000000999")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_renders_for_draft_pagination(self, db_session):
        repo = RenderRepository(db_session)
        draft_id = "00000000-0000-0000-0000-000000000020"
        for i in range(5):
            await repo.create_render(
                draft_id=draft_id,
                version=1,
                variant="9:16",
                status="completed",
                file_path=f"/renders/v{i}.mp4",
                storage_key=f"renders/v{i}.mp4",
                file_size_bytes=1000,
                duration_ms=1000,
                validation_passed=True,
                qa_details={"variant": "9:16"},
                ffmpeg_command="ffmpeg",
                error_message=None,
            )

        all_renders = await repo.get_renders_for_draft(draft_id)
        assert len(all_renders) == 5

        page = await repo.get_renders_for_draft(draft_id, skip=2, limit=2)
        assert len(page) == 2

        count = await repo.count_renders_for_draft(draft_id)
        assert count == 5

    @pytest.mark.asyncio
    async def test_update_render(self, db_session):
        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id="00000000-0000-0000-0000-000000000030",
            version=1,
            variant="1:1",
            status="processing",
            file_path="/renders/a.mp4",
            storage_key="renders/a.mp4",
            file_size_bytes=0,
            duration_ms=0,
            validation_passed=False,
            qa_details={},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        updated = await repo.update_render(
            render.id, status="completed", validation_passed=True
        )
        assert updated is not None
        assert updated.status == "completed"
        assert updated.validation_passed is True

        not_updated = await repo.update_render("00000000-0000-0000-0000-000000000999", status="x")
        assert not_updated is None

    @pytest.mark.asyncio
    async def test_delete_render(self, db_session):
        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id="00000000-0000-0000-0000-000000000040",
            version=1,
            variant="16:9",
            status="completed",
            file_path="/renders/c.mp4",
            storage_key="renders/c.mp4",
            file_size_bytes=100,
            duration_ms=100,
            validation_passed=True,
            qa_details={},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        assert await repo.delete_render(render.id) is True
        assert await repo.get_render_by_id(render.id) is None
        assert await repo.delete_render(render.id) is False

    @pytest.mark.asyncio
    async def test_create_and_get_variant(self, db_session):
        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id="00000000-0000-0000-0000-000000000050",
            version=1,
            variant="9:16",
            status="completed",
            file_path="/renders/c.mp4",
            storage_key="renders/c.mp4",
            file_size_bytes=100,
            duration_ms=100,
            validation_passed=True,
            qa_details={},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        variant = await repo.create_variant(
            render_id=render.id,
            variant="9:16",
            width=1080,
            height=1920,
            aspect_ratio="9:16",
            file_path="/renders/c_9:16.mp4",
            storage_key="renders/c_9:16.mp4",
            file_size_bytes=50,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "9:16"},
            ffmpeg_command="ffmpeg",
        )
        assert variant.id is not None
        assert variant.render_id == render.id
        assert variant.width == 1080
        assert variant.height == 1920

        fetched = await repo.get_variant_by_id(variant.id)
        assert fetched is not None
        assert fetched.id == variant.id

    @pytest.mark.asyncio
    async def test_get_variants_for_render(self, db_session):
        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id="00000000-0000-0000-0000-000000000060",
            version=1,
            variant="9:16",
            status="completed",
            file_path="/renders/c.mp4",
            storage_key="renders/c.mp4",
            file_size_bytes=100,
            duration_ms=100,
            validation_passed=True,
            qa_details={},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        await repo.create_variant(
            render_id=render.id,
            variant="1:1",
            width=1080,
            height=1080,
            aspect_ratio="1:1",
            file_path="/renders/c_1:1.mp4",
            storage_key="renders/c_1:1.mp4",
            file_size_bytes=50,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "1:1"},
            ffmpeg_command="ffmpeg",
        )
        await repo.create_variant(
            render_id=render.id,
            variant="16:9",
            width=1920,
            height=1080,
            aspect_ratio="16:9",
            file_path="/renders/c_16:9.mp4",
            storage_key="renders/c_16:9.mp4",
            file_size_bytes=50,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "16:9"},
            ffmpeg_command="ffmpeg",
        )

        variants = await repo.get_variants_for_render(render.id)
        assert len(variants) == 2
        variants_by_name = {v.variant: v for v in variants}
        assert "1:1" in variants_by_name
        assert "16:9" in variants_by_name

    @pytest.mark.asyncio
    async def test_update_variant(self, db_session):
        repo = RenderRepository(db_session)
        render = await repo.create_render(
            draft_id="00000000-0000-0000-0000-000000000070",
            version=1,
            variant="9:16",
            status="completed",
            file_path="/renders/c.mp4",
            storage_key="renders/c.mp4",
            file_size_bytes=100,
            duration_ms=100,
            validation_passed=True,
            qa_details={},
            ffmpeg_command="ffmpeg",
            error_message=None,
        )
        variant = await repo.create_variant(
            render_id=render.id,
            variant="9:16",
            width=1080,
            height=1920,
            aspect_ratio="9:16",
            file_path="/renders/c_9:16.mp4",
            storage_key="renders/c_9:16.mp4",
            file_size_bytes=50,
            duration_ms=100,
            validation_passed=True,
            qa_details={"variant": "9:16"},
            ffmpeg_command="ffmpeg",
        )
        updated = await repo.update_variant(
            variant.id, width=1920, height=1080, aspect_ratio="16:9"
        )
        assert updated is not None
        assert updated.width == 1920
        assert updated.height == 1080

        not_updated = await repo.update_variant(
            "00000000-0000-0000-0000-000000000999", width=1
        )
        assert not_updated is None
