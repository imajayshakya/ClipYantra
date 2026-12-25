"""AN-001 Analytics Repository.

CRUD for analytics_snapshots and analytics_recommendations.
All queries are scoped by workspace_id for tenant isolation.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import AnalyticsRecommendation, AnalyticsSnapshot


class AnalyticsRepository:
    """Repository for analytics snapshots and recommendations."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    # --- Analytics Snapshots ---

    def create_snapshot(self, **kwargs: Any) -> AnalyticsSnapshot:
        with self.sessions.begin() as db:
            if "snapshot_date" not in kwargs and "recorded_at" in kwargs:
                recorded_at = kwargs["recorded_at"]
                if recorded_at is not None:
                    kwargs["snapshot_date"] = recorded_at
            instance = AnalyticsSnapshot(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_snapshot(
        self, snapshot_id: UUID, *, workspace_id: str | None = None
    ) -> AnalyticsSnapshot | None:
        with self.sessions.begin() as db:
            # id column is String; convert UUID to str for comparison
            sid = str(snapshot_id) if isinstance(snapshot_id, UUID) else snapshot_id
            query = select(AnalyticsSnapshot).where(
                AnalyticsSnapshot.id == sid
            )
            if workspace_id is not None:
                query = query.where(AnalyticsSnapshot.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def list_snapshots(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        platform: str | None = None,
        metric_type: str | None = None,
        post_id: str | None = None,
        candidate_id: str | None = None,
        source_id: str | None = None,
        recorded_from: datetime | None = None,
        recorded_to: datetime | None = None,
    ) -> list[AnalyticsSnapshot]:
        with self.sessions.begin() as db:
            query = select(AnalyticsSnapshot).where(
                AnalyticsSnapshot.workspace_id == workspace_id
            )
            if platform is not None:
                query = query.where(AnalyticsSnapshot.platform == platform)
            if metric_type is not None:
                query = query.where(AnalyticsSnapshot.metric_type == metric_type)
            if post_id is not None:
                query = query.where(AnalyticsSnapshot.post_id == post_id)
            if candidate_id is not None:
                query = query.where(AnalyticsSnapshot.candidate_id == candidate_id)
            if source_id is not None:
                query = query.where(AnalyticsSnapshot.source_id == source_id)
            if recorded_from is not None:
                query = query.where(AnalyticsSnapshot.recorded_at >= recorded_from)
            if recorded_to is not None:
                query = query.where(AnalyticsSnapshot.recorded_at <= recorded_to)
            query = (
                query.order_by(AnalyticsSnapshot.recorded_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count_snapshots(
        self,
        workspace_id: str,
        *,
        platform: str | None = None,
        metric_type: str | None = None,
        post_id: str | None = None,
        candidate_id: str | None = None,
        source_id: str | None = None,
        recorded_from: datetime | None = None,
        recorded_to: datetime | None = None,
    ) -> int:
        with self.sessions.begin() as db:
            query = select(func.count(AnalyticsSnapshot.id)).where(
                AnalyticsSnapshot.workspace_id == workspace_id
            )
            if platform is not None:
                query = query.where(AnalyticsSnapshot.platform == platform)
            if metric_type is not None:
                query = query.where(AnalyticsSnapshot.metric_type == metric_type)
            if post_id is not None:
                query = query.where(AnalyticsSnapshot.post_id == post_id)
            if candidate_id is not None:
                query = query.where(AnalyticsSnapshot.candidate_id == candidate_id)
            if source_id is not None:
                query = query.where(AnalyticsSnapshot.source_id == source_id)
            if recorded_from is not None:
                query = query.where(AnalyticsSnapshot.recorded_at >= recorded_from)
            if recorded_to is not None:
                query = query.where(AnalyticsSnapshot.recorded_at <= recorded_to)
            result = db.execute(query)
            return result.scalar_one()

    # --- Aggregation for performance comparison ---

    def aggregate_by_dimension(
        self,
        workspace_id: str,
        *,
        dimension: str,
        metric_type: str,
        recorded_from: datetime | None = None,
        recorded_to: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Aggregate metric_value grouped by a creative dimension column."""
        model = AnalyticsSnapshot
        dim_column = getattr(model, dimension, None)
        if dim_column is None:
            raise ValueError(f"Invalid dimension: {dimension}")
        with self.sessions.begin() as db:
            query = (
                select(
                    dim_column.label("dimension_value"),
                    func.count(model.id).label("sample_count"),
                    func.avg(model.metric_value).label("avg_value"),
                    func.min(model.metric_value).label("min_value"),
                    func.max(model.metric_value).label("max_value"),
                )
                .where(model.workspace_id == workspace_id)
                .where(model.metric_type == metric_type)
                .where(dim_column.is_not(None))
                .group_by(dim_column)
                .order_by(func.avg(model.metric_value).desc())
            )
            if recorded_from is not None:
                query = query.where(model.recorded_at >= recorded_from)
            if recorded_to is not None:
                query = query.where(model.recorded_at <= recorded_to)
            result = db.execute(query)
            return [
                {
                    "dimension_value": row.dimension_value,
                    "sample_count": row.sample_count,
                    "avg_value": float(row.avg_value) if row.avg_value is not None else 0.0,
                    "min_value": float(row.min_value) if row.min_value is not None else 0.0,
                    "max_value": float(row.max_value) if row.max_value is not None else 0.0,
                }
                for row in result.all()
            ]

    # --- Analytics Recommendations ---

    def create_recommendation(self, **kwargs: Any) -> AnalyticsRecommendation:
        with self.sessions.begin() as db:
            instance = AnalyticsRecommendation(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def list_recommendations(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        category: str | None = None,
    ) -> list[AnalyticsRecommendation]:
        with self.sessions.begin() as db:
            query = select(AnalyticsRecommendation).where(
                AnalyticsRecommendation.workspace_id == workspace_id
            )
            if category is not None:
                query = query.where(AnalyticsRecommendation.category == category)
            query = (
                query.order_by(AnalyticsRecommendation.confidence_score.desc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count_recommendations(
        self,
        workspace_id: str,
        *,
        category: str | None = None,
    ) -> int:
        with self.sessions.begin() as db:
            query = select(func.count(AnalyticsRecommendation.id)).where(
                AnalyticsRecommendation.workspace_id == workspace_id
            )
            if category is not None:
                query = query.where(AnalyticsRecommendation.category == category)
            result = db.execute(query)
            return result.scalar_one()
