"""BKP-001: Backup restore schemas."""

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

RestoreStatus = Literal["pending", "running", "success", "failed", "cancelled"]


class RestoreRequest(BaseModel):
    backup_id: UUID
    restore_media: bool = Field(default=True)
    restore_config: bool = Field(default=True)


class RestoreResponse(BaseModel):
    restore_id: UUID
    backup_id: UUID
    status: RestoreStatus
    message: str
    created_at: datetime


class RestoreVerificationResponse(BaseModel):
    id: UUID
    backup_id: UUID
    workspace_id: str
    status: RestoreStatus
    verified_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
