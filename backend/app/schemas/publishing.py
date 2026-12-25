"""PUB-001 Publishing API schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

SocialPlatform = Literal["instagram", "facebook", "youtube"]
AccountStatus = Literal["connected", "disconnected", "expired"]
PolicyMode = Literal["manual", "automatic", "hybrid"]


class OAuthConnectRequest(BaseModel):
    """Request to initiate OAuth connect flow."""
    model_config = ConfigDict(extra="forbid")

    platform: SocialPlatform = Field(..., description="OAuth platform: instagram, facebook, or youtube")


class OAuthConnectResponse(BaseModel):
    """Response with authorization URL for OAuth connect."""
    model_config = ConfigDict(extra="forbid")

    authorization_url: str = Field(..., description="OAuth authorization URL to redirect the user to")
    state: str = Field(..., description="OAuth state parameter for CSRF protection")


class OAuthCallbackQuery(BaseModel):
    """Query parameters for the OAuth callback endpoint."""
    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., description="OAuth authorization code")
    state: str = Field(..., description="OAuth state parameter returned by provider")


class OAuthCallbackResponse(BaseModel):
    """Response after successful OAuth callback."""
    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(..., description="ID of the connected social account")
    platform: SocialPlatform = Field(..., description="Connected platform")
    username: str = Field(..., description="Connected account username")
    status: AccountStatus = Field(..., description="Account connection status")


class SocialAccountResponse(BaseModel):
    """Social account response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    platform: SocialPlatform
    platform_account_id: str
    username: str
    scopes: dict
    status: AccountStatus
    connected_at: datetime
    updated_at: datetime


class OAuthCredentialResponse(BaseModel):
    """OAuth credential response (no plaintext tokens)."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    social_account_id: str
    token_type: str
    expires_at: datetime | None = None
    scopes: dict
    created_at: datetime
    updated_at: datetime


class PublishingPolicyCreate(BaseModel):
    """Request to create or update a publishing policy."""
    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(..., description="ID of the social account")
    category: str = Field(..., description="Publishing category")
    mode: PolicyMode = Field(..., description="Publishing mode: manual, automatic, or hybrid")
    auto_publish_enabled: bool = Field(default=False, description="Enable auto-publish")
    limits: dict = Field(default_factory=dict, description="Publishing limits")
    thresholds: dict = Field(default_factory=dict, description="Publishing thresholds")
    auto_publish_rules: list[dict] = Field(default_factory=list, description="Auto-publish rules")


class PublishingPolicyUpdate(BaseModel):
    """Request to update a publishing policy."""
    model_config = ConfigDict(extra="forbid")

    mode: PolicyMode | None = Field(default=None, description="Publishing mode")
    auto_publish_enabled: bool | None = Field(default=None, description="Enable auto-publish")
    limits: dict | None = Field(default=None, description="Publishing limits")
    thresholds: dict | None = Field(default=None, description="Publishing thresholds")
    auto_publish_rules: list[dict] | None = Field(default=None, description="Auto-publish rules")


class PublishingPolicyResponse(BaseModel):
    """Publishing policy response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    account_id: str
    category: str
    mode: PolicyMode
    auto_publish_enabled: bool
    limits: dict
    thresholds: dict
    auto_publish_rules: list[dict]
    created_at: datetime
    updated_at: datetime


class SocialAccountListResponse(BaseModel):
    """List of social accounts for a workspace."""
    model_config = ConfigDict(extra="forbid")

    items: list[SocialAccountResponse]
    total: int


class PublishingPolicyListResponse(BaseModel):
    """List of publishing policies for a workspace."""
    model_config = ConfigDict(extra="forbid")

    items: list[PublishingPolicyResponse]
    total: int


# --- PUB-002: Scheduled Post Schemas ---

ScheduledPostState = Literal[
    "draft",
    "awaiting_approval",
    "scheduled",
    "claimed",
    "uploading",
    "processing_on_platform",
    "published",
    "retry_wait",
    "unknown_outcome",
    "failed",
    "cancelled",
    "needs_reconnect",
    "rejected",
]


class ScheduledPostCreate(BaseModel):
    """Request to schedule a clip version for publishing."""
    model_config = ConfigDict(extra="forbid")

    clip_version_id: str | None = Field(default=None, description="ID of the rendered clip version")
    social_account_id: str = Field(..., description="ID of the connected social account")
    category: str = Field(..., description="Publishing category")
    metadata: dict = Field(default_factory=dict, description="Publish metadata")
    due_at: datetime = Field(..., description="Scheduled publish time (UTC)")


class ScheduledPostResponse(BaseModel):
    """Scheduled post response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    clip_version_id: str | None = None
    social_account_id: str
    category: str
    metadata: dict
    due_at: datetime
    state: ScheduledPostState
    created_at: datetime
    updated_at: datetime


class ScheduledPostListResponse(BaseModel):
    """List of scheduled posts for a workspace."""
    model_config = ConfigDict(extra="forbid")

    items: list[ScheduledPostResponse]
    total: int


class PublishingAttemptResponse(BaseModel):
    """Publishing attempt response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    scheduled_post_id: str
    idempotency_key: str
    request_hash: str | None = None
    response_ref: str | None = None
    state: str
    retries: int
    error: dict
    created_at: datetime
    updated_at: datetime


