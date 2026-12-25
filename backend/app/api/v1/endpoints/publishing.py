"""PUB-001 Publishing Endpoints."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.publishing_repository import PublishingRepository
from app.repositories.social_account_repository import SocialAccountRepository
from app.schemas.publishing import (
    ApproveRequest,
    AutoPublishTriggerRequest,
    AutoPublishTriggerResponse,
    CancelRequest,
    OAuthConnectRequest,
    OAuthConnectResponse,
    OAuthCallbackResponse,
    PlatformPostResponse,
    PublishingPolicyCreate,
    PublishingPolicyListResponse,
    PublishingPolicyResponse,
    PublishingPolicyRuleCreate,
    PublishingPolicyRuleListResponse,
    PublishingPolicyRuleResponse,
    PublishingPolicyRuleUpdate,
    PublishingPolicyUpdate,
    PublishingAttemptResponse,
    PublishingScheduleCreate,
    PublishingScheduleListResponse,
    PublishingScheduleResponse,
    PublishingScheduleUpdate,
    ReconcileRequest,
    ReconcileResponse,
    RetryRequest,
    ScheduledPostCreate,
    ScheduledPostListResponse,
    ScheduledPostResponse,
    SocialAccountListResponse,
    SocialAccountResponse,
)
from app.services.cron_publisher import CronPublisher
from app.services.encryption_service import get_encryption_service
from app.services.oauth_provider import OAuthProviderError, OAuthProviderRegistry
from app.services.policy_evaluator import PolicyEvaluator
from app.services.publishing_service import PublishingService, PublishingServiceError
from app.services.reconciliation_service import ReconciliationService
from app.services.social_account_service import SocialAccountService

DEFAULT_REDIRECT_URI = "http://localhost:3000/publishing/oauth/callback"

router = APIRouter(prefix="/publishing", tags=["publishing"])


def _service(sessions: sessionmaker[Session]) -> SocialAccountService:
    repo = SocialAccountRepository(sessions)
    registry = OAuthProviderRegistry(get_encryption_service())
    return SocialAccountService(
        repository=repo,
        provider_registry=registry,
        encryption_service=get_encryption_service(),
    )


@router.get(
    "/accounts",
    response_model=SocialAccountListResponse,
    summary="List connected social accounts",
    description="Return all social accounts connected for the current workspace.",
)
async def list_accounts(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> SocialAccountListResponse:
    """List social accounts for the current workspace."""
    service = _service(sessions)
    items, total = service.list_social_accounts(workspace_id)
    return SocialAccountListResponse(
        items=[SocialAccountResponse.model_validate(a) for a in items],
        total=total,
    )


@router.post(
    "/accounts/connect",
    response_model=OAuthConnectResponse,
    status_code=status.HTTP_200_OK,
    summary="Initiate OAuth connect",
    description="Return an authorization URL for the given OAuth provider.",
)
async def connect_account(
    request: OAuthConnectRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> OAuthConnectResponse:
    """Initiate OAuth authorization for a provider."""
    service = _service(sessions)
    state = str(uuid.uuid4())
    auth_url = service.initiate_oauth_connect(
        workspace_id=workspace_id,
        platform=request.platform,
        redirect_uri=DEFAULT_REDIRECT_URI,
        state=state,
    )
    return OAuthConnectResponse(authorization_url=auth_url, state=state)


@router.get(
    "/accounts/oauth/callback",
    response_model=OAuthCallbackResponse,
    summary="OAuth callback",
    description="Exchange the authorization code for tokens and create a social account.",
)
async def oauth_callback(
    code: str = Query(...),
    state: str = Query(...),
    platform: str = Query(...),
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> OAuthCallbackResponse:
    """Handle OAuth callback and exchange code for tokens."""
    service = _service(sessions)
    try:
        account = service.complete_oauth_connect(
            workspace_id=workspace_id,
            platform=platform,
            code=code,
            state=state,
            redirect_uri=DEFAULT_REDIRECT_URI,
        )
    except OAuthProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None

    return OAuthCallbackResponse(
        account_id=account.id,
        platform=account.platform,
        username=account.username,
        status=account.status,
    )


@router.delete(
    "/accounts/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Disconnect a social account",
    description="Revoke tokens and mark the social account as disconnected.",
)
async def disconnect_account(
    account_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> None:
    """Disconnect (revoke + mark disconnected) a social account."""
    service = _service(sessions)
    success = service.disconnect_social_account(
        workspace_id=workspace_id, account_id=account_id
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Social account not found",
        )


@router.get(
    "/policies",
    response_model=PublishingPolicyListResponse,
    summary="List publishing policies",
    description="Return publishing policies for the current workspace.",
)
async def list_policies(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingPolicyListResponse:
    """List publishing policies for the current workspace."""
    service = _service(sessions)
    items, total = service.list_publishing_policies(workspace_id)
    return PublishingPolicyListResponse(
        items=[PublishingPolicyResponse.model_validate(p) for p in items],
        total=total,
    )


@router.post(
    "/policies",
    response_model=PublishingPolicyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create publishing policy",
    description="Create or upsert a publishing policy for an account/category.",
)
async def create_policy(
    request: PublishingPolicyCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingPolicyResponse:
    """Create/update a publishing policy."""
    service = _service(sessions)
    policy = service.create_or_update_publishing_policy(
        workspace_id=workspace_id,
        account_id=request.account_id,
        category=request.category,
        mode=request.mode,
        auto_publish_enabled=request.auto_publish_enabled,
        limits=request.limits,
        thresholds=request.thresholds,
    )
    return PublishingPolicyResponse.model_validate(policy)


def _publishing_service(sessions: sessionmaker[Session]) -> PublishingService:
    repo = PublishingRepository(sessions)
    return PublishingService(
        repository=repo,
        encryption_service=get_encryption_service(),
    )


@router.post(
    "/schedule",
    response_model=ScheduledPostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a clip version for publishing",
    description="Create a scheduled post in draft state for a connected social account.",
)
async def schedule_post(
    request: ScheduledPostCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ScheduledPostResponse:
    """Schedule a clip version for publishing."""
    service = _publishing_service(sessions)
    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=request.social_account_id,
        category=request.category,
        due_at=request.due_at,
        clip_version_id=request.clip_version_id,
        metadata=request.metadata,
    )
    return ScheduledPostResponse.model_validate(post)


@router.get(
    "/scheduled",
    response_model=ScheduledPostListResponse,
    summary="List scheduled posts",
    description="Return scheduled posts for the current workspace with optional filtering.",
)
async def list_scheduled_posts(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    state: str | None = Query(None),
) -> ScheduledPostListResponse:
    """List scheduled posts for the workspace."""
    service = _publishing_service(sessions)
    # Access repository directly for filtered listing
    repo = PublishingRepository(sessions)
    items = repo.list_scheduled_posts(workspace_id, skip=skip, limit=limit, state=state)
    total = repo.count_scheduled_posts(workspace_id, state=state)
    return ScheduledPostListResponse(
        items=[ScheduledPostResponse.model_validate(i) for i in items],
        total=total,
    )


@router.get(
    "/scheduled/{post_id}",
    response_model=ScheduledPostResponse,
    summary="Get scheduled post details",
    description="Return a scheduled post with its attempts and platform post.",
)
async def get_scheduled_post(
    post_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ScheduledPostResponse:
    """Get a scheduled post by id."""
    service = _publishing_service(sessions)
    repo = PublishingRepository(sessions)
    post = repo.get_scheduled_post_with_relations(
        post_id, workspace_id=workspace_id
    )
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled post not found",
        )
    return ScheduledPostResponse.model_validate(post)


@router.post(
    "/scheduled/{post_id}/approve",
    response_model=ScheduledPostResponse,
    summary="Approve a scheduled post",
    description="Transition a scheduled post from awaiting_approval to scheduled.",
)
async def approve_post(
    post_id: str,
    request: ApproveRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ScheduledPostResponse:
    """Approve a scheduled post."""
    service = _publishing_service(sessions)
    try:
        post = service.approve_post(post_id, workspace_id=workspace_id)
    except PublishingServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled post not found",
        )
    return ScheduledPostResponse.model_validate(post)


@router.post(
    "/scheduled/{post_id}/cancel",
    response_model=ScheduledPostResponse,
    summary="Cancel a scheduled post",
    description="Cancel a scheduled post.",
)
async def cancel_post(
    post_id: str,
    request: CancelRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ScheduledPostResponse:
    """Cancel a scheduled post."""
    service = _publishing_service(sessions)
    try:
        post = service.cancel_post(post_id, workspace_id=workspace_id)
    except PublishingServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled post not found",
        )
    return ScheduledPostResponse.model_validate(post)


@router.post(
    "/scheduled/{post_id}/retry",
    response_model=ScheduledPostResponse,
    summary="Retry a scheduled post",
    description="Retry a failed or unknown outcome post.",
)
async def retry_post(
    post_id: str,
    request: RetryRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ScheduledPostResponse:
    """Retry a scheduled post."""
    service = _publishing_service(sessions)
    try:
        post = service.retry_post(post_id, workspace_id=workspace_id)
    except PublishingServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled post not found",
        )
    return ScheduledPostResponse.model_validate(post)


@router.get(
    "/reconcile",
    response_model=ReconcileResponse,
    summary="Reconcile unknown outcome posts",
    description="Reconcile all unknown_outcome posts for the workspace with the platform.",
)
async def reconcile_get(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ReconcileResponse:
    """Reconcile unknown outcome posts (GET)."""
    service = _publishing_service(sessions)
    result = service.reconciliation.reconcile_all_unknown(workspace_id=workspace_id)
    return ReconcileResponse(
        reconciled_count=result["reconciled_count"],
        results=result["results"],
    )


@router.post(
    "/reconcile",
    response_model=ReconcileResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger reconciliation job",
    description="Trigger reconciliation of unknown outcome posts.",
)
async def reconcile_post_route(
    request: ReconcileRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> ReconcileResponse:
    """Trigger reconciliation (POST)."""
    service = _publishing_service(sessions)
    if request.scheduled_post_id:
        result = service.reconciliation.reconcile_post(
            request.scheduled_post_id, workspace_id=workspace_id
        )
        results = [result]
        reconciled_count = 1 if result["new_state"] in {"published", "failed"} else 0
    else:
        result = service.reconciliation.reconcile_all_unknown(workspace_id=workspace_id)
        results = result["results"]
        reconciled_count = result["reconciled_count"]
    return ReconcileResponse(
        reconciled_count=reconciled_count,
        results=results,
    )


def _cron_publisher(sessions: sessionmaker[Session]) -> CronPublisher:
    repo = PublishingRepository(sessions)
    return CronPublisher(
        repository=repo,
        publishing_service=PublishingService(
            repository=repo,
            encryption_service=get_encryption_service(),
        ),
    )


# --- PUB-003: Publishing Schedules ---

@router.post(
    "/schedules",
    response_model=PublishingScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create recurring schedule",
    description="Create a cron-based recurring publishing schedule.",
)
async def create_schedule(
    request: PublishingScheduleCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingScheduleResponse:
    """Create a recurring publishing schedule."""
    repo = PublishingRepository(sessions)
    schedule = repo.create_publishing_schedule(
        workspace_id=workspace_id,
        clip_version_id=request.clip_version_id,
        social_account_id=request.social_account_id,
        category=request.category,
        metadata=request.metadata,
        cron_expression=request.cron_expression,
        recurrence_count=request.recurrence_count,
        next_run_at=request.next_run_at,
        state=request.state or "active",
    )
    return PublishingScheduleResponse.model_validate(schedule)


@router.get(
    "/schedules",
    response_model=PublishingScheduleListResponse,
    summary="List schedules",
    description="Return publishing schedules for the current workspace.",
)
async def list_schedules(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    state: str | None = Query(None),
) -> PublishingScheduleListResponse:
    """List publishing schedules for the workspace."""
    repo = PublishingRepository(sessions)
    items = repo.list_publishing_schedules(workspace_id, skip=skip, limit=limit, state=state)
    total = repo.count_publishing_schedules(workspace_id, state=state)
    return PublishingScheduleListResponse(
        items=[PublishingScheduleResponse.model_validate(i) for i in items],
        total=total,
    )


@router.get(
    "/schedules/{schedule_id}",
    response_model=PublishingScheduleResponse,
    summary="Get schedule details",
    description="Return a publishing schedule by id.",
)
async def get_schedule(
    schedule_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingScheduleResponse:
    """Get a publishing schedule by id."""
    repo = PublishingRepository(sessions)
    schedule = repo.get_publishing_schedule(schedule_id, workspace_id=workspace_id)
    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    return PublishingScheduleResponse.model_validate(schedule)


@router.patch(
    "/schedules/{schedule_id}",
    response_model=PublishingScheduleResponse,
    summary="Pause/resume/update schedule",
    description="Update a publishing schedule (state, cron, metadata, etc.).",
)
async def update_schedule(
    schedule_id: str,
    request: PublishingScheduleUpdate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingScheduleResponse:
    """Update a publishing schedule."""
    repo = PublishingRepository(sessions)
    updates: dict[str, Any] = {}
    if request.state is not None:
        updates["state"] = request.state
    if request.cron_expression is not None:
        updates["cron_expression"] = request.cron_expression
    if request.next_run_at is not None:
        updates["next_run_at"] = request.next_run_at
    if request.metadata is not None:
        updates["metadata"] = request.metadata
    if request.clip_version_id is not None:
        updates["clip_version_id"] = request.clip_version_id
    if request.social_account_id is not None:
        updates["social_account_id"] = request.social_account_id
    if request.category is not None:
        updates["category"] = request.category
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )
    schedule = repo.update_publishing_schedule(schedule_id, workspace_id=workspace_id, **updates)
    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    return PublishingScheduleResponse.model_validate(schedule)


@router.delete(
    "/schedules/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel schedule",
    description="Cancel (delete) a publishing schedule.",
)
async def delete_schedule(
    schedule_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> None:
    """Cancel (delete) a publishing schedule."""
    repo = PublishingRepository(sessions)
    deleted = repo.delete_publishing_schedule(schedule_id, workspace_id=workspace_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    return None


# --- PUB-003: Publishing Policy Rules ---

@router.post(
    "/policies/{policy_id}/rules",
    response_model=PublishingPolicyRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add auto-publish rule",
    description="Add an automatic publishing rule to a policy.",
)
async def create_policy_rule(
    policy_id: str,
    request: PublishingPolicyRuleCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingPolicyRuleResponse:
    """Create an auto-publish rule for a policy."""
    repo = PublishingRepository(sessions)
    # Verify policy exists in workspace
    from app.db.models import PublishingPolicy

    with sessions() as db:
        policy = (
            db.query(PublishingPolicy)
            .filter(PublishingPolicy.id == policy_id)
            .filter(PublishingPolicy.workspace_id == workspace_id)
            .first()
        )
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found",
        )
    rule = repo.create_publishing_policy_rule(
        policy_id=policy_id,
        condition_type=request.condition_type,
        condition_value=request.condition_value,
        action=request.action,
        priority=request.priority,
    )
    return PublishingPolicyRuleResponse.model_validate(rule)


@router.get(
    "/policies/{policy_id}/rules",
    response_model=PublishingPolicyRuleListResponse,
    summary="List auto-publish rules",
    description="Return auto-publish rules for a policy.",
)
async def list_policy_rules(
    policy_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PublishingPolicyRuleListResponse:
    """List auto-publish rules for a policy."""
    repo = PublishingRepository(sessions)
    # Verify policy exists in workspace
    from app.db.models import PublishingPolicy

    with sessions() as db:
        policy = (
            db.query(PublishingPolicy)
            .filter(PublishingPolicy.id == policy_id)
            .filter(PublishingPolicy.workspace_id == workspace_id)
            .first()
        )
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found",
        )
    rules = repo.list_publishing_policy_rules(policy_id)
    return PublishingPolicyRuleListResponse(
        items=[PublishingPolicyRuleResponse.model_validate(r) for r in rules],
        total=len(rules),
    )


# --- PUB-003: Auto-publish trigger ---

@router.post(
    "/auto-publish",
    response_model=AutoPublishTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger auto-publish evaluation",
    description="Evaluate automatic/hybrid policies and auto-publish eligible clips.",
)
async def trigger_auto_publish(
    request: AutoPublishTriggerRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> AutoPublishTriggerResponse:
    """Trigger auto-publish evaluation for policies."""
    service = _publishing_service(sessions)
    result = service.auto_publish_evaluate(
        workspace_id=workspace_id,
        policy_id=request.policy_id,
        clip_context=request.clip_context,
    )
    return AutoPublishTriggerResponse(
        evaluated_policies=result["evaluated_policies"],
        auto_published=result["auto_published"],
        requires_approval=result["requires_approval"],
        skipped=result["skipped"],
        results=result["results"],
    )


# --- PUB-003: Cron scheduler trigger (manual trigger for due schedules) ---

@router.post(
    "/cron/trigger",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger cron scheduler",
    description="Manually trigger the cron publisher to process due schedules.",
)
async def trigger_cron_scheduler(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> dict[str, int]:
    """Manually trigger due schedule processing."""
    cron = _cron_publisher(sessions)
    triggered = cron.trigger_due_schedules()
    return {"triggered": triggered["triggered"]}
