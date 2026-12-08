"""User preferences API schemas."""

from pydantic import BaseModel, Field


class UserPreferencesRequest(BaseModel):
    """Request to update user preferences."""
    default_evaluation_provider: str | None = Field(
        default=None,
        description="Default provider ID for clip evaluation (e.g., 'gemini-4-hydrogen', 'azure/gpt-4o-mini')",
    )


class UserPreferencesResponse(BaseModel):
    """Response with current user preferences."""
    default_evaluation_provider: str | None = Field(
        default=None,
        description="Currently selected default provider ID",
    )