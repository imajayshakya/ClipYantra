"""BKP-001: Backup schemas."""

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

BackupType = Literal["full", "db_only", "media_only"]
BackupStatus = Literal["pending", "running", "success", "failed", "cancelled"]


class BackupCreate(BaseModel):
    backup_type: BackupType = Field(default="full")
    retention_policy_id: Optional[UUID] = None


class BackupResponse(BaseModel):
    id: UUID
    workspace_id: str
    backup_type: BackupType
    status: BackupStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    file_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    checksum: Optional[str] = None
    retention_policy_id: Optional[UUID] = None
    error_message: Optional[str] = None
    verified_at: Optional[datetime] = None
    verification_result: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BackupListResponse(BaseModel):
    items: list[BackupResponse]
    total: int
    skip: int
    limit: int


class BackupStatusSummary(BaseModel):
    total: int
    success: int
    failed: int
    pending: int
    running: int
    latest_success_at: Optional[datetime] = None
