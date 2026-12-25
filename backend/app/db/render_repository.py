"""CLIP-STUDIO-008: Render Repository Implementation."""

from abc import ABC
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Render, RenderVariant


class RenderRepositoryBase(ABC):
    """Base interface for render repository."""

    async def create_render(self, **kwargs: Any) -> Render:
        """Create a new render record."""
        raise NotImplementedError

    async def get_render_by_id(self, render_id: UUID) -> Render | None:
        """Get render by ID."""
        raise NotImplementedError

    async def get_renders_for_draft(
        self,
        draft_id: UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Render]:
        """List renders for a draft."""
        raise NotImplementedError

    async def count_renders_for_draft(self, draft_id: UUID) -> int:
        """Count renders for a draft."""
        raise NotImplementedError

    async def update_render(self, render_id: UUID, **kwargs: Any) -> Render | None:
        """Update render fields by ID."""
        raise NotImplementedError

    async def delete_render(self, render_id: UUID) -> bool:
        """Delete render by ID."""
        raise NotImplementedError

    # Variant methods
    async def create_variant(self, **kwargs: Any) -> RenderVariant:
        """Create a new render variant."""
        raise NotImplementedError

    async def get_variant_by_id(self, variant_id: UUID) -> RenderVariant | None:
        """Get variant by ID."""
        raise NotImplementedError

    async def get_variants_for_render(
        self,
        render_id: UUID,
    ) -> list[RenderVariant]:
        """List variants for a render."""
        raise NotImplementedError

    async def update_variant(self, variant_id: UUID, **kwargs: Any) -> RenderVariant | None:
        """Update variant fields by ID."""
        raise NotImplementedError


class RenderRepository(RenderRepositoryBase):
    """SQLAlchemy async implementation of RenderRepositoryBase."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_render(self, **kwargs: Any) -> Render:
        render = Render(**kwargs)
        self.session.add(render)
        await self.session.flush()
        # Eagerly load variants to avoid MissingGreenlet during Pydantic serialization
        result = await self.session.execute(
            select(Render)
            .options(selectinload(Render.variants))
            .where(Render.id == render.id)
        )
        return result.scalar_one()

    async def get_render_by_id(self, render_id: UUID) -> Render | None:
        result = await self.session.execute(
            select(Render)
            .options(selectinload(Render.variants))
            .where(Render.id == str(render_id))
        )
        return result.scalar_one_or_none()

    async def get_renders_for_draft(
        self,
        draft_id: UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Render]:
        result = await self.session.execute(
            select(Render)
            .options(selectinload(Render.variants))
            .where(Render.draft_id == str(draft_id))
            .order_by(Render.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_renders_for_draft(self, draft_id: UUID) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Render).where(Render.draft_id == str(draft_id))
        )
        return int(result.scalar_one())

    async def update_render(self, render_id: UUID, **kwargs: Any) -> Render | None:
        render = await self.get_render_by_id(render_id)
        if not render:
            return None
        for key, value in kwargs.items():
            setattr(render, key, value)
        await self.session.flush()
        return render

    async def delete_render(self, render_id: UUID) -> bool:
        render = await self.get_render_by_id(render_id)
        if not render:
            return False
        await self.session.delete(render)
        await self.session.flush()
        return True

    async def create_variant(self, **kwargs: Any) -> RenderVariant:
        variant = RenderVariant(**kwargs)
        self.session.add(variant)
        await self.session.flush()
        return variant

    async def get_variant_by_id(self, variant_id: UUID) -> RenderVariant | None:
        result = await self.session.execute(
            select(RenderVariant).where(RenderVariant.id == str(variant_id))
        )
        return result.scalar_one_or_none()

    async def get_variants_for_render(
        self,
        render_id: UUID,
    ) -> list[RenderVariant]:
        result = await self.session.execute(
            select(RenderVariant)
            .where(RenderVariant.render_id == str(render_id))
            .order_by(RenderVariant.variant)
        )
        return list(result.scalars().all())

    async def update_variant(self, variant_id: UUID, **kwargs: Any) -> RenderVariant | None:
        variant = await self.get_variant_by_id(variant_id)
        if not variant:
            return None
        for key, value in kwargs.items():
            setattr(variant, key, value)
        await self.session.flush()
        return variant
