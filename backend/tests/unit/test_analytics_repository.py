"""Unit tests for AN-001 AnalyticsRepository."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import (
    AnalyticsRecommendation,
    AnalyticsSnapshot,
    ClipCandidate,
    PlatformPost,
    SourceRecord,
    Workspace,
)
from app.repositories.analytics_repository import AnalyticsRepository


@pytest.fixture
def sessions():
    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    return factory


def _seed_workspace(sessions, workspace_id="ws-1"):
    with sessions.begin() as db:
        ws = Workspace(id=workspace_id, name="Test Workspace")
        db.add(ws)
        source = SourceRecord(
            id="src-1",
            workspace_id=workspace_id,
            title="Test Source",
            source_type="upload",
            status="completed",
            checksum="a" * 64,
        )
        db.add(source)
        candidate = ClipCandidate(
            candidate_id="cand-1",
            source_video_id="src-1",
            start_source_ms=0,
            end_source_ms=10000,
            category="shorts",
            status="discovered",
        )
        db.add(candidate)
        post = PlatformPost(
            id="post-1",
            scheduled_post_id="sched-1",
            external_post_id="ext-123",
            permalink="https://example.com/post-123",
            published_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
        )
        db.add(post)
    return workspace_id


def test_create_and_get_snapshot(sessions):
    workspace_id = _seed_workspace(sessions)
    repo = AnalyticsRepository(sessions)

    snapshot = repo.create_snapshot(
        workspace_id=workspace_id,
        post_id="post-1",
        candidate_id="cand-1",
        source_id="src-1",
        platform="youtube",
        metric_type="views",
        metric_value=1234.5,
        recorded_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
    )
    assert snapshot.id is not None
    assert snapshot.workspace_id == workspace_id
    assert snapshot.metric_value == 1234.5

    fetched = repo.get_snapshot(snapshot.id, workspace_id=workspace_id)
    assert fetched is not None
    assert fetched.id == snapshot.id


def test_get_snapshot_workspace_isolation(sessions):
    workspace_id = _seed_workspace(sessions)
    repo = AnalyticsRepository(sessions)

    snapshot = repo.create_snapshot(
        workspace_id=workspace_id,
        platform="youtube",
        metric_type="views",
        metric_value=100.0,
        recorded_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
    )
    # Different workspace should not see it
    fetched = repo.get_snapshot(snapshot.id, workspace_id="ws-other")
    assert fetched is None


def test_list_snapshots_filters(sessions):
    workspace_id = _seed_workspace(sessions)
    repo = AnalyticsRepository(sessions)

    repo.create_snapshot(
        workspace_id=workspace_id,
        post_id="post-1",
        platform="youtube",
        metric_type="views",
        metric_value=100.0,
        recorded_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
    )
    repo.create_snapshot(
        workspace_id=workspace_id,
        post_id="post-1",
        platform="instagram",
        metric_type="views",
        metric_value=200.0,
        recorded_at=datetime(2026, 12, 2, 12, 0, tzinfo=UTC),
    )
    repo.create_snapshot(
        workspace_id=workspace_id,
        post_id="post-1",
        platform="youtube",
        metric_type="likes",
        metric_value=50.0,
        recorded_at=datetime(2026, 12, 3, 12, 0, tzinfo=UTC),
    )

    items = repo.list_snapshots(workspace_id, platform="youtube", metric_type="views")
    assert len(items) == 1
    assert items[0].platform == "youtube"

    items = repo.list_snapshots(workspace_id, metric_type="views")
    assert len(items) == 2

    items = repo.list_snapshots(workspace_id, platform="youtube", metric_type="likes")
    assert len(items) == 1
    assert items[0].metric_value == 50.0


def test_aggregate_by_dimension(sessions):
    workspace_id = _seed_workspace(sessions)
    repo = AnalyticsRepository(sessions)

    repo.create_snapshot(
        workspace_id=workspace_id,
        platform="youtube",
        metric_type="views",
        metric_value=100.0,
        recorded_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
    )
    repo.create_snapshot(
        workspace_id=workspace_id,
        platform="youtube",
        metric_type="views",
        metric_value=300.0,
        recorded_at=datetime(2026, 12, 2, 12, 0, tzinfo=UTC),
    )
    repo.create_snapshot(
        workspace_id=workspace_id,
        platform="instagram",
        metric_type="views",
        metric_value=200.0,
        recorded_at=datetime(2026, 12, 3, 12, 0, tzinfo=UTC),
    )

    result = repo.aggregate_by_dimension(
        workspace_id, dimension="platform", metric_type="views"
    )
    assert len(result) == 2
    youtube = next(r for r in result if r["dimension_value"] == "youtube")
    assert youtube["sample_count"] == 2
    assert youtube["avg_value"] == 200.0
    assert youtube["min_value"] == 100.0
    assert youtube["max_value"] == 300.0


def test_create_and_list_recommendations(sessions):
    workspace_id = _seed_workspace(sessions)
    repo = AnalyticsRepository(sessions)

    rec = repo.create_recommendation(
        workspace_id=workspace_id,
        category="hook_style",
        hook_style="question",
        avg_views=500.0,
        avg_engagement=50.0,
        confidence_score=0.85,
        sample_count=20,
        generated_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
        valid_until=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    assert rec.id is not None
    assert float(rec.confidence_score) == 0.85
    assert rec.sample_count == 20

    items = repo.list_recommendations(workspace_id, category="hook_style")
    assert len(items) == 1
    assert items[0].hook_style == "question"

    items = repo.list_recommendations(workspace_id)
    assert len(items) == 1

    count = repo.count_recommendations(workspace_id, category="hook_style")
    assert count == 1
    count = repo.count_recommendations(workspace_id, category="format")
    assert count == 0


def test_recommendation_workspace_isolation(sessions):
    workspace_id = _seed_workspace(sessions)
    repo = AnalyticsRepository(sessions)

    repo.create_recommendation(
        workspace_id=workspace_id,
        category="format",
        format="vertical",
        avg_views=100.0,
        confidence_score=0.5,
        sample_count=5,
        generated_at=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
    )
    items = repo.list_recommendations("ws-other")
    assert len(items) == 0
