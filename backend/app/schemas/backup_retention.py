"""BKP-001: Backup retention policy schemas."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class BackupRetentionPolicyCreate(BaseModel):
    name: str = Field(..., max_length=200)
    schedule_cron: str = Field(..., max_length=64)
    retention_daily_count: int = Field(default=7, ge=0)
    retention_weekly_count: int = Field(default=4, ge=0)
    retention_monthly_count: int = Field(default=6, ge=0)
    retention_max_age_days: int = Field(default=90, ge=0)
    is_active: bool = Field(default=True)


class BackupRetentionPolicyUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    schedule_cron: Optional[str] = Field(default=None, max_length=64)
    retention_daily_count: Optional[int] = Field(default=None, ge=0)
    retention_weekly_count: Optional[int] = Field(default=None, ge=0)
    retention_monthly_count: Optional[int] = Field(default=None, ge=0)
    retention_max_age_days: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class BackupRetentionPolicyResponse(BaseModel):
    id: UUID
    workspace_id: str
    name: str
    schedule_cron: str
    retention_daily_count: int
    retention_weekly_count: int
    retention_monthly_count: int
    retention_max_age_days: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
