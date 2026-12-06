"""Current owner authorization for durable processing; no bearer tokens in workers."""

from app.db.models import ProcessingJob, User, WorkspaceMember
from sqlalchemy import select
from sqlalchemy.orm import Session


class WorkspaceAuthorizationBlocked(PermissionError):
    pass


def check_job_workspace_owner(db: Session, job: ProcessingJob) -> None:
    if job.submitted_by_user_id is None:
        raise WorkspaceAuthorizationBlocked("Legacy job has no authenticated submitting owner")
    authorized = db.scalar(
        select(User.id)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(
            User.id == job.submitted_by_user_id,
            User.is_active.is_(True),
            WorkspaceMember.workspace_id == job.workspace_id,
            WorkspaceMember.role == "owner",
            WorkspaceMember.is_active.is_(True),
        )
    )
    if authorized is None:
        raise WorkspaceAuthorizationBlocked("Submitting owner is no longer active for workspace")