class PlatformPostResponse(BaseModel):
    """Platform post response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    scheduled_post_id: str
    external_post_id: str
    permalink: str | None = None
    published_at: datetime | None = None
    created_at: datetime


# --- PUB-002: Action Request/Response Schemas ---

class ApproveRequest(BaseModel):
    """Request to approve a scheduled post."""
    model_config = ConfigDict(extra="forbid")


class CancelRequest(BaseModel):
    """Request to cancel a scheduled post."""
    model_config = ConfigDict(extra="forbid")


class RetryRequest(BaseModel):
    """Request to retry a failed/unknown outcome post."""
    model_config = ConfigDict(extra="forbid")


class ReconcileRequest(BaseModel):
    """Request to reconcile a specific scheduled post."""
    model_config = ConfigDict(extra="forbid")

    scheduled_post_id: str | None = Field(default=None, description="Specific post to reconcile")


class ReconcileResponse(BaseModel):
    """Reconciliation response."""
    model_config = ConfigDict(extra="forbid")

    reconciled_count: int = Field(..., description="Number of posts reconciled")
    results: list[dict] = Field(default_factory=list, description="Per-post reconciliation results")


# --- PUB-003: Publishing Schedule Schemas ---

PublishingScheduleState = Literal["active", "paused", "completed", "expired"]


class PublishingScheduleCreate(BaseModel):
    """Request to create a recurring publishing schedule."""
    model_config = ConfigDict(extra="forbid")

    clip_version_id: str | None = Field(default=None, description="ID of the rendered clip version")
    social_account_id: str = Field(..., description="ID of the connected social account")
    category: str = Field(..., description="Publishing category")
    metadata: dict = Field(default_factory=dict, description="Publish metadata")
    cron_expression: str = Field(..., description="Cron expression (e.g. '0 9 * * *')")
    recurrence_count: int | None = Field(default=None, description="Number of recurrences (null = unlimited)")
    next_run_at: datetime | None = Field(default=None, description="First run time (UTC)")
    state: PublishingScheduleState | None = Field(default="active", description="Schedule state")


class PublishingScheduleUpdate(BaseModel):
    """Request to update a publishing schedule."""
    model_config = ConfigDict(extra="forbid")

    clip_version_id: str | None = Field(default=None, description="ID of the rendered clip version")
    social_account_id: str | None = Field(default=None, description="ID of the connected social account")
    category: str | None = Field(default=None, description="Publishing category")
    metadata: dict | None = Field(default=None, description="Publish metadata")
    cron_expression: str | None = Field(default=None, description="Cron expression")
    recurrence_count: int | None = Field(default=None, description="Number of recurrences")
    next_run_at: datetime | None = Field(default=None, description="Next run time (UTC)")
    state: PublishingScheduleState | None = Field(default=None, description="Schedule state")


class PublishingScheduleResponse(BaseModel):
    """Publishing schedule response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    clip_version_id: str | None = None
    social_account_id: str
    category: str
    metadata: dict
    cron_expression: str
    recurrence_count: int | None = None
    next_run_at: datetime | None = None
    state: PublishingScheduleState
    created_at: datetime
    updated_at: datetime


class PublishingScheduleListResponse(BaseModel):
    """List of publishing schedules for a workspace."""
    model_config = ConfigDict(extra="forbid")

    items: list[PublishingScheduleResponse]
    total: int


# --- PUB-003: Publishing Policy Rule Schemas ---

PublishingPolicyRuleAction = Literal["auto_publish", "require_approval", "skip"]


class PublishingPolicyRuleCreate(BaseModel):
    """Request to create an automatic publishing rule."""
    model_config = ConfigDict(extra="forbid")

    condition_type: str = Field(..., description="Condition type (e.g. 'category', 'time_of_day')")
    condition_value: str = Field(..., description="Condition value to match")
    action: PublishingPolicyRuleAction = Field(..., description="Action: auto_publish, require_approval, skip")
    priority: int = Field(default=0, description="Rule priority (higher = evaluated first)")


class PublishingPolicyRuleUpdate(BaseModel):
    """Request to update a publishing policy rule."""
    model_config = ConfigDict(extra="forbid")

    condition_type: str | None = Field(default=None, description="Condition type")
    condition_value: str | None = Field(default=None, description="Condition value")
    action: PublishingPolicyRuleAction | None = Field(default=None, description="Action")
    priority: int | None = Field(default=None, description="Rule priority")


class PublishingPolicyRuleResponse(BaseModel):
    """Publishing policy rule response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    policy_id: str
    condition_type: str
    condition_value: str
    action: PublishingPolicyRuleAction
    priority: int
    created_at: datetime


class PublishingPolicyRuleListResponse(BaseModel):
    """List of publishing policy rules for a policy."""
    model_config = ConfigDict(extra="forbid")

    items: list[PublishingPolicyRuleResponse]
    total: int


# --- PUB-003: Auto-publish trigger ---

class AutoPublishTriggerRequest(BaseModel):
    """Request to trigger auto-publish evaluation."""
    model_config = ConfigDict(extra="forbid")

    policy_id: str | None = Field(default=None, description="Specific policy to evaluate (all workspace policies if omitted)")
    clip_context: dict[str, Any] | None = Field(default=None, description="Clip context for evaluation")


class AutoPublishTriggerResponse(BaseModel):
    """Auto-publish trigger response."""
    model_config = ConfigDict(extra="forbid")

    evaluated_policies: int = Field(..., description="Number of policies evaluated")
    auto_published: int = Field(..., description="Number of clips auto-published")
    requires_approval: int = Field(..., description="Number of clips requiring manual approval")
    skipped: int = Field(..., description="Number of clips skipped")
    results: list[dict] = Field(default_factory=list, description="Per-policy evaluation results")
