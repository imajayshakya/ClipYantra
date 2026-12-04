"""Persisted rights prerequisite for processing an original scene asset."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import RightsDeclaration
from app.db.models import MediaAsset, SourceRecord, SourceRights


class SceneRightsBlocked(PermissionError):
    def __init__(self) -> None:
        super().__init__("An eligible source rights declaration is required for scene processing")


def check_scene_rights(db: Session, workspace_id: str, media_asset_id: str) -> None:
    declaration = db.scalar(
        select(SourceRights.rights_declaration)
        .join(SourceRecord, SourceRecord.id == SourceRights.source_id)
        .join(MediaAsset, MediaAsset.source_id == SourceRecord.id)
        .where(
            MediaAsset.id == media_asset_id,
            MediaAsset.asset_role == "original",
            MediaAsset.workspace_id == workspace_id,
            SourceRecord.workspace_id == workspace_id,
        )
        .with_for_update(read=True)
    )
    if declaration not in (
        RightsDeclaration.OWNED,
        RightsDeclaration.AUTHORIZED,
        RightsDeclaration.PUBLIC_DOMAIN,
    ):
        raise SceneRightsBlocked
