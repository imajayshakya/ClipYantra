"""AN-001 Analytics Endpoints.

Snapshot recording, performance comparison, and historical recommendations.
All endpoints are workspace-scoped via get_current_workspace_id.
Recommendations framed as probabilistic signals, not guaranteed predictions (FR-043).
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    AnalyticsComparisonResponse,
    AnalyticsRecommendationListResponse,
    AnalyticsRecommendationResponse,
    AnalyticsSnapshotCreate,
    AnalyticsSnapshotListResponse,
    AnalyticsSnapshotResponse,
    GenerateRecommendationsRequest,
    GenerateRecommendationsResponse,
    paginate,
)
from app.services.analytics_service import AnalyticsService, AnalyticsServiceError
from app.services.metrics_collector import MetricsCollector

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _service(
    sessions: sessionmaker[Session],
) -> AnalyticsService:
    repo = AnalyticsRepository(sessions)
    return AnalyticsService(repository=repo, metrics_collector=MetricsCollector())


@router.get(
    "/snapshots",
    response_model=AnalyticsSnapshotListResponse,
    summary="List analytics snapshots",
    description="List analytics snapshots for the current workspace with optional filters.",
)
async def list_snapshots(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    platform: str | None = Query(None),
    metric_type: str | None = Query(None),
    post_id: str | None = Query(None),
    candidate_id: str | None = Query(None),
    source_id: str | None = Query(None),
    recorded_from: datetime | None = Query(None),
    recorded_to: datetime | None = Query(None),
) -> AnalyticsSnapshotListResponse:
    """List analytics snapshots for the workspace."""
    service = _service(sessions)
    items = service.repository.list_snapshots(
        workspace_id,
        skip=skip,
        limit=limit,
        platform=platform,
        metric_type=metric_type,
        post_id=post_id,
        candidate_id=candidate_id,
        source_id=source_id,
        recorded_from=recorded_from,
        recorded_to=recorded_to,
    )
    total = service.repository.count_snapshots(
        workspace_id,
        platform=platform,
        metric_type=metric_type,
        post_id=post_id,
        candidate_id=candidate_id,
        source_id=source_id,
        recorded_from=recorded_from,
        recorded_to=recorded_to,
    )
    page = (skip // limit) + 1
    page_size = limit
    return AnalyticsSnapshotListResponse(
        **paginate(
            [AnalyticsSnapshotResponse.model_validate(i) for i in items],
            total,
            page,
            page_size,
        )
    )


@router.get(
    "/snapshots/{snapshot_id}",
    response_model=AnalyticsSnapshotResponse,
    summary="Get analytics snapshot",
    description="Get a single analytics snapshot by ID for the current workspace.",
)
async def get_snapshot(
    snapshot_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> AnalyticsSnapshotResponse:
    """Get a single analytics snapshot detail."""
    service = _service(sessions)
    snapshot = service.repository.get_snapshot(snapshot_id, workspace_id=workspace_id)
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found"
        )
    return AnalyticsSnapshotResponse.model_validate(snapshot)


@router.post(
    "/snapshots",
    response_model=AnalyticsSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record analytics snapshot",
    description="Record a new analytics snapshot (cron/worker entry).",
)
async def create_snapshot(
    request: AnalyticsSnapshotCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> AnalyticsSnapshotResponse:
    """Record a new analytics snapshot."""
    service = _service(sessions)
    try:
        snapshot = service.record_snapshot(
            workspace_id=workspace_id,
            post_id=request.post_id,
            candidate_id=request.candidate_id,
            source_id=request.source_id,
            platform=request.platform,
            metric_type=request.metric_type,
            metric_value=request.metric_value,
            recorded_at=request.recorded_at,
        )
    except AnalyticsServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message
        ) from None
    return AnalyticsSnapshotResponse.model_validate(snapshot)


@router.get(
    "/compare",
    response_model=AnalyticsComparisonResponse,
    summary="Compare performance",
    description="Compare performance by category/hook/duration/format/provider/schedule.",
)
async def compare_performance(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    metric_type: str = Query(..., description="Metric to compare"),
    dimension: str = Query(..., description="Creative dimension to group by"),
    recorded_from: datetime | None = Query(None),
    recorded_to: datetime | None = Query(None),
) -> AnalyticsComparisonResponse:
    """Compare performance grouped by a creative dimension."""
    service = _service(sessions)
    try:
        breakdown = service.compare_performance(
            workspace_id=workspace_id,
            metric_type=metric_type,
            dimension=dimension,
            recorded_from=recorded_from,
            recorded_to=recorded_to,
        )
    except AnalyticsServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message
        ) from None
    return AnalyticsComparisonResponse(
        metric_type=metric_type,
        dimension=dimension,
        recorded_from=recorded_from,
        recorded_to=recorded_to,
        breakdown=breakdown,
    )


@router.get(
    "/recommendations",
    response_model=AnalyticsRecommendationListResponse,
    summary="List analytics recommendations",
    description="Get historical recommendations for a category/context.",
)
async def list_recommendations(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: str | None = Query(None),
) -> AnalyticsRecommendationListResponse:
    """List analytics recommendations for the workspace."""
    service = _service(sessions)
    items = service.list_recommendations(
        workspace_id, skip=skip, limit=limit, category=category
    )
    total = service.repository.count_recommendations(workspace_id, category=category)
    page = (skip // limit) + 1
    page_size = limit
    return AnalyticsRecommendationListResponse(
        **paginate(
            [AnalyticsRecommendationResponse.model_validate(i) for i in items],
            total,
            page,
            page_size,
        )
    )


@router.post(
    "/recommendations/generate",
    response_model=GenerateRecommendationsResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Generate recommendations",
    description="Generate recommendations from historical snapshot data.",
)
async def generate_recommendations(
    request: GenerateRecommendationsRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> GenerateRecommendationsResponse:
    """Generate recommendations from historical snapshot data."""
    service = _service(sessions)
    try:
        recommendations = service.generate_recommendations(
            workspace_id=workspace_id,
            category=request.category,
            metric_type=request.metric_type,
        )
    except AnalyticsServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message
        ) from None
    return GenerateRecommendationsResponse(
        generated_count=len(recommendations),
        category=request.category,
        metric_type=request.metric_type,
    )
